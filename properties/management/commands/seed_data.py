import io

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from properties.models import (
    Agent,
    Category,
    Center,
    Employee,
    Inquiry,
    Location,
    Property,
    PropertyImage,
)


class Command(BaseCommand):
    help = "Seed the database with Pune, India real estate demo data."

    def handle(self, *args, **options):
        centers = self.seed_centers()
        locations = self.seed_locations()
        agents = self.seed_agents(centers)
        self.seed_categories()
        self.seed_properties(locations, agents)
        self.seed_inquiry()
        self.seed_employees(centers)
        self.seed_placeholder_images()

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Center.objects.count()} centers, {Location.objects.count()} locations, "
            f"{Category.objects.count()} categories, {Agent.objects.count()} agents, "
            f"{Property.objects.count()} properties, {Employee.objects.count()} employees."
        ))

    def seed_centers(self):
        data = [
            ("EstateHub Pune HQ", "2nd Floor, Westend Terraces, Baner Road, Baner", "Pune", "+91 20 4000 5000", "pune@estatehub.in"),
            ("EstateHub Koregaon Park", "Platina Towers, North Main Road, Koregaon Park", "Pune", "+91 20 4000 6000", "kp@estatehub.in"),
            ("EstateHub Hinjawadi", "Office 9, Amar Paradigm, Hinjawadi IT Park", "Pune", "+91 20 4000 7000", "hinjewadi@estatehub.in"),
        ]
        centers = {}
        for name, address, city, phone, email in data:
            center, _ = Center.objects.get_or_create(
                name=name,
                defaults={"address": address, "city": city, "phone": phone, "email": email},
            )
            centers[name] = center
        return centers

    def seed_locations(self):
        # (area name, lat, lon, description)
        data = [
            ("Kothrud", 18.5074, 73.8077, "Family favourite in western Pune with schools, hospitals and the Paud Road food stretch."),
            ("Baner", 18.5591, 73.7902, "Trendy suburb near Balewadi High Street — cafés, tech parks and new high-rises."),
            ("Bavdhan", 18.5143, 73.7765, "Serene hillside locality with villas, plotted homes and clean air."),
            ("Wakad", 18.5841, 73.7676, "Popular for young professionals — close to Hinjawadi IT Park and the Ring Road."),
            ("Aundh", 18.5638, 73.8105, "Well-established central-western area with tree-lined streets and easy commutes."),
            ("Koregaon Park", 18.5375, 73.8910, "Pune's lifestyle lane — boutique shops, cafés and premium residences."),
            ("Viman Nagar", 18.5679, 73.9143, "Near the new airport terminal, with malls, schools and modern apartments."),
            ("Hadapsar", 18.5089, 73.9260, "Eastern Pune hub with Magarpatta City and affordable family housing."),
            ("Hinjawadi", 18.5986, 73.7241, "The IT corridor heartland — apartments, rentals and booming infrastructure."),
            ("Pimple Saudagar", 18.5936, 73.7951, "Growing suburb north of Baner with schools, hospitals and new projects."),
            ("Undri", 18.4560, 73.9060, "South-eastern locality with plotted development and affordable villas."),
            ("MG Road Pune", 18.5163, 73.8460, "Pune's prime commercial spine for retail, showrooms and offices."),
        ]
        locations = {}
        for name, lat, lon, desc in data:
            loc, _ = Location.objects.get_or_create(
                name=name,
                defaults={"latitude": lat, "longitude": lon, "description": desc},
            )
            locations[name] = loc
        return locations

    def seed_agents(self, centers):
        data = [
            ("Priya Sharma", "priya@estatehub.in", "8766744104", "Western Pune specialist — Kothrud, Baner & Aundh apartments and villas.", "EstateHub Pune HQ"),
            ("Rahul Verma", "rahul@estatehub.in", "8766744104", "Independent houses, townhomes and plots across Hadapsar, Undri & Wakad.", "EstateHub Pune HQ"),
            ("Ananya Iyer", "ananya@estatehub.in", "8766744104", "Koregaon Park & Viman Nagar premium residences and penthouses.", "EstateHub Koregaon Park"),
            ("Vikram Mehta", "vikram@estatehub.in", "8766744104", "Hinjawadi IT-corridor rentals and MG Road commercial spaces.", "EstateHub Hinjawadi"),
        ]
        agents = {}
        for name, email, phone, bio, center_name in data:
            agent, _ = Agent.objects.get_or_create(
                email=email,
                defaults={"name": name, "phone": phone, "bio": bio, "center": centers[center_name]},
            )
            if agent.center is None:
                agent.center = centers[center_name]
                agent.save(update_fields=["center"])
            agents[name] = agent
        return agents

    def seed_categories(self):
        for name in ["Apartment", "Villa", "Independent House", "Townhouse", "Commercial", "Land"]:
            Category.objects.get_or_create(name=name)

    def seed_properties(self, locations, agents):
        props = [
            dict(title="3BHK Luxury Apartment in Kothrud", category="Apartment", agent="Priya Sharma",
                 area="Kothrud", lat=18.5083, lon=73.8062,
                 offer_type=Property.OfferType.SALE, price=18500000, address="Blue Ridge, Paud Road", city="Pune",
                 state="MH", zip_code="411038", bedrooms=3, bathrooms=3, area_sqft=1450, year_built=2019,
                 is_featured=True, is_published=True,
                 description="Spacious 3BHK with a west-facing balcony overlooking the hills. Clubhouse, gym, 24x7 security and covered parking. Minutes from good schools, hospitals and the Paud Road food stretch."),
            dict(title="2BHK Apartment in Baner", category="Apartment", agent="Priya Sharma",
                 area="Baner", lat=18.5604, lon=73.7918,
                 offer_type=Property.OfferType.RENT, price=32000, address="Aster Residency, Baner Road", city="Pune",
                 state="MH", zip_code="411045", bedrooms=2, bathrooms=2, area_sqft=950, year_built=2018,
                 is_featured=True, is_published=True,
                 description="Renovated 2BHK with a large balcony, modular kitchen and power backup. Walking distance to Balewadi High Street cafés and the metro."),
            dict(title="4BHK Designer Villa in Bavdhan", category="Villa", agent="Priya Sharma",
                 area="Bavdhan", lat=18.5150, lon=73.7770,
                 offer_type=Property.OfferType.SALE, price=32000000, address="Adintek Society, Uday Baug", city="Pune",
                 state="MH", zip_code="411021", bedrooms=4, bathrooms=5, area_sqft=3900, year_built=2020,
                 is_featured=True, is_published=True,
                 description="Gated-community designer villa with a private garden, home theatre, smart-home automation and two covered car parks. Quiet hillside setting close to Baner amenities."),
            dict(title="Independent House in Hadapsar", category="Independent House", agent="Rahul Verma",
                 area="Hadapsar", lat=18.5095, lon=73.9252,
                 offer_type=Property.OfferType.SALE, price=14500000, address="Ganesh Nagar, Sassoon Road", city="Pune",
                 state="MH", zip_code="411028", bedrooms=3, bathrooms=3, area_sqft=1400, year_built=2014,
                 is_featured=False, is_published=True,
                 description="Vaastu-compliant independent house with a terrace and courtyard. Close to Magarpatta City and Pune's Ring Road — a great family home with clear title."),
            dict(title="Fully Furnished Studio in Koregaon Park", category="Apartment", agent="Ananya Iyer",
                 area="Koregaon Park", lat=18.5382, lon=73.8900,
                 offer_type=Property.OfferType.RENT, price=22000, address="Lane 5, Near Raymond Ground", city="Pune",
                 state="MH", zip_code="411001", bedrooms=1, bathrooms=1, area_sqft=420, year_built=2016,
                 is_featured=False, is_published=True,
                 description="Furnished studio for working professionals. Utilities on own meter, fast Wi-Fi ready, secure building with CCTV and visitor parking. Steps from KP cafés."),
            dict(title="Glamping Villa in Aundh", category="Villa", agent="Priya Sharma",
                 area="Aundh", lat=18.5625, lon=73.8090,
                 offer_type=Property.OfferType.RENT, price=95000, address="Vishal Nagar, Aundh", city="Pune",
                 state="MH", zip_code="411027", bedrooms=4, bathrooms=4, area_sqft=3000, year_built=2019,
                 is_featured=False, is_published=True,
                 description="Boutique villa with a pool, landscaped garden and open-air dining. Tree-lined streets, ample parking and great access to both Baner and the city centre."),
            dict(title="3BHK Garden Townhouse in Wakad", category="Townhouse", agent="Rahul Verma",
                 area="Wakad", lat=18.5850, lon=73.7680,
                 offer_type=Property.OfferType.SALE, price=19500000, address="Marvel Deluxe, Datta Mandir Chowk", city="Pune",
                 state="MH", zip_code="411057", bedrooms=3, bathrooms=3, area_sqft=1750, year_built=2017,
                 is_featured=False, is_published=True,
                 description="End-unit garden townhouse with a private lawn and two covered car parks. Close to Hinjawadi IT Park, the Metro and the Ring Road shops."),
            dict(title="Premium Showroom on MG Road", category="Commercial", agent="Vikram Mehta",
                 area="MG Road Pune", lat=18.5170, lon=73.8450,
                 offer_type=Property.OfferType.RENT, price=400000, address="Icon Plaza, MG Road", city="Pune",
                 state="MH", zip_code="411001", bedrooms=0, bathrooms=3, area_sqft=2600, year_built=2015,
                 is_featured=False, is_published=True,
                 description="Prime retail showroom on Pune's busiest commercial stretch. Glass façade, high footfall, ample parking and a mezzanine storage area. Corner location."),
            dict(title="Residential Plot in Undri", category="Land", agent="Rahul Verma",
                 area="Undri", lat=18.4569, lon=73.9054,
                 offer_type=Property.OfferType.SALE, price=8500000, address="NIBM-Undri Road, Plot 21", city="Pune",
                 state="MH", zip_code="411060", bedrooms=0, bathrooms=0, area_sqft=0, lot_size=2400, year_built=None,
                 is_featured=False, is_published=True,
                 description="Clear-title residential plot with all approvals done. Ideal for a duplex home near NIBM and the southern IT parks. Betterment charges paid, ready to build."),
            dict(title="2BHK Smart Flat in Hinjawadi", category="Apartment", agent="Vikram Mehta",
                 area="Hinjawadi", lat=18.5980, lon=73.7225,
                 offer_type=Property.OfferType.RENT, price=28000, address="Aster Court, Hinjawadi Phase 2", city="Pune",
                 state="MH", zip_code="411057", bedrooms=2, bathrooms=2, area_sqft=1050, year_built=2021,
                 is_featured=False, is_published=True,
                 description="Modern 2BHK with smart-home features, clubhouse access and a spacious balcony. Close to the IT parks, food kiosks and the metro extension."),
            dict(title="3BHK Family Flat in Pimple Saudagar", category="Apartment", agent="Priya Sharma",
                 area="Pimple Saudagar", lat=18.5945, lon=73.7940,
                 offer_type=Property.OfferType.SALE, price=12500000, address="Sanskruti Heights, Rahatni Road", city="Pune",
                 state="MH", zip_code="411017", bedrooms=3, bathrooms=2, area_sqft=1200, year_built=2016,
                 is_featured=False, is_published=True,
                 description="Well-planned 3BHK in a trusted society with ample car park, rainwater harvesting and a garden. Walking distance to schools and hospitals."),
            dict(title="Luxury Penthouse in Viman Nagar", category="Apartment", agent="Ananya Iyer",
                 area="Viman Nagar", lat=18.5688, lon=73.9140,
                 offer_type=Property.OfferType.SALE, price=65000000, address="Skyline One, Airport Road", city="Pune",
                 state="MH", zip_code="411014", bedrooms=4, bathrooms=5, area_sqft=4100, year_built=2020,
                 is_featured=True, is_published=True,
                 description="Rare full-floor penthouse with panoramic city views, a private terrace, three car park slots and dedicated concierge. Minutes from the airport and Phoenix Mall."),
        ]

        for item in props:
            item = dict(item)
            cat = Category.objects.get(name=item.pop("category"))
            agent = agents[item.pop("agent")]
            area = locations[item.pop("area")]
            lat = item.pop("lat")
            lon = item.pop("lon")
            property, _ = Property.objects.get_or_create(
                title=item.pop("title"),
                defaults={**item, "category": cat, "agent": agent, "area": area,
                          "latitude": lat, "longitude": lon},
            )
            property.agents.add(agent)
            if agent.center:
                for other in Agent.objects.filter(center=agent.center).exclude(pk=agent.pk):
                    property.agents.add(other)

        features_map = {
            "3BHK Luxury Apartment in Kothrud": ["Hill-facing balcony", "Clubhouse", "Gym", "Modular kitchen", "Covered parking", "24x7 security"],
            "2BHK Apartment in Baner": ["Modular kitchen", "Power backup", "Near High Street", "Elevators", "24x7 water"],
            "4BHK Designer Villa in Bavdhan": ["Private garden", "Home theatre", "Smart home", "Two car parks", "Gated community"],
            "Independent House in Hadapsar": ["Terrace & courtyard", "Vaastu-compliant", "Ring Road nearby", "Clear title", "Water storage"],
            "Fully Furnished Studio in Koregaon Park": ["Fully furnished", "Wi-Fi ready", "CCTV security", "Visitor parking", "Power backup"],
            "Glamping Villa in Aundh": ["Private pool", "Landscaped garden", "Open-air dining", "Ample parking", "Central location"],
            "3BHK Garden Townhouse in Wakad": ["Private lawn", "Two car parks", "Near Metro", "Gated community", "Close to IT Park"],
            "Premium Showroom on MG Road": ["Glass façade", "High footfall", "Adequate parking", "Mezzanine storage", "Corner location"],
            "Residential Plot in Undri": ["Clear title", "Approvals done", "Build-ready", "Wide approach road", "Near NIBM"],
            "2BHK Smart Flat in Hinjawadi": ["Smart home", "Clubhouse", "Power backup", "Near metro", "24x7 security"],
            "3BHK Family Flat in Pimple Saudagar": ["Ample car park", "Rainwater harvesting", "Garden", "Close to schools", "Society-gated"],
            "Luxury Penthouse in Viman Nagar": ["Private terrace", "Three car bays", "Dedicated concierge", "City views", "Smart automation"],
        }
        for p in Property.objects.all():
            if p.title in features_map and not p.features:
                p.features = "\n".join(features_map[p.title])
                p.save(update_fields=["features"])

    def seed_inquiry(self):
        p = Property.objects.filter(title="3BHK Luxury Apartment in Kothrud").first()
        if p:
            Inquiry.objects.get_or_create(
                property=p,
                agent=p.agent,
                name="Rohan Gupta",
                email="rohan@example.com",
                phone="+91 98220 12345",
                message="Is the 3BHK still available? I'd like to schedule a site visit this weekend.",
                is_read=False,
            )

    def seed_employees(self, centers):
        users = [
            ("manager1", "Manager One", "EstateHub Pune HQ", Employee.Role.MANAGER),
            ("staff1", "Staff One", "EstateHub Koregaon Park", Employee.Role.STAFF),
        ]
        for username, first, center_name, role in users:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first, "email": f"{username}@estatehub.in", "is_staff": False},
            )
            if created:
                user.set_password("admin12345")
                user.save()
            if not hasattr(user, "employee"):
                Employee.objects.create(user=user, center=centers[center_name], role=role)

    def seed_placeholder_images(self):
        if Property.objects.filter(main_image__isnull=True).exists():
            hero = io.BytesIO(
                b'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800"><rect width="1200" height="800" fill="#8ba7c7"/><rect x="200" y="350" width="800" height="350" fill="#d9d2c0"/><rect x="250" y="250" width="120" height="100" fill="#9c8f7b"/><rect x="500" y="200" width="300" height="150" fill="#cfc4a8"/><polygon points="200,350 600,180 1000,350" fill="#b04a3a"/><rect x="260" y="420" width="80" height="80" fill="#7a889e"/><rect x="820" y="420" width="80" height="80" fill="#7a889e"/></svg>'
            )
            for p in Property.objects.filter(main_image__isnull=True):
                p.main_image.save(f"{p.slug}.svg", ContentFile(hero.getvalue()), save=True)
                if not p.images.exists():
                    PropertyImage.objects.create(property=p, image=ContentFile(hero.getvalue()), caption=f"{p.title} view")