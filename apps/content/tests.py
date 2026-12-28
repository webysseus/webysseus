from django.test import TestCase
from django.urls import reverse

from .models import Article, ArticleCategory, Page, Redirect


class ContentPageTests(TestCase):
    def test_published_page_is_visible(self):
        page = Page.objects.create(
            title="درباره ما",
            slug="about-us",
            content="متن درباره ما",
            status=Page.Status.PUBLISHED,
        )

        response = self.client.get(
            reverse(
                "content:page_detail",
                kwargs={"slug": page.slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "درباره ما")

    def test_draft_page_is_not_public(self):
        Page.objects.create(
            title="صفحه پیش‌نویس",
            slug="draft-page",
            status=Page.Status.DRAFT,
        )

        response = self.client.get(
            reverse(
                "content:page_detail",
                kwargs={"slug": "draft-page"},
            )
        )

        self.assertEqual(response.status_code, 404)


class ArticleTests(TestCase):
    def setUp(self):
        self.category = ArticleCategory.objects.create(
            name="راهنما",
            slug="guides",
        )

    def test_published_article_is_visible(self):
        article = Article.objects.create(
            title="راهنمای خرید",
            slug="buying-guide",
            excerpt="یک راهنمای آزمایشی",
            content="متن مقاله",
            category=self.category,
            status=Article.Status.PUBLISHED,
        )

        response = self.client.get(
            reverse(
                "content:article_detail",
                kwargs={"slug": article.slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, article.title)

    def test_draft_article_is_not_visible(self):
        Article.objects.create(
            title="پیش‌نویس",
            slug="draft-article",
            excerpt="پیش‌نویس",
            content="محتوا",
            status=Article.Status.DRAFT,
        )

        response = self.client.get(
            reverse(
                "content:article_detail",
                kwargs={"slug": "draft-article"},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_article_list_filters_by_category(self):
        Article.objects.create(
            title="مقاله راهنما",
            slug="guide-one",
            excerpt="راهنما",
            content="متن",
            category=self.category,
            status=Article.Status.PUBLISHED,
        )

        response = self.client.get(
            reverse("content:article_list"),
            {"category": "guides"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "مقاله راهنما")


class RedirectTests(TestCase):
    def test_permanent_redirect(self):
        Redirect.objects.create(
            source_path="/old-page/",
            destination_path="/content/pages/new-page/",
            redirect_type=Redirect.RedirectType.PERMANENT,
        )

        response = self.client.get("/old-page/")

        self.assertEqual(response.status_code, 301)
        self.assertEqual(
            response["Location"],
            "/content/pages/new-page/",
        )