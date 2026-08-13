import io
import urllib.request

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from properties.models import Agent, Property, PropertyImage

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) EstateHub/1.0"}

W = "w=1600&q=80&auto=format&fit=crop"

# property title -> (main image, [gallery images])
IMAGES = {
    "3BHK Luxury Apartment in Kothrud": (
        "https://images.unsplash.com/photo-1568605114967-8130f3a36994",
        [
            "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
            "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2",
            "https://images.unsplash.com/photo-1556911220-bff31c812dba",
            "https://images.unsplash.com/photo-1513694203232-719a280e022f",
            "https://images.unsplash.com/photo-1586023492125-27b2c045efd7",
        ],
    ),
    "2BHK Apartment in Baner": (
        "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267",
        [
            "https://images.unsplash.com/photo-1493809842364-78817add7ffb",
            "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85",
            "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14",
            "https://images.unsplash.com/photo-1567767292278-a4f21aa2d36e",
        ],
    ),
    "4BHK Designer Villa in Bavdhan": (
        "https://images.unsplash.com/photo-1613490493576-7fde63acd811",
        [
            "https://images.unsplash.com/photo-1600585154340-be6161a56a0c",
            "https://images.unsplash.com/photo-1617806118233-18e1de247200",
            "https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3",
            "https://images.unsplash.com/photo-1600585154526-990dced4db0d",
            "https://images.unsplash.com/photo-1600566753086-00f18fb6b3ea",
        ],
    ),
    "Independent House in Hadapsar": (
        "https://images.unsplash.com/photo-1570129477492-45c003edd2be",
        [
            "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2",
            "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85",
            "https://images.unsplash.com/photo-1598928506311-c55ded91a20c",
        ],
    ),
    "Fully Furnished Studio in Koregaon Park": (
        "https://images.unsplash.com/photo-1493809842364-78817add7ffb",
        [
            "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267",
            "https://images.unsplash.com/photo-1554995207-c18c203602cb",
            "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85",
        ],
    ),
    "Glamping Villa in Aundh": (
        "https://images.unsplash.com/photo-1512917774080-9991f1c4c750",
        [
            "https://images.unsplash.com/photo-1600585154340-be6161a56a0c",
            "https://images.unsplash.com/photo-1554995207-c18c203602cb",
            "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14",
            "https://images.unsplash.com/photo-1600047509807-ba8f99d2cdde",
        ],
    ),
    "3BHK Garden Townhouse in Wakad": (
        "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
        [
            "https://images.unsplash.com/photo-1568605114967-8130f3a36994",
            "https://images.unsplash.com/photo-1556911220-bff31c812dba",
            "https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3",
        ],
    ),
    "Premium Showroom on MG Road": (
        "https://images.unsplash.com/photo-1441986300917-64674bd600d8",
        [
            "https://images.unsplash.com/photo-1555396273-367ea4eb4db5",
            "https://images.unsplash.com/photo-1497366811353-6870744d04b2",
            "https://images.unsplash.com/photo-1556742049-0cfed4f6a45d",
        ],
    ),
    "Residential Plot in Undri": (
        "https://images.unsplash.com/photo-1500382017468-9049fed747ef",
        [
            "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05",
            "https://images.unsplash.com/photo-1441974231531-c6227db76b6e",
            "https://images.unsplash.com/photo-1470252649378-9c29740c9fa8",
        ],
    ),
    "2BHK Smart Flat in Hinjawadi": (
        "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267",
        [
            "https://images.unsplash.com/photo-1493809842364-78817add7ffb",
            "https://images.unsplash.com/photo-1554995207-c18c203602cb",
            "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2",
        ],
    ),
    "3BHK Family Flat in Pimple Saudagar": (
        "https://images.unsplash.com/photo-1568605114967-8130f3a36994",
        [
            "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9",
            "https://images.unsplash.com/photo-1556911220-bff31c812dba",
            "https://images.unsplash.com/photo-1513694203232-719a280e022f",
        ],
    ),
    "Luxury Penthouse in Viman Nagar": (
        "https://images.unsplash.com/photo-1613490493576-7fde63acd811",
        [
            "https://images.unsplash.com/photo-1600585154340-be6161a56a0c",
            "https://images.unsplash.com/photo-1617806118233-18e1de247200",
            "https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3",
            "https://images.unsplash.com/photo-1600585154526-990dced4db0d",
        ],
    ),
}

AGENTS = {
    "Priya Sharma": "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2",
    "Rahul Verma": "https://images.unsplash.com/photo-1560250097-0b93528c311a",
    "Ananya Iyer": "https://images.unsplash.com/photo-1531123897727-8f129e1688ce",
    "Vikram Mehta": "https://images.unsplash.com/photo-1564564295391-7f24f26f568b",
}

HERO = "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9"


def fetch(url, params):
    full = f"{url}?{params}"
    req = urllib.request.Request(full, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def slug_name(url, i=0):
    pid = url.split("/photo-")[-1].split("?")[0]
    return f"{pid[:10]}_{i}.jpg"


class Command(BaseCommand):
    help = "Download real property & agent photos and attach them to the data."

    def handle(self, *args, **options):
        self.stdout.write("Downloading property images...")
        for title, (main_url, gallery) in IMAGES.items():
            p = Property.objects.filter(title=title).first()
            if not p:
                continue
            changed = False
            if not p.main_image:
                data = fetch(main_url, W)
                p.main_image.save(slug_name(main_url), ContentFile(data), save=True)
                changed = True
                self.stdout.write(f"  main image -> {p.title}")
            existing = {i.image.name.split("/")[-1] for i in p.images.all()}
            for i, u in enumerate(gallery):
                fname = slug_name(u, i)
                if fname in existing:
                    continue
                data = fetch(u, W)
                img = PropertyImage(property=p, caption=f"{p.title} view {i + 1}")
                img.image.save(fname, ContentFile(data), save=True)
                changed = True
            if changed:
                self.stdout.write(f"  gallery ({len(p.images.all())} photos) -> {p.title}")

        self.stdout.write("Downloading agent photos...")
        for name, url in AGENTS.items():
            agent = Agent.objects.filter(name=name).first()
            if agent and not agent.photo:
                data = fetch(url, "w=400&q=80&auto=format&fit=crop")
                agent.photo.save(slug_name(url), ContentFile(data), save=True)
                self.stdout.write(f"  photo -> {agent.name}")

        self.stdout.write(self.style.SUCCESS("Real images loaded successfully."))
