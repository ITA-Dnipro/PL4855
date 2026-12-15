import django.db.models.deletion
from django.db import migrations, models

HERO = {
    "title": "Where startups meet investors",
    "subtitle": (
        "Present your idea, find partners and funding to grow your business "
        "in Ukraine."
    ),
    "cta_text": "Join",
}

HERO_IMAGES = [
    "/media/hero/1.jpg",
    "/media/hero/2.jpg",
    "/media/hero/3.jpg",
    "/media/hero/4.jpg",
]

FOR_WHOM_CARDS = [
    {
        "icon": "startup",
        "title": "Startups",
        "desc": "Create a profile, present your project and get noticed by investors.",
    },
    {
        "icon": "investor",
        "title": "Investors",
        "desc": (
            "Browse and filter startups, save the promising ones and contact "
            "founders directly."
        ),
    },
    {
        "icon": "designer",
        "title": "Creators and craftspeople",
        "desc": "Show your products and find partners to scale your small business.",
    },
]

WHY_WORTH_ITEMS = [
    {
        "title": "One account, two roles",
        "desc": "Act as a startup and as an investor from a single profile.",
    },
    {
        "title": "Direct communication",
        "desc": "Secure messaging between startups and investors inside the platform.",
    },
    {
        "title": "Stay up to date",
        "desc": "Get notified about project updates and interested investors.",
    },
    {
        "title": "Support for Ukraine's economy",
        "desc": "Help local businesses grow and create new jobs.",
    },
]

FOOTER_LINKS = {
    "left": [
        ("About us", "/about/"),
        ("Startups", "/startups/"),
        ("Investors", "/investors/"),
    ],
    "right": [
        ("Privacy policy", "/privacy/"),
        ("Terms of use", "/terms/"),
        ("Contacts", "/contacts/"),
    ],
}


def create_landing_content(apps, schema_editor):
    HeroSection = apps.get_model("content", "HeroSection")
    HeroImage = apps.get_model("content", "HeroImage")
    ForWhomCard = apps.get_model("content", "ForWhomCard")
    WhyWorthItem = apps.get_model("content", "WhyWorthItem")
    FooterLink = apps.get_model("content", "FooterLink")

    hero = HeroSection.objects.create(**HERO)
    HeroImage.objects.bulk_create(
        HeroImage(hero=hero, image_url=url, order=order)
        for order, url in enumerate(HERO_IMAGES, start=1)
    )
    ForWhomCard.objects.bulk_create(
        ForWhomCard(order=order, **card)
        for order, card in enumerate(FOR_WHOM_CARDS, start=1)
    )
    WhyWorthItem.objects.bulk_create(
        WhyWorthItem(order=order, **item)
        for order, item in enumerate(WHY_WORTH_ITEMS, start=1)
    )
    FooterLink.objects.bulk_create(
        FooterLink(column=column, label=label, url=url, order=order)
        for column, links in FOOTER_LINKS.items()
        for order, (label, url) in enumerate(links, start=1)
    )


def delete_landing_content(apps, schema_editor):
    for model_name in ("HeroSection", "ForWhomCard", "WhyWorthItem", "FooterLink"):
        apps.get_model("content", model_name).objects.all().delete()


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="FooterLink",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "column",
                    models.CharField(
                        choices=[("left", "Left"), ("right", "Right")], max_length=5
                    ),
                ),
                ("label", models.CharField(max_length=100)),
                ("url", models.CharField(max_length=500)),
                ("order", models.PositiveIntegerField(default=0)),
            ],
            options={
                "ordering": ["column", "order", "id"],
            },
        ),
        migrations.CreateModel(
            name="ForWhomCard",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("icon", models.CharField(max_length=50)),
                ("title", models.CharField(max_length=255)),
                ("desc", models.TextField()),
                ("order", models.PositiveIntegerField(default=0)),
            ],
            options={
                "ordering": ["order", "id"],
            },
        ),
        migrations.CreateModel(
            name="HeroSection",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("title", models.CharField(max_length=255)),
                ("subtitle", models.TextField(blank=True)),
                ("cta_text", models.CharField(max_length=100)),
            ],
            options={
                "ordering": ["id"],
            },
        ),
        migrations.CreateModel(
            name="WhyWorthItem",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("title", models.CharField(max_length=255)),
                ("desc", models.TextField()),
                ("order", models.PositiveIntegerField(default=0)),
            ],
            options={
                "ordering": ["order", "id"],
            },
        ),
        migrations.CreateModel(
            name="HeroImage",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("image_url", models.CharField(max_length=500)),
                ("order", models.PositiveIntegerField(default=0)),
                (
                    "hero",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="images",
                        to="content.herosection",
                    ),
                ),
            ],
            options={
                "ordering": ["order", "id"],
            },
        ),
        migrations.RunPython(create_landing_content, delete_landing_content),
    ]
