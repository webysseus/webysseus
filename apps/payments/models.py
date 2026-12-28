from django.db import models


class Payment(models.Model):
    class Provider(models.TextChoices):
        ZARINPAL = "zarinpal", "زرین‌پال"
        ZIBAL = "zibal", "زیبال"
        IDPAY = "idpay", "آیدی‌پی"
        NEXTPAY = "nextpay", "نکست‌پی"
        SAMAN = "saman", "سامان"
        MELLAT = "mellat", "به‌پرداخت ملت"
        MANUAL = "manual", "پرداخت کارت‌به‌کارت"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پرداخت"
        SUCCEEDED = "succeeded", "موفق"
        FAILED = "failed", "ناموفق"
        CANCELLED = "cancelled", "لغو شده"
        REVIEW = "review", "نیازمند بررسی"

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="payments",
    )

    provider = models.CharField(
        max_length=20,
        choices=Provider.choices,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    # Amount is stored in integer Rial.
    amount_rial = models.PositiveBigIntegerField()

    # Gateway identifiers.
    authority = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
    )

    reference_id = models.CharField(
        max_length=100,
        blank=True,
    )

    card_pan = models.CharField(
        max_length=30,
        blank=True,
    )

    failure_code = models.CharField(
        max_length=50,
        blank=True,
    )

    failure_message = models.TextField(blank=True)

    # Store only relevant gateway response data.
    gateway_response = models.JSONField(default=dict, blank=True)

    verified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["order", "status"]),
            models.Index(fields=["provider", "authority"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "authority"],
                condition=~models.Q(authority=""),
                name="unique_payment_provider_authority",
            ),
            models.UniqueConstraint(
                fields=["provider", "reference_id"],
                condition=~models.Q(reference_id=""),
                name="unique_payment_provider_reference",
            ),
        ]
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"

    def __str__(self):
        return f"{self.order.order_number} - {self.get_status_display()}"