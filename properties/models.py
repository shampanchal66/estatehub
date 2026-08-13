import math

from django.contrib.auth.models import User
from django.db import models
from django.utils.text import slugify


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in kilometres between two coordinates."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(a))


class Center(models.Model):
    """A business center/branch that registers its own agents and properties."""
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug, n = base, 1
            while Center.objects.filter(slug=slug).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Location(models.Model):
    """An area/neighbourhood clients can search by. Exact addresses are never shown publicly."""
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    class Meta:
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Agent(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to="agents/", blank=True, null=True)
    bio = models.TextField(blank=True)
    center = models.ForeignKey(
        Center, on_delete=models.PROTECT, related_name="agents", null=True, blank=True
    )
    referral_code = models.SlugField(unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.referral_code:
            base = slugify(self.name)[:40] or "agent"
            code, n = base, 1
            while Agent.objects.filter(referral_code=code).exists():
                code = f"{base}-{n}"
                n += 1
            self.referral_code = code
        super().save(*args, **kwargs)

    def get_referral_url(self):
        from django.urls import reverse

        return reverse("properties:agent", kwargs={"code": self.referral_code})


class Property(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PENDING = "pending", "Pending"
        SOLD = "sold", "Sold"
        OFF_MARKET = "off_market", "Off Market"

    class OfferType(models.TextChoices):
        SALE = "sale", "For Sale"
        RENT = "rent", "For Rent"

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="properties"
    )
    agent = models.ForeignKey(
        Agent, on_delete=models.PROTECT, related_name="properties"
    )
    agents = models.ManyToManyField(
        Agent, related_name="assigned_properties", blank=True,
        help_text="All business agents a client may contact about this property.",
    )
    area = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="properties",
        null=True, blank=True, help_text="Displayed neighbourhood. Exact address stays private.",
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    offer_type = models.CharField(max_length=10, choices=OfferType.choices, default=OfferType.SALE)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True)
    zip_code = models.CharField(max_length=20, blank=True)
    bedrooms = models.PositiveIntegerField(default=1)
    bathrooms = models.PositiveIntegerField(default=1)
    area_sqft = models.PositiveIntegerField(default=0)
    lot_size = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="in square feet")
    year_built = models.PositiveIntegerField(blank=True, null=True)
    features = models.TextField(blank=True, help_text="One feature per line — e.g. 'Swimming pool', 'Garage'.")
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    main_image = models.ImageField(upload_to="properties/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse

        return reverse("properties:detail", kwargs={"slug": self.slug})

    def public_area(self):
        return self.area.name if self.area else self.city

    def distance_km(self, lat, lon):
        if not self.latitude or not self.longitude:
            return None
        return haversine_km(float(self.latitude), float(self.longitude), lat, lon)

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)
            slug, n = base, 1
            while Property.objects.filter(slug=slug).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)


class PropertyImage(models.Model):
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="properties/gallery/")
    caption = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.property.title} - {self.caption or self.id}"


class Employee(models.Model):
    """A staff member who manages a center's properties, agents and leads."""
    class Role(models.TextChoices):
        MANAGER = "manager", "Center Manager"
        STAFF = "staff", "Staff"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="employee")
    center = models.ForeignKey(
        Center, on_delete=models.PROTECT, related_name="employees"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STAFF)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.center.name})"


class Inquiry(models.Model):
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="inquiries"
    )
    agent = models.ForeignKey(
        Agent, on_delete=models.PROTECT, related_name="inquiries", null=True, blank=True
    )
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} -> {self.property.title}"
