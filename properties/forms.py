from django import forms

from .models import Agent, Property


class PropertyForm(forms.ModelForm):
    class Meta:
        model = Property
        fields = [
            "title", "category", "offer_type", "price", "status",
            "area", "latitude", "longitude", "description",
            "address", "city", "state", "zip_code",
            "bedrooms", "bathrooms", "area_sqft", "lot_size", "year_built",
            "features", "agent", "agents", "is_featured", "is_published", "main_image",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "features": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        agent_qs = kwargs.pop("agent_qs", None)
        super().__init__(*args, **kwargs)
        if agent_qs is not None:
            self.fields["agent"].queryset = agent_qs
            self.fields["agents"].queryset = agent_qs


class AgentForm(forms.ModelForm):
    class Meta:
        model = Agent
        fields = ["name", "email", "phone", "photo", "bio", "referral_code"]
        widgets = {
            "referral_code": forms.TextInput(attrs={"placeholder": "auto-generated"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["referral_code"].required = False
        self.fields["photo"].required = False
