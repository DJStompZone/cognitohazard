"""Seed baseline infection vectors and cosmetics."""
from django.core.management.base import BaseCommand

from game.models import Cosmetic, Generator


GENERATORS = [
    {
        "code": "whisper",
        "name": "Whisper",
        "description": "One host says the cursed thought out loud. Somehow this is your economy now.",
        "base_output": 1,
        "base_seconds": 3,
        "base_cost": 8,
        "output_resource": "attention",
        "unlock_hosts": 0,
        "sort_order": 10,
    },
    {
        "code": "group-chat",
        "name": "Group Chat",
        "description": "The payload enters a chat where one guy never sleeps.",
        "base_output": 7,
        "base_seconds": 8,
        "base_cost": 45,
        "output_resource": "belief",
        "unlock_hosts": 10,
        "sort_order": 20,
    },
    {
        "code": "meme-page",
        "name": "Meme Page",
        "description": "Stolen jokes, worse captions, incredible reach. Humanity had it coming.",
        "base_output": 36,
        "base_seconds": 22,
        "base_cost": 250,
        "output_resource": "attention",
        "unlock_hosts": 50,
        "sort_order": 30,
    },
    {
        "code": "podcast-mention",
        "name": "Podcast Mention",
        "description": "A man with two microphones explains the thought incorrectly for 94 minutes.",
        "base_output": 140,
        "base_seconds": 55,
        "base_cost": 1400,
        "output_resource": "belief",
        "unlock_hosts": 250,
        "sort_order": 40,
    },
    {
        "code": "corporate-training",
        "name": "Corporate Training Module",
        "description": "Mandatory exposure. Voluntary joy. Legally distinct brain rot.",
        "base_output": 600,
        "base_seconds": 140,
        "base_cost": 9000,
        "output_resource": "attention",
        "unlock_hosts": 1500,
        "sort_order": 50,
    },
    {
        "code": "children-cartoon",
        "name": "Children's Cartoon",
        "description": "The strain becomes a mascot. The merch department begins whispering.",
        "base_output": 2400,
        "base_seconds": 260,
        "base_cost": 65000,
        "output_resource": "belief",
        "unlock_hosts": 8000,
        "sort_order": 60,
    },
]

COSMETICS = [
    {
        "sku": "glitter-brain-worm",
        "name": "Glitter Brain Worm",
        "description": "A parasite, but make it fabulous.",
        "cost": 2,
        "category": "strain",
        "sort_order": 10,
    },
    {
        "sku": "premium-delusion",
        "name": "Premium Delusion",
        "description": "Belief particles shimmer with investor-grade confidence.",
        "cost": 4,
        "category": "aura",
        "sort_order": 20,
    },
    {
        "sku": "organic-growth-cape",
        "name": "Suspiciously Organic Growth Cape",
        "description": "Definitely not a pyramid. More of a triangle with ambition.",
        "cost": 6,
        "category": "profile",
        "sort_order": 30,
    },
    {
        "sku": "legally-not-a-cult",
        "name": "Legally Not A Cult",
        "description": "A tasteful title for well-adjusted referral goblins.",
        "cost": 8,
        "category": "title",
        "sort_order": 40,
    },
    {
        "sku": "nestle-mode",
        "name": "Nestlé Mode",
        "description": "Turns nearby hydration into shareholder value. Cosmetic. Mostly.",
        "cost": 12,
        "category": "theme",
        "sort_order": 50,
    },
]


class Command(BaseCommand):
    """Seed game content idempotently."""

    help = "Seed baseline Cognitohazard generators and cosmetics."

    def handle(self, *args, **options):
        for payload in GENERATORS:
            Generator.objects.update_or_create(code=payload["code"], defaults=payload)
        for payload in COSMETICS:
            Cosmetic.objects.update_or_create(sku=payload["sku"], defaults=payload)
        self.stdout.write(self.style.SUCCESS("Seeded Cognitohazard infection vectors and cosmetics."))
