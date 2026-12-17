from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from opportunities.models import Opportunity
from portfolio.models import ArtField
from users.models import OrganizerProfile, User

# Lažne prilike za lokalno testiranje.
# "days_to_deadline" = koliko dana od danas je rok za prijavu (minus = rok je prošao)
PLACEHOLDER_OPPORTUNITIES = [
    {
        "title": "Zagrebački salon mladih",
        "type": "exhibition",
        "field": "Slikarstvo",
        "status": "open",
        "days_to_deadline": 30,
        "address": "Zagreb",
        "latitude": "45.815399",
        "longitude": "15.966568",
        "reward": "Nagrada publike 500 EUR",
    },
    {
        "title": "Natječaj Fotografija grada",
        "type": "competition",
        "field": "Fotografija",
        "status": "open",
        "days_to_deadline": 20,
        "address": "Split",
        "latitude": "43.508133",
        "longitude": "16.440193",
        "reward": "1000 EUR i izložba",
    },
    {
        "title": "Radionica keramike i kiparstva",
        "type": "workshop",
        "field": "Kiparstvo",
        "status": "open",
        "days_to_deadline": 14,
        "address": "Rijeka",
        "latitude": "45.327063",
        "longitude": "14.442176",
        "reward": "",
    },
    {
        "title": "Digitalna umjetnost: Nove granice",
        "type": "exhibition",
        "field": "Digitalna umjetnost",
        "status": "open",
        "days_to_deadline": 45,
        "address": "Osijek",
        "latitude": "45.554962",
        "longitude": "18.695514",
        "reward": "Honorar 300 EUR",
    },
    {
        "title": "Ljetna izložba skulptura",
        "type": "exhibition",
        "field": "Kiparstvo",
        "status": "closed",
        "days_to_deadline": -5,
        "address": "Zadar",
        "latitude": "44.119371",
        "longitude": "15.231365",
        "reward": "",
    },
    {
        "title": "Natječaj za mural (u pripremi)",
        "type": "competition",
        "field": "Slikarstvo",
        "status": "preparation",
        "days_to_deadline": 60,
        "address": "Pula",
        "latitude": "44.866624",
        "longitude": "13.849580",
        "reward": "2000 EUR",
    },
]


class Command(BaseCommand):
    help = "Dodaje lažne prilike za testiranje. Može se pokrenuti više puta."

    def handle(self, *args, **options):
        # lažni organizator kojem pripadaju sve lažne prilike
        user, _ = User.objects.get_or_create(
            email="seed-organizer@example.com",
            defaults={"display_name": "Placeholder Organizator", "role": User.Role.ORGANIZER},
        )
        organizer, _ = OrganizerProfile.objects.get_or_create(
            user=user,
            defaults={"name": "Placeholder galerija", "approved": True},
        )

        now = timezone.now()
        new_count = 0

        for data in PLACEHOLDER_OPPORTUNITIES:
            # ako prilika s tim naslovom već postoji, preskačemo je
            if Opportunity.objects.filter(organizer=organizer, title=data["title"]).exists():
                continue

            deadline = now + timedelta(days=data["days_to_deadline"])
            published_at = None if data["status"] == "preparation" else now

            Opportunity.objects.create(
                organizer=organizer,
                title=data["title"],
                type=data["type"],
                field=ArtField.objects.get(name=data["field"]),
                status=data["status"],
                description="Lažna prilika za testiranje.",
                deadline=deadline.date(),
                address=data["address"],
                latitude=data["latitude"],
                longitude=data["longitude"],
                starts_at=deadline + timedelta(days=15),
                ends_at=deadline + timedelta(days=20),
                age_criteria="18-35",
                reward=data["reward"],
                published_at=published_at,
            )
            new_count += 1

        self.stdout.write(f"Dodano novih prilika: {new_count}")
