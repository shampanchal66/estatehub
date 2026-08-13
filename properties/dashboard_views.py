from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import AgentForm, PropertyForm
from .models import Agent, Category, Center, Employee, Inquiry, Location, Property, PropertyImage


def get_context_user(request):
    """Return (employee, center). Superusers see everything; employees see their center only."""
    if request.user.is_superuser:
        return None, None
    employee = getattr(request.user, "employee", None)
    if not employee:
        return None, None
    return employee, employee.center


def _deny(request):
    return render(request, "dashboard/no_access.html", status=403)


def dashboard_login(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            return redirect(reverse("dashboard:home"))
    else:
        form = AuthenticationForm(request)
    return render(request, "dashboard/login.html", {"form": form})


@login_required
def dashboard_logout(request):
    auth_logout(request)
    return redirect(reverse("dashboard:login"))


@login_required
def dashboard_home(request):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        properties = Property.objects.all()
        agents = Agent.objects.all()
        inquiries = Inquiry.objects.all()
    elif employee:
        properties = Property.objects.filter(agent__center=center)
        agents = Agent.objects.filter(center=center)
        inquiries = Inquiry.objects.filter(
            Q(property__agent__center=center) | Q(agent__center=center)
        )
    else:
        return _deny(request)

    unread = inquiries.filter(is_read=False).count()
    recent = inquiries[:5]
    context = {
        "employee": employee,
        "center": center,
        "stats": {
            "properties": properties.count(),
            "published": properties.filter(is_published=True).count(),
            "agents": agents.count(),
            "inquiries": inquiries.count(),
            "unread": unread,
        },
        "recent_inquiries": recent,
        "recent_properties": properties[:5],
        "section": "overview",
    }
    return render(request, "dashboard/overview.html", context)


@login_required
def dashboard_properties(request):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        queryset = Property.objects.all()
    elif employee:
        queryset = Property.objects.filter(agent__center=center)
    else:
        return _deny(request)

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    if q:
        queryset = queryset.filter(
            Q(title__icontains=q) | Q(city__icontains=q) | Q(agent__name__icontains=q)
        )
    if status:
        queryset = queryset.filter(status=status)

    paginator = Paginator(queryset, 12)
    context = {
        "employee": employee,
        "center": center,
        "properties": paginator.get_page(request.GET.get("page")),
        "status_choices": Property.Status.choices,
        "filters": {"q": q, "status": status},
        "section": "properties",
    }
    return render(request, "dashboard/properties.html", context)


@login_required
def dashboard_property_add(request):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        agent_qs = Agent.objects.all()
    elif employee:
        agent_qs = Agent.objects.filter(center=center)
    else:
        return _deny(request)

    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES, agent_qs=agent_qs)
        if form.is_valid():
            property = form.save()
            if request.FILES.getlist("gallery"):
                for f in request.FILES.getlist("gallery"):
                    PropertyImage.objects.create(property=property, image=f)
            messages.success(request, f'Property "{property.title}" created.')
            return redirect(reverse("dashboard:property_edit", args=[property.pk]))
    else:
        form = PropertyForm(agent_qs=agent_qs)

    context = {
        "employee": employee,
        "center": center,
        "form": form,
        "categories": Category.objects.all(),
        "locations": Location.objects.all(),
        "section": "properties",
        "title": "Add Property",
    }
    return render(request, "dashboard/property_form.html", context)


@login_required
def dashboard_property_edit(request, pk):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        property = get_object_or_404(Property, pk=pk)
        agent_qs = Agent.objects.all()
    elif employee:
        property = get_object_or_404(
            Property.objects.filter(agent__center=center), pk=pk
        )
        agent_qs = Agent.objects.filter(center=center)
    else:
        return _deny(request)

    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES, instance=property, agent_qs=agent_qs)
        if form.is_valid():
            property = form.save()
            if request.FILES.getlist("gallery"):
                for f in request.FILES.getlist("gallery"):
                    PropertyImage.objects.create(property=property, image=f)
            messages.success(request, "Property updated.")
            return redirect(reverse("dashboard:property_edit", args=[property.pk]))
    else:
        form = PropertyForm(instance=property, agent_qs=agent_qs)

    context = {
        "employee": employee,
        "center": center,
        "form": form,
        "property": property,
        "categories": Category.objects.all(),
        "locations": Location.objects.all(),
        "section": "properties",
        "title": "Edit Property",
    }
    return render(request, "dashboard/property_form.html", context)


@login_required
def dashboard_property_delete(request, pk):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        property = get_object_or_404(Property, pk=pk)
    elif employee:
        property = get_object_or_404(
            Property.objects.filter(agent__center=center), pk=pk
        )
    else:
        return _deny(request)
    title = property.title
    property.delete()
    messages.success(request, f'Property "{title}" deleted.')
    return redirect(reverse("dashboard:properties"))


@login_required
def dashboard_gallery_delete(request, pk):
    employee, center = get_context_user(request)
    img = get_object_or_404(PropertyImage, pk=pk)
    if not (request.user.is_superuser or (employee and img.property.agent.center == center)):
        return _deny(request)
    img.delete()
    messages.success(request, "Gallery photo removed.")
    return redirect(reverse("dashboard:property_edit", args=[img.property.pk]))


@login_required
def dashboard_agents(request):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        queryset = Agent.objects.all()
    elif employee:
        queryset = Agent.objects.filter(center=center)
    else:
        return _deny(request)

    queryset = queryset.annotate(num_props=Count("properties"), num_leads=Count("inquiries"))
    q = request.GET.get("q", "").strip()
    if q:
        queryset = queryset.filter(Q(name__icontains=q) | Q(email__icontains=q))

    context = {
        "employee": employee,
        "center": center,
        "agents": queryset,
        "filters": {"q": q},
        "section": "agents",
    }
    return render(request, "dashboard/agents.html", context)


@login_required
def dashboard_agent_add(request):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        center_qs = Center.objects.all()
    elif employee:
        center_qs = Center.objects.filter(pk=center.pk)
    else:
        return _deny(request)

    if request.method == "POST":
        form = AgentForm(request.POST, request.FILES)
        if form.is_valid():
            agent = form.save(commit=False)
            agent.center = center_qs.first()
            agent.save()
            messages.success(request, f'Agent "{agent.name}" registered.')
            return redirect(reverse("dashboard:agents"))
    else:
        form = AgentForm()

    context = {
        "employee": employee,
        "center": center,
        "form": form,
        "section": "agents",
        "title": "Register Agent",
    }
    return render(request, "dashboard/agent_form.html", context)


@login_required
def dashboard_agent_edit(request, pk):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        agent = get_object_or_404(Agent, pk=pk)
        center_qs = Center.objects.all()
    elif employee:
        agent = get_object_or_404(Agent.objects.filter(center=center), pk=pk)
        center_qs = Center.objects.filter(pk=center.pk)
    else:
        return _deny(request)

    if request.method == "POST":
        form = AgentForm(request.POST, request.FILES, instance=agent)
        if form.is_valid():
            agent = form.save(commit=False)
            agent.center = center_qs.first()
            agent.save()
            messages.success(request, "Agent updated.")
            return redirect(reverse("dashboard:agents"))
    else:
        form = AgentForm(instance=agent)

    context = {
        "employee": employee,
        "center": center,
        "form": form,
        "agent": agent,
        "section": "agents",
        "title": "Edit Agent",
    }
    return render(request, "dashboard/agent_form.html", context)


@login_required
def dashboard_agent_delete(request, pk):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        agent = get_object_or_404(Agent, pk=pk)
    elif employee:
        agent = get_object_or_404(Agent.objects.filter(center=center), pk=pk)
    else:
        return _deny(request)
    name = agent.name
    agent.delete()
    messages.success(request, f'Agent "{name}" removed.')
    return redirect(reverse("dashboard:agents"))


@login_required
def dashboard_inquiries(request):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        queryset = Inquiry.objects.all()
    elif employee:
        queryset = Inquiry.objects.filter(
            Q(property__agent__center=center) | Q(agent__center=center)
        )
    else:
        return _deny(request)

    q = request.GET.get("q", "").strip()
    read = request.GET.get("read", "").strip()
    if q:
        queryset = queryset.filter(
            Q(name__icontains=q) | Q(email__icontains=q) | Q(property__title__icontains=q)
        )
    if read in ("read", "unread"):
        queryset = queryset.filter(is_read=(read == "read"))

    paginator = Paginator(queryset, 15)
    context = {
        "employee": employee,
        "center": center,
        "inquiries": paginator.get_page(request.GET.get("page")),
        "filters": {"q": q, "read": read},
        "section": "inquiries",
    }
    return render(request, "dashboard/inquiries.html", context)


@login_required
def dashboard_inquiry_toggle(request, pk):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        inquiry = get_object_or_404(Inquiry, pk=pk)
    elif employee:
        inquiry = get_object_or_404(
            Inquiry.objects.filter(
                Q(property__agent__center=center) | Q(agent__center=center)
            ),
            pk=pk,
        )
    else:
        return _deny(request)
    inquiry.is_read = not inquiry.is_read
    inquiry.save(update_fields=["is_read"])
    return redirect(request.GET.get("next") or reverse("dashboard:inquiries"))


@login_required
def dashboard_inquiry_delete(request, pk):
    employee, center = get_context_user(request)
    if request.user.is_superuser:
        inquiry = get_object_or_404(Inquiry, pk=pk)
    elif employee:
        inquiry = get_object_or_404(
            Inquiry.objects.filter(
                Q(property__agent__center=center) | Q(agent__center=center)
            ),
            pk=pk,
        )
    else:
        return _deny(request)
    inquiry.delete()
    messages.success(request, "Inquiry deleted.")
    return redirect(reverse("dashboard:inquiries"))


@login_required
def dashboard_centers(request):
    if not request.user.is_superuser:
        return _deny(request)
    centers = Center.objects.annotate(
        num_agents=Count("agents"), num_employees=Count("employees")
    )
    context = {"centers": centers, "section": "centers"}
    return render(request, "dashboard/centers.html", context)
