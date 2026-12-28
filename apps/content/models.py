from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class PublishedContentQuerySet(models.QuerySet):
    def published(self):
        return self.filter(
            status="published",
            published_at__lte=timezone.now(),
        )


class Page(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشرشده"
        ARCHIVED = "archived", "بایگانی‌شده"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    excerpt = models.CharField(max_length=300, blank=True)
    content = models.TextField(blank=True)

    # بخش‌های صفحه فرود؛ هر بخش یک شیء JSON با نوع و محتوای مشخص است.
    sections = models.JSONField(default=list, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    meta_title = models.CharField(max_length=70, blank=True)
    meta_description = models.CharField(max_length=170, blank=True)
    canonical_url = models.URLField(blank=True)
    og_image = models.ImageField(
        upload_to="content/pages/",
        blank=True,
    )
    no_index = models.BooleanField(default=False)

    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PublishedContentQuerySet.as_manager()

    class Meta:
        ordering = ["title"]
        verbose_name = "صفحه"
        verbose_name_plural = "صفحات"

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()

        if not isinstance(self.sections, list):
            raise ValidationError({
                "sections": "بخش‌های صفحه باید یک فهرست باشند."
            })

        allowed_types = {"hero", "text", "image", "cta"}

        for section in self.sections:
            if not isinstance(section, dict):
                raise ValidationError({
                    "sections": "هر بخش باید یک شیء معتبر باشد."
                })

            if section.get("type") not in allowed_types:
                raise ValidationError({
                    "sections": (
                        "نوع بخش باید hero، text، image یا cta باشد."
                    )
                })

    def save(self, *args, **kwargs):
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()

        super().save(*args, **kwargs)

    @property
    def seo_title(self):
        return self.meta_title or self.title

    @property
    def seo_description(self):
        return self.meta_description or self.excerpt


class ArticleCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "دسته‌بندی مقاله"
        verbose_name_plural = "دسته‌بندی مقاله‌ها"

    def __str__(self):
        return self.name


class Article(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشرشده"
        ARCHIVED = "archived", "بایگانی‌شده"

    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240, unique=True)

    category = models.ForeignKey(
        ArticleCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )

    excerpt = models.CharField(max_length=350)
    content = models.TextField()

    cover_image = models.ImageField(
        upload_to="content/articles/",
        blank=True,
    )

    author = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    meta_title = models.CharField(max_length=70, blank=True)
    meta_description = models.CharField(max_length=170, blank=True)
    canonical_url = models.URLField(blank=True)
    no_index = models.BooleanField(default=False)

    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PublishedContentQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(
                fields=["status", "-published_at"],
                name="article_status_date_idx",
            ),
        ]
        verbose_name = "مقاله"
        verbose_name_plural = "مقاله‌ها"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()

        super().save(*args, **kwargs)

    @property
    def seo_title(self):
        return self.meta_title or self.title

    @property
    def seo_description(self):
        return self.meta_description or self.excerpt


class Redirect(models.Model):
    class RedirectType(models.TextChoices):
        PERMANENT = "301", "دائمی (301)"
        TEMPORARY = "302", "موقت (302)"

    source_path = models.CharField(
        max_length=500,
        unique=True,
        help_text="مسیر قدیمی مانند /old-page/",
    )

    destination_path = models.CharField(
        max_length=500,
        help_text="مسیر مقصد مانند /pages/about/",
    )

    redirect_type = models.CharField(
        max_length=3,
        choices=RedirectType.choices,
        default=RedirectType.PERMANENT,
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_path"]
        verbose_name = "ریدایرکت"
        verbose_name_plural = "ریدایرکت‌ها"

    def __str__(self):
        return f"{self.source_path} → {self.destination_path}"

    def clean(self):
        super().clean()

        if not self.source_path.startswith("/"):
            raise ValidationError({
                "source_path": "مسیر مبدا باید با / شروع شود."
            })

        if not self.destination_path.startswith("/"):
            raise ValidationError({
                "destination_path": "مسیر مقصد باید با / شروع شود."
            })

        if self.source_path == self.destination_path:
            raise ValidationError(
                "مسیر مبدا و مقصد نباید یکسان باشند."
            )