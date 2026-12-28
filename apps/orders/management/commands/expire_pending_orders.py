from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import StockReservation
from apps.inventory.services import release_reservation

from apps.orders.models import Order


class Command(BaseCommand):
    help = "Expire unpaid orders and release their stock reservations."

    def handle(self, *args, **options):
        now = timezone.now()

        expired_orders = Order.objects.filter(
            status=Order.Status.PENDING_PAYMENT,
            expires_at__lte=now,
        )

        expired_count = 0

        for order_id in expired_orders.values_list("pk", flat=True):
            with transaction.atomic():
                order = Order.objects.filter(
                    pk=order_id,
                    status=Order.Status.PENDING_PAYMENT,
                    expires_at__lte=now,
                ).first()

                if order is None:
                    continue

                reservations = StockReservation.objects.filter(
                    reference=order.order_number,
                    status=StockReservation.Status.ACTIVE,
                )

                for reservation in reservations:
                    release_reservation(reservation=reservation)

                order.status = Order.Status.EXPIRED
                order.save(update_fields=["status", "updated_at"])

                expired_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"{expired_count} pending order(s) expired."
            )
        )