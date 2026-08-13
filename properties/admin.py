from django.contrib import admin

from .models import (
    Agent,
    Category,
    Center,
    Employee,
    Inquiry,
    Location,
    Property,
    PropertyImage,
)


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1


@admin.register(Center)
class CenterAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "phone", "email"]
    search_fields = ["name", "city"]


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ["name", "latitude", "longitude"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name"]


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "phone", "center", "referral_code"]
    list_filter = ["center"]
    search_fields = ["name", "email", "referral_code"]


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "offer_type",
        "price",
        "area",
        "status",
        "is_featured",
        "is_published",
        "created_at",
    ]
    list_filter = ["offer_type", "status", "is_featured", "is_published", "area", "agent__center"]
    search_fields = ["title", "address", "city", "description"]
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ["agents"]
    inlines = [PropertyImageInline]
    list_editable = ["status", "is_featured", "is_published"]
    autocomplete_fields = ["agent", "category", "area"]


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "property", "agent", "is_read", "created_at"]
    list_filter = ["is_read", "created_at"]
    search_fields = ["name", "email", "message"]
    list_editable = ["is_read"]


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ["user", "center", "role"]
    list_filter = ["center", "role"]
    search_fields = ["user__username", "user__first_name"]
