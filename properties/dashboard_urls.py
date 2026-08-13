from django.urls import path

from . import dashboard_views

app_name = "dashboard"

urlpatterns = [
    path("dashboard/login/", dashboard_views.dashboard_login, name="login"),
    path("dashboard/logout/", dashboard_views.dashboard_logout, name="logout"),
    path("dashboard/", dashboard_views.dashboard_home, name="home"),
    path("dashboard/properties/", dashboard_views.dashboard_properties, name="properties"),
    path("dashboard/properties/add/", dashboard_views.dashboard_property_add, name="property_add"),
    path("dashboard/properties/<int:pk>/", dashboard_views.dashboard_property_edit, name="property_edit"),
    path("dashboard/properties/<int:pk>/delete/", dashboard_views.dashboard_property_delete, name="property_delete"),
    path("dashboard/gallery/<int:pk>/delete/", dashboard_views.dashboard_gallery_delete, name="gallery_delete"),
    path("dashboard/agents/", dashboard_views.dashboard_agents, name="agents"),
    path("dashboard/agents/add/", dashboard_views.dashboard_agent_add, name="agent_add"),
    path("dashboard/agents/<int:pk>/", dashboard_views.dashboard_agent_edit, name="agent_edit"),
    path("dashboard/agents/<int:pk>/delete/", dashboard_views.dashboard_agent_delete, name="agent_delete"),
    path("dashboard/inquiries/", dashboard_views.dashboard_inquiries, name="inquiries"),
    path("dashboard/inquiries/<int:pk>/toggle/", dashboard_views.dashboard_inquiry_toggle, name="inquiry_toggle"),
    path("dashboard/inquiries/<int:pk>/delete/", dashboard_views.dashboard_inquiry_delete, name="inquiry_delete"),
    path("dashboard/centers/", dashboard_views.dashboard_centers, name="centers"),
]
