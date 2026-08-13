import io
import time
import urllib.error
import urllib.request

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from properties.models import Property, PropertyImage

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) EstateHub/1.0"}

# Verified Indian residential/commercial/land photos from Wikimedia Commons.
# key = property title; value = (main image url, [gallery urls])
IMAGES = {
    "3BHK Luxury Apartment in Kothrud": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/0/02/Contemporary_Three-Storey_Residential_Building_with_External_Staircase_%E2%80%93_Urban_Design_in_India.jpg/1280px-Contemporary_Three-Storey_Residential_Building_with_External_Staircase_%E2%80%93_Urban_Design_in_India.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e4/Golf_Edge_Apartment_Hyderabad.jpg/1280px-Golf_Edge_Apartment_Hyderabad.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9b/A_residential_apartment_in_Hitec_City%2C_Hyderabad.jpg/1280px-A_residential_apartment_in_Hitec_City%2C_Hyderabad.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/3/35/Residential_Building%2C_Hyderabad%2C_20022015.jpg/1280px-Residential_Building%2C_Hyderabad%2C_20022015.jpg",
        ],
    ),
    "2BHK Apartment in Baner": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Firuz-Ara_Apartment_Building%2C_Mumbai.jpg/500px-Firuz-Ara_Apartment_Building%2C_Mumbai.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/4/40/Apartment_Building_Under_Construction_-_14_Ajay_Nagar_-_Dum_Dum_-_Kolkata_2017-08-08_4114.JPG/500px-Apartment_Building_Under_Construction_-_14_Ajay_Nagar_-_Dum_Dum_-_Kolkata_2017-08-08_4114.JPG",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/3/35/Residential_Building%2C_Hyderabad%2C_20022015.jpg/1280px-Residential_Building%2C_Hyderabad%2C_20022015.jpg",
        ],
    ),
    "4BHK Designer Villa in Bavdhan": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/5/50/Aerial_view_of_Bastora_Villa_in_Goa.jpg/1280px-Aerial_view_of_Bastora_Villa_in_Goa.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/20191205_Haveli_Khazanchi%2C_Gali_Khazanchi%2C_Old_Delhi_0631_6740.jpg/1280px-20191205_Haveli_Khazanchi%2C_Gali_Khazanchi%2C_Old_Delhi_0631_6740.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/6/63/20191205_Haveli_Khazanchi%2C_Gali_Khazanchi%2C_Old_Delhi_0635_6745.jpg/500px-20191205_Haveli_Khazanchi%2C_Gali_Khazanchi%2C_Old_Delhi_0635_6745.jpg",
        ],
    ),
    "Independent House in Hadapsar": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7f/Modern_gray_house_in_Punjab.jpg/500px-Modern_gray_house_in_Punjab.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/3/39/Modern_residential_architecture_with_curved_design_and_exposed_brick_in_Mysore%2C_India.jpg/1280px-Modern_residential_architecture_with_curved_design_and_exposed_brick_in_Mysore%2C_India.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fe/Kerala_house%2C_Delhi_-_Visit_During_WCI_2016_%284%29.jpg/1280px-Kerala_house%2C_Delhi_-_Visit_During_WCI_2016_%284%29.jpg",
        ],
    ),
    "Fully Furnished Studio in Koregaon Park": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9b/A_residential_apartment_in_Hitec_City%2C_Hyderabad.jpg/1280px-A_residential_apartment_in_Hitec_City%2C_Hyderabad.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e4/Golf_Edge_Apartment_Hyderabad.jpg/1280px-Golf_Edge_Apartment_Hyderabad.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Firuz-Ara_Apartment_Building%2C_Mumbai.jpg/500px-Firuz-Ara_Apartment_Building%2C_Mumbai.jpg",
        ],
    ),
    "Glamping Villa in Aundh": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/2/25/20191205_Haveli_Khazanchi%2C_Gali_Khazanchi%2C_Old_Delhi_0632_6743.jpg/1280px-20191205_Haveli_Khazanchi%2C_Gali_Khazanchi%2C_Old_Delhi_0632_6743.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/5/50/Aerial_view_of_Bastora_Villa_in_Goa.jpg/1280px-Aerial_view_of_Bastora_Villa_in_Goa.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ac/Kerala_house%2C_Delhi_-_Visit_During_WCI_2016_%282%29.jpg/500px-Kerala_house%2C_Delhi_-_Visit_During_WCI_2016_%282%29.jpg",
        ],
    ),
    "3BHK Garden Townhouse in Wakad": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/3/39/Modern_residential_architecture_with_curved_design_and_exposed_brick_in_Mysore%2C_India.jpg/1280px-Modern_residential_architecture_with_curved_design_and_exposed_brick_in_Mysore%2C_India.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7f/Modern_gray_house_in_Punjab.jpg/500px-Modern_gray_house_in_Punjab.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ac/Kerala_house%2C_Delhi_-_Visit_During_WCI_2016_%282%29.jpg/500px-Kerala_house%2C_Delhi_-_Visit_During_WCI_2016_%282%29.jpg",
        ],
    ),
    "Premium Showroom on MG Road": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e5/FabIndia_outlet%2C_Khan_Market%2C_New_Delhi.jpg/500px-FabIndia_outlet%2C_Khan_Market%2C_New_Delhi.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7f/Busy_market_on_Ajmal_Khan_Road%2C_Karolbagh%2C_New_Delhi.JPG/1280px-Busy_market_on_Ajmal_Khan_Road%2C_Karolbagh%2C_New_Delhi.JPG",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4d/New_Delhi_India_~Khan_Market.jpg/1280px-New_Delhi_India_~Khan_Market.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/8/84/A_market_in_Chandni_Chowk%2C_Delhi.JPG/500px-A_market_in_Chandni_Chowk%2C_Delhi.JPG",
        ],
    ),
    "Residential Plot in Undri": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cc/A_view_of_newly_planted_crops_on_farmland%2C_framed_by_trees_and_fencing%2C_captured_in_Akola%2C_Maharashtra%2C_India%2C_on_5_July_2025..jpg/1280px-A_view_of_newly_planted_crops_on_farmland%2C_framed_by_trees_and_fencing%2C_captured_in_Akola%2C_Maharashtra%2C_India%2C_on_5_July_2025..jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1f/A_farmland_in_a_village%2C_India_%282017%29.jpg/1280px-A_farmland_in_a_village%2C_India_%282017%29.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/b/bc/Farmland_in_Allahabad%2CIndia.jpg/1280px-Farmland_in_Allahabad%2CIndia.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2c/Farmland_in_the_village_of_Targaon%2C_Maharashtra_2.jpg/500px-Farmland_in_the_village_of_Targaon%2C_Maharashtra_2.jpg",
        ],
    ),
    "2BHK Smart Flat in Hinjawadi": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/4/40/Apartment_Building_Under_Construction_-_14_Ajay_Nagar_-_Dum_Dum_-_Kolkata_2017-08-08_4114.JPG/500px-Apartment_Building_Under_Construction_-_14_Ajay_Nagar_-_Dum_Dum_-_Kolkata_2017-08-08_4114.JPG",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c2/Firuz-Ara_Apartment_Building%2C_Mumbai.jpg/500px-Firuz-Ara_Apartment_Building%2C_Mumbai.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cc/High_rise_Buildings_in_New_Delhi%2C_India_02.jpg/1280px-High_rise_Buildings_in_New_Delhi%2C_India_02.jpg",
        ],
    ),
    "3BHK Family Flat in Pimple Saudagar": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/3/35/Residential_Building%2C_Hyderabad%2C_20022015.jpg/1280px-Residential_Building%2C_Hyderabad%2C_20022015.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9b/A_residential_apartment_in_Hitec_City%2C_Hyderabad.jpg/1280px-A_residential_apartment_in_Hitec_City%2C_Hyderabad.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e4/Golf_Edge_Apartment_Hyderabad.jpg/1280px-Golf_Edge_Apartment_Hyderabad.jpg",
        ],
    ),
    "Luxury Penthouse in Viman Nagar": (
        "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cc/High_rise_Buildings_in_New_Delhi%2C_India_02.jpg/1280px-High_rise_Buildings_in_New_Delhi%2C_India_02.jpg",
        [
            "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0e/HighRise_Mumbai.JPG/500px-HighRise_Mumbai.JPG",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/1/19/A_skyscraper_in_Mumbai_from_railway_station.jpg/1280px-A_skyscraper_in_Mumbai_from_railway_station.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4f/%22High-rise_office_towers_lit_up_at_night_in_Hi-Tech_City%2C_Hyderabad_%E2%80%93_View_of_Sattva_and_adjacent_buildings%22.jpg/1280px-%22High-rise_office_towers_lit_up_at_night_in_Hi-Tech_City%2C_Hyderabad_%E2%80%93_View_of_Sattva_and_adjacent_buildings%22.jpg",
            "https://upload.wikimedia.org/wikipedia/commons/thumb/1/10/High_rise_Buildings_in_New_Delhi%2C_India_03.jpg/1280px-High_rise_Buildings_in_New_Delhi%2C_India_03.jpg",
        ],
    ),
}


def fetch(url):
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3 + attempt * 6)
                continue
            raise
        except Exception:
            time.sleep(3 + attempt * 4)
    raise RuntimeError(f"gave up on {url}")


def file_name(url, i):
    # stable-ish local name derived from the thumb URL
    part = url.split("/commons/thumb/", 1)[-1].split("/", 2)
    stem = part[1]
    stem = stem.replace("%2C", ",").replace("%E2%80%93", "-").replace("%28", "(").replace("%29", ")")
    stem = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in stem)
    ext = ".jpg"
    if i:
        return f"{stem[:80]}_{i}{ext}"
    return f"{stem[:80]}{ext}"


class Command(BaseCommand):
    help = "Attach real Indian property photos (from Wikimedia Commons) to the Pune seed data."

    def handle(self, *args, **options):
        done = 0
        for title, (main_url, gallery) in IMAGES.items():
            p = Property.objects.filter(title=title).first()
            if not p:
                self.stdout.write(self.style.WARNING(f"missing property: {title}"))
                continue
            # clear old images (Unsplash / placeholders)
            p.images.all().delete()
            if p.main_image:
                p.main_image.delete(save=False)
            # main
            data = fetch(main_url)
            p.main_image.save(file_name(main_url, 0), ContentFile(data), save=True)
            time.sleep(1.0)
            # gallery
            for i, u in enumerate(gallery, start=1):
                try:
                    gdata = fetch(u)
                    img = PropertyImage(property=p, caption=f"{title} view {i}")
                    img.image.save(file_name(u, i), ContentFile(gdata), save=True)
                    time.sleep(1.0)
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"  gallery {i} failed: {e}"))
            self.stdout.write(self.style.SUCCESS(f"  {title} ({len(p.images.all())} photos)"))
            done += 1
        self.stdout.write(self.style.SUCCESS(f"Done: {done} properties updated with Indian images."))
