
from django.core.management.base import BaseCommand

from apps.inventory.services import expire_reservations


class Command(BaseCommand):
    help = "Release expired inventory reservations."

    def handle(self, *args, **options):
        released = expire_reservations()

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully released {released} expired reservation(s)."
            )
        )
