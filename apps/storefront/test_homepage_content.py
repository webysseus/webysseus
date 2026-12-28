
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.storefront.models import (
    HomepageBanner,
    HomepageHero,
    HomepageSection,
)


class HomepageHeroTests(TestCase):
    def test_hero_is_singleton(self):
        first = HomepageHero.objects.create(title="عنوان اول")
        second = HomepageHero.objects.create(title="عنوان دوم")

        self.assertEqual(first.pk, 1)
        self.assertEqual(second.pk, 1)
        self.assertEqual(HomepageHero.objects.count(), 1)
        self.assertEqual(
            HomepageHero.objects.get(pk=1).title,
            "عنوان دوم",
        )

    def test_hero_rejects_unsafe_button_url(self):
        hero = HomepageHero(
            button_url="javascript:alert(1)",
        )

        with self.assertRaises(ValidationError):
            hero.full_clean()


class HomepageBannerTests(TestCase):
    def test_scheduled_banner_is_visible_only_in_its_window(self):
        now = timezone.now()

        banner = HomepageBanner.objects.create(
            title="بنر زمان‌بندی‌شده",
            image="banners/test.jpg",
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(hours=1),
        )

        self.assertTrue(banner.is_currently_visible)

    def test_expired_banner_is_not_currently_visible(self):
        banner = HomepageBanner.objects.create(
            title="بنر منقضی‌شده",
            image="banners/expired.jpg",
            ends_at=timezone.now() - timedelta(minutes=1),
        )

        self.assertFalse(banner.is_currently_visible)

    def test_inactive_banner_is_not_currently_visible(self):
        banner = HomepageBanner.objects.create(
            title="بنر غیرفعال",
            image="banners/inactive.jpg",
            is_active=False,
        )

        self.assertFalse(banner.is_currently_visible)

    def test_end_time_must_be_after_start_time(self):
        now = timezone.now()

        banner = HomepageBanner(
            title="بنر نامعتبر",
            image="banners/invalid.jpg",
            starts_at=now,
            ends_at=now - timedelta(minutes=1),
        )

        with self.assertRaises(ValidationError):
            banner.full_clean()

    def test_banner_rejects_unsafe_link(self):
        banner = HomepageBanner(
            title="بنر نامعتبر",
            image="banners/test.jpg",
            link_url="javascript:alert(1)",
        )

        with self.assertRaises(ValidationError):
            banner.full_clean()


class HomepageSectionTests(TestCase):
    def test_section_item_limit_must_be_valid(self):
        section = HomepageSection(
            title="بخش آزمایشی",
            section_type=HomepageSection.SectionType.FEATURED_PRODUCTS,
            item_limit=0,
        )

        with self.assertRaises(ValidationError):
            section.full_clean()

    def test_section_rejects_unsafe_view_all_url(self):
        section = HomepageSection(
            title="بخش آزمایشی",
            section_type=HomepageSection.SectionType.CATEGORIES,
            view_all_url="javascript:alert(1)",
        )

        with self.assertRaises(ValidationError):
            section.full_clean()

    def test_sections_are_ordered(self):
        later = HomepageSection.objects.create(
            title="بخش دوم",
            section_type=HomepageSection.SectionType.NEW_ARRIVALS,
            sort_order=20,
        )
        earlier = HomepageSection.objects.create(
            title="بخش اول",
            section_type=HomepageSection.SectionType.FEATURED_PRODUCTS,
            sort_order=10,
        )

        sections = list(HomepageSection.objects.all())

        self.assertEqual(sections, [earlier, later])


class HomepageViewTests(TestCase):
    def test_homepage_renders_without_configured_hero(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "انتخاب‌های بهتر")

    def test_homepage_displays_configured_hero(self):
        HomepageHero.objects.create(
            eyebrow="متن آزمایشی",
            title="عنوان قابل مدیریت",
            highlight_text="متن برجسته آزمایشی",
            description="توضیحات آزمایشی صفحه اصلی",
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "عنوان قابل مدیریت")
        self.assertContains(response, "متن برجسته آزمایشی")

    def test_inactive_hero_uses_default_content(self):
        HomepageHero.objects.create(
            title="عنوان غیرفعال",
            is_active=False,
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "عنوان غیرفعال")
        self.assertContains(response, "انتخاب‌های بهتر")

    def test_expired_banner_is_not_in_homepage_context(self):
        HomepageBanner.objects.create(
            title="بنر منقضی",
            image="banners/expired.jpg",
            ends_at=timezone.now() - timedelta(minutes=1),
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            "بنر منقضی",
            [banner.title for banner in response.context["homepage_banners"]],
        )

    def test_disabled_sections_are_not_rendered(self):
        HomepageSection.objects.create(
            title="بخش غیرفعال",
            section_type=HomepageSection.SectionType.FEATURED_PRODUCTS,
            is_enabled=False,
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["homepage_sections"], [])
