import hashlib
import math

from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Agent, Category, Inquiry, Location, Property


def _blur_point(lat, lon, seed):
    """Deterministically offset a coordinate so the real spot isn't revealed.

    Keeps the true property inside a ~100 m radius circle but never at the
    circle's exact center or edge, so customers only see the neighbourhood.
    """
    digest = hashlib.md5(str(seed).encode("utf-8")).digest()
    dx = digest[0] / 255.0 * 2 - 1  # -1..1
    dy = digest[1] / 255.0 * 2 - 1
    m_per_deg = 111320.0
    lat_blur = dy * 40.0 / m_per_deg
    lon_blur = dx * 40.0 / (m_per_deg * max(math.cos(math.radians(lat)), 0.3))
    return lat + lat_blur, lon + lon_blur

NEARBY_RADIUS_KM = 25


def home(request):
    featured = Property.objects.filter(is_published=True, is_featured=True)[:3]
    latest = Property.objects.filter(is_published=True)[:6]
    context = {
        "featured": featured,
        "latest": latest,
        "categories": Category.objects.all(),
        "locations": Location.objects.all(),
        "agents": Agent.objects.all()[:4],
        "stats": {
            "properties": Property.objects.filter(is_published=True).count(),
            "agents": Agent.objects.count(),
            "categories": Category.objects.count(),
            "cities": Property.objects.filter(is_published=True).exclude(city="").values_list("city", flat=True).distinct().count(),
        },
    }
    return render(request, "properties/home.html", context)


def apply_filters(queryset, request):
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    offer_type = request.GET.get("offer_type", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    bedrooms = request.GET.get("bedrooms", "").strip()

    if q:
        queryset = queryset.filter(
            title__icontains=q
        ) | queryset.filter(city__icontains=q) | queryset.filter(address__icontains=q)
    if category:
        queryset = queryset.filter(category__slug=category)
    if offer_type:
        queryset = queryset.filter(offer_type=offer_type)
    if min_price:
        queryset = queryset.filter(price__gte=min_price)
    if max_price:
        queryset = queryset.filter(price__lte=max_price)
    if bedrooms:
        queryset = queryset.filter(bedrooms__gte=bedrooms)

    filters = {
        "q": q,
        "category": category,
        "offer_type": offer_type,
        "min_price": min_price,
        "max_price": max_price,
        "bedrooms": bedrooms,
    }
    return queryset, filters


def _nearby(queryset, location, radius=NEARBY_RADIUS_KM):
    """Return (sorted list, {id: distance_km}) for properties within radius."""
    lat, lon = float(location.latitude), float(location.longitude)
    scored = []
    for p in queryset:
        d = p.distance_km(lat, lon)
        if d is not None and d <= radius:
            scored.append((d, p))
    scored.sort(key=lambda x: x[0])
    return [p for _, p in scored], {p.id: round(d, 1) for d, p in scored}


def property_list(request):
    queryset = Property.objects.filter(is_published=True)
    queryset, filters = apply_filters(queryset, request)

    location = None
    distances = {}
    loc_slug = request.GET.get("location", "").strip()
    if loc_slug:
        location = Location.objects.filter(slug=loc_slug).first()
        if location:
            queryset, distances = _nearby(queryset, location)

    paginator = Paginator(list(queryset), 9)
    page = paginator.get_page(request.GET.get("page"))

    filters["location"] = loc_slug
    query_string = "&".join(
        f"{key}={value}" for key, value in filters.items() if value
    )

    context = {
        "properties": page,
        "categories": Category.objects.all(),
        "locations": Location.objects.all(),
        "filters": filters,
        "query_string": query_string,
        "location_obj": location,
        "distances": distances,
    }
    return render(request, "properties/property_list.html", context)


def property_detail(request, slug):
    property = get_object_or_404(Property, slug=slug, is_published=True)
    related = Property.objects.filter(
        category=property.category, is_published=True
    ).exclude(pk=property.pk)[:3]
    context = {"property": property, "related": related}

    if property.price and property.area_sqft:
        context["per_sqft"] = round(float(property.price) / property.area_sqft)

    images = []
    if property.main_image:
        images.append(property.main_image.url)
    images += [img.image.url for img in property.images.all()]
    context["gallery_list"] = images
    context["contact_agents"] = property.agents.all()
    if property.area:
        # Location of the blurred 100 m radius circle — never the exact spot.
        lat = float(property.latitude or property.area.latitude)
        lon = float(property.longitude or property.area.longitude)
        center_lat, center_lon = _blur_point(lat, lon, property.pk)
        context["map_center"] = {"lat": center_lat, "lon": center_lon}
        context["map_radius"] = 100

    return render(request, "properties/property_detail.html", context)


def agent_detail(request, code):
    agent = get_object_or_404(Agent, referral_code=code)
    properties = Property.objects.filter(agents=agent, is_published=True)
    context = {
        "agent": agent,
        "properties": properties,
        "is_referral": True,
    }
    return render(request, "properties/agent_detail.html", context)


def location_list(request):
    context = {"locations": Location.objects.all()}
    return render(request, "properties/location_list.html", context)


def location_detail(request, slug):
    location = get_object_or_404(Location, slug=slug)
    queryset = Property.objects.filter(is_published=True)
    properties, distances = _nearby(queryset, location)
    context = {
        "location": location,
        "properties": properties,
        "distances": distances,
        "count": len(properties),
        "map_embed": (
            "https://www.openstreetmap.org/export/embed.html?"
            f"bbox={float(location.longitude)-0.02},{float(location.latitude)-0.015},"
            f"{float(location.longitude)+0.02},{float(location.latitude)+0.015}"
            "&layer=mapnik&marker="
            f"{location.latitude},{location.longitude}"
        ),
    }
    return render(request, "properties/location_detail.html", context)


@require_POST
def inquiry_create(request, slug):
    property = get_object_or_404(Property, slug=slug)
    name = request.POST.get("name", "").strip()
    email = request.POST.get("email", "").strip()
    phone = request.POST.get("phone", "").strip()
    message = request.POST.get("message", "").strip()

    agent_id = request.POST.get("agent", "")
    agent = None
    if agent_id:
        try:
            agent_id = int(agent_id)
        except (TypeError, ValueError):
            agent_id = None
        if agent_id:
            agent = property.agents.filter(pk=agent_id).first()

    if name and email and message:
        Inquiry.objects.create(
            property=property,
            agent=agent,
            name=name,
            email=email,
            phone=phone,
            message=message,
        )

    return redirect(property.get_absolute_url())


def business(request):
    return render(request, "properties/business.html")
