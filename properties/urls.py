from django.urls import include, path

from . import views

app_name = "properties"

urlpatterns = [
    path("", views.home, name="home"),
    path("properties/", views.property_list, name="list"),
    path("properties/<slug:slug>/", views.property_detail, name="detail"),
    path("properties/<slug:slug>/inquiry/", views.inquiry_create, name="inquiry"),
    path("agent/<slug:code>/", views.agent_detail, name="agent"),
    path("locations/", views.location_list, name="locations"),
    path("locations/<slug:slug>/", views.location_detail, name="location_detail"),
    path("business/", views.business, name="business"),
]
