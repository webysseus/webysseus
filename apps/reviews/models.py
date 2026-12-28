from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class ProductReview(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأیید شده"
        REJECTED = "rejected", "رد شده"

    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="customer_reviews",
        verbose_name="محصول",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="product_reviews",
        verbose_name="مشتری",
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
        verbose_name="امتیاز",
    )

    title = models.CharField(
        max_length=150,
        verbose_name="عنوان دیدگاه",
    )

    body = models.TextField(
        max_length=5000,
        verbose_name="متن دیدگاه",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="وضعیت بررسی",
    )

    is_verified_purchase = models.BooleanField(
        default=False,
        verbose_name="خرید تأییدشده",
    )

    moderated_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "دیدگاه محصول"
        verbose_name_plural = "دیدگاه‌های محصولات"

        constraints = [
            models.UniqueConstraint(
                fields=["product", "user"],
                name="one_review_per_customer_product",
            ),
        ]

        indexes = [
            models.Index(
                fields=["product", "status", "created_at"],
            ),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.user} ({self.rating}/5)"

    def approve(self):
        self.status = self.Status.APPROVED
        self.moderated_at = timezone.now()
        self.save(update_fields=["status", "moderated_at", "updated_at"])

    def reject(self):
        self.status = self.Status.REJECTED
        self.moderated_at = timezone.now()
        self.save(update_fields=["status", "moderated_at", "updated_at"])