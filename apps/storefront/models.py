from django.core.cache import cache
from django.core.validators import RegexValidator
from django.db import models


HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message="رنگ باید با فرمت HEX مانند #245C4B وارد شود.",
)


class StorefrontSettings(models.Model):
    """
    Global branding and storefront configuration.

    Only one settings record is intended to exist.
    """

    class Theme(models.TextChoices):
        LIGHT = "light", "روشن"
        DARK = "dark", "تاریک"

    class Font(models.TextChoices):
        VAZIRMATN = "Vazirmatn", "وزیرمتن"
        TAHOMA = "Tahoma", "Tahoma"
        SYSTEM = "system-ui", "فونت پیش‌فرض سیستم"

    store_name = models.CharField(
        "نام فروشگاه",
        max_length=120,
        default="وبیسیوس",
    )
    brand_name_latin = models.CharField(
        "نام لاتین برند",
        max_length=120,
        default="webysseus",
    )
    tagline = models.CharField(
        "شعار فروشگاه",
        max_length=255,
        default="تجربه‌ای تازه از خرید آنلاین با وبیسیوس",
        blank=True,
    )
    description = models.TextField(
        "توضیحات فروشگاه",
        default="تجربه‌ای تازه از خرید آنلاین با وبیسیوس",
        blank=True,
    )
    footer_description = models.TextField(
        "توضیحات فوتر",
        default="تجربه‌ای تازه از خرید آنلاین با وبیسیوس",
        blank=True,
    )

    logo = models.ImageField(
        "لوگو",
        upload_to="storefront/branding/",
        blank=True,
    )
    favicon = models.ImageField(
        "فاوآیکون",
        upload_to="storefront/branding/",
        blank=True,
    )

    primary_color = models.CharField(
        "رنگ اصلی",
        max_length=7,
        default="#245C4B",
        validators=[HEX_COLOR_VALIDATOR],
    )
    primary_hover_color = models.CharField(
        "رنگ اصلی هنگام هاور",
        max_length=7,
        default="#194737",
        validators=[HEX_COLOR_VALIDATOR],
    )
    primary_soft_color = models.CharField(
        "رنگ ملایم اصلی",
        max_length=7,
        default="#E4EEE8",
        validators=[HEX_COLOR_VALIDATOR],
    )
    accent_color = models.CharField(
        "رنگ تأکیدی",
        max_length=7,
        default="#C69B58",
        validators=[HEX_COLOR_VALIDATOR],
    )

    font_family = models.CharField(
        "فونت فروشگاه",
        max_length=40,
        choices=Font.choices,
        default=Font.VAZIRMATN,
    )
    default_theme = models.CharField(
        "پوسته پیش‌فرض",
        max_length=10,
        choices=Theme.choices,
        default=Theme.LIGHT,
    )
    allow_customer_theme_override = models.BooleanField(
        "امکان انتخاب پوسته توسط مشتری",
        default=True,
    )

    announcement_enabled = models.BooleanField(
        "نمایش نوار اطلاع‌رسانی",
        default=True,
    )
    announcement_text = models.CharField(
        "متن نوار اطلاع‌رسانی",
        max_length=255,
        default="تجربه‌ای تازه از خرید آنلاین با وبیسیوس",
        blank=True,
    )

    contact_phone = models.CharField(
        "تلفن تماس",
        max_length=30,
        blank=True,
    )
    contact_email = models.EmailField(
        "ایمیل تماس",
        blank=True,
    )
    contact_address = models.TextField(
        "نشانی فروشگاه",
        blank=True,
    )

    instagram_url = models.URLField("اینستاگرام", blank=True)
    telegram_url = models.URLField("تلگرام", blank=True)
    whatsapp_url = models.URLField("واتساپ", blank=True)

    updated_at = models.DateTimeField(
        "آخرین بروزرسانی",
        auto_now=True,
    )

    CACHE_KEY = "webysseus_storefront_settings"

    class Meta:
        verbose_name = "تنظیمات فروشگاه"
        verbose_name_plural = "تنظیمات فروشگاه"

    def __str__(self):
        return f"تنظیمات {self.store_name}"

    def save(self, *args, **kwargs):
        self.pk = 1
        kwargs.pop("force_insert", None)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        cache.delete(self.CACHE_KEY)
        return super().delete(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        
        settings_object = cache.get(cls.CACHE_KEY)

        if settings_object is None:
            settings_object, _ = cls.objects.get_or_create(
                pk=1,
                defaults={},
            )
            cache.set(cls.CACHE_KEY, settings_object, 300)

        return settings_object



from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class HomepageHero(models.Model):
    """Editable content for the main homepage hero."""

    eyebrow = models.CharField(
        "متن بالای عنوان",
        max_length=120,
        default="به دنیای وبیسیوس خوش آمدید",
        blank=True,
    )
    title = models.CharField(
        "عنوان اصلی",
        max_length=180,
        default="انتخاب‌های بهتر،",
    )
    highlight_text = models.CharField(
        "متن برجسته",
        max_length=180,
        default="تجربه خرید متفاوت.",
        blank=True,
    )
    description = models.TextField(
        "توضیحات",
        max_length=500,
        default="محصولات مورد نیازتان را با تجربه‌ای ساده، سریع و مطمئن پیدا کنید.",
        blank=True,
    )
    image = models.ImageField(
        "تصویر اصلی",
        upload_to="storefront/homepage/",
        blank=True,
    )
    button_text = models.CharField(
        "متن دکمه اصلی",
        max_length=80,
        default="مشاهده دسته‌بندی‌ها",
        blank=True,
    )
    button_url = models.CharField(
        "لینک دکمه اصلی",
        max_length=500,
        default="/catalog/",
        blank=True,
    )
    secondary_button_text = models.CharField(
        "متن دکمه دوم",
        max_length=80,
        default="محصولات منتخب",
        blank=True,
    )
    secondary_button_url = models.CharField(
        "لینک دکمه دوم",
        max_length=500,
        default="#featured",
        blank=True,
    )
    is_active = models.BooleanField("نمایش در صفحه اصلی", default=True)
    updated_at = models.DateTimeField("آخرین بروزرسانی", auto_now=True)

    class Meta:
        verbose_name = "محتوای اصلی صفحه خانه"
        verbose_name_plural = "محتوای اصلی صفحه خانه"

    def __str__(self):
        return "محتوای اصلی صفحه خانه"

    def clean(self):
        super().clean()
        for field_name in ("button_url", "secondary_button_url"):
            value = getattr(self, field_name, "").strip()
            if value and not (
                value.startswith("/")
                or value.startswith("https://")
                or value.startswith("http://")
                or value.startswith("#")
            ):
                raise ValidationError({
                    field_name: "لینک باید یک مسیر داخلی یا آدرس HTTP/HTTPS باشد."
                })

    def save(self, *args, **kwargs):
        self.pk = 1

        # A singleton must update its existing row,
        # even when objects.create() requests force_insert.
        kwargs.pop("force_insert", None)

        super().save(*args, **kwargs)


class HomepageBanner(models.Model):
    """A scheduled promotional banner displayed on the homepage."""

    title = models.CharField("عنوان", max_length=160)
    subtitle = models.CharField("توضیحات کوتاه", max_length=250, blank=True)
    image = models.ImageField(
        "تصویر بنر",
        upload_to="storefront/banners/",
    )
    link_url = models.CharField(
        "لینک مقصد",
        max_length=500,
        blank=True,
        help_text="مسیر داخلی مانند /catalog/ یا آدرس کامل HTTPS",
    )
    button_text = models.CharField("متن دکمه", max_length=80, blank=True)
    is_active = models.BooleanField("فعال", default=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)
    starts_at = models.DateTimeField(
        "شروع نمایش",
        null=True,
        blank=True,
    )
    ends_at = models.DateTimeField(
        "پایان نمایش",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین بروزرسانی", auto_now=True)

    class Meta:
        ordering = ["sort_order", "-created_at"]
        indexes = [
            models.Index(
                fields=["is_active", "sort_order"],
                name="home_banner_active_order_idx",
            ),
        ]
        verbose_name = "بنر صفحه اصلی"
        verbose_name_plural = "بنرهای صفحه اصلی"

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()

        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({
                "ends_at": "زمان پایان باید بعد از زمان شروع باشد."
            })

        value = self.link_url.strip()
        if value and not (
            value.startswith("/")
            or value.startswith("https://")
            or value.startswith("http://")
        ):
            raise ValidationError({
                "link_url": "لینک باید یک مسیر داخلی یا آدرس HTTP/HTTPS باشد."
            })

    @property
    def is_currently_visible(self):
        now = timezone.now()
        return (
            self.is_active
            and (self.starts_at is None or self.starts_at <= now)
            and (self.ends_at is None or self.ends_at > now)
        )


class HomepageSection(models.Model):
    """Configurable product/category sections on the homepage."""

    class SectionType(models.TextChoices):
        FEATURED_PRODUCTS = "featured_products", "محصولات منتخب"
        NEW_ARRIVALS = "new_arrivals", "تازه‌ترین محصولات"
        CATEGORIES = "categories", "دسته‌بندی‌ها"

    title = models.CharField("عنوان بخش", max_length=150)
    subtitle = models.CharField("توضیحات بخش", max_length=250, blank=True)
    section_type = models.CharField(
        "نوع بخش",
        max_length=30,
        choices=SectionType.choices,
    )
    is_enabled = models.BooleanField("فعال", default=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)
    item_limit = models.PositiveSmallIntegerField(
        "تعداد موارد",
        default=8,
    )
    show_view_all = models.BooleanField("نمایش لینک مشاهده همه", default=True)
    view_all_text = models.CharField(
        "متن لینک مشاهده همه",
        max_length=80,
        default="مشاهده همه",
    )
    view_all_url = models.CharField(
        "لینک مشاهده همه",
        max_length=500,
        blank=True,
    )
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین بروزرسانی", auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        indexes = [
            models.Index(
                fields=["is_enabled", "sort_order"],
                name="home_section_enabled_order_idx",
            ),
        ]
        verbose_name = "بخش صفحه اصلی"
        verbose_name_plural = "بخش‌های صفحه اصلی"

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()

        if not 1 <= self.item_limit <= 24:
            raise ValidationError({
                "item_limit": "تعداد موارد باید بین ۱ تا ۲۴ باشد."
            })

        value = self.view_all_url.strip()
        if value and not (
            value.startswith("/")
            or value.startswith("https://")
            or value.startswith("http://")
        ):
            raise ValidationError({
                "view_all_url": "لینک باید یک مسیر داخلی یا آدرس HTTP/HTTPS باشد."
            })
