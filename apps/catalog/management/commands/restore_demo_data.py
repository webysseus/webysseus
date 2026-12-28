
import shutil
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    """
    Restore Webysseus demo images and database fixture.

    This command is safe to run on every service startup:
    - Images are copied again when necessary.
    - Database fixture is loaded only when demo records are absent.
    """

    help = "Restore Webysseus demo data and media files."

    def handle(self, *args, **options):
        base_dir = Path(settings.BASE_DIR)

        fixture_path = (
            base_dir / "deployment" / "demo_seed.json"
        )

        source_media = (
            base_dir / "deployment" / "demo_media"
        )

        if not fixture_path.is_file():
            raise CommandError(
                f"Demo fixture not found: {fixture_path}"
            )

        if not source_media.is_dir():
            raise CommandError(
                f"Demo media directory not found: {source_media}"
            )

        # Restore the media files into MEDIA_ROOT.
        destination_media = Path(settings.MEDIA_ROOT)
        destination_media.mkdir(parents=True, exist_ok=True)

        copied_files = 0

        for source_file in source_media.rglob("*"):
            if not source_file.is_file():
                continue

            relative_path = source_file.relative_to(
                source_media
            )

            destination_file = (
                destination_media / relative_path
            )

            destination_file.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            shutil.copy2(
                source_file,
                destination_file,
            )

            copied_files += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Restored {copied_files} demo media files."
            )
        )

        # Load the fixture only when the demo database is empty.
        Category = apps.get_model("catalog", "Category")
        Product = apps.get_model("catalog", "Product")

        StorefrontSettings = apps.get_model(
            "storefront",
            "StorefrontSettings",
        )

        HomepageHero = apps.get_model(
            "storefront",
            "HomepageHero",
        )

        has_demo_data = (
            Category.objects.exists()
            or Product.objects.exists()
            or StorefrontSettings.objects.exists()
            or HomepageHero.objects.exists()
        )

        if has_demo_data:
            self.stdout.write(
                self.style.WARNING(
                    "Demo records already exist. Fixture was not loaded."
                )
            )
            return

        call_command(
            "loaddata",
            str(fixture_path),
            verbosity=0,
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Webysseus demo database restored successfully."
            )
        )
