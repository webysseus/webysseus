from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Article, Page


class StaticViewSitemap(Sitemap):
    priority = 0.8
    changefreq = "weekly"

    def items(self):
        return ["home", "content:article_list"]

    def location(self, item):
        return reverse(item)


class PageSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return Page.objects.published().filter(no_index=False)

    def location(self, obj):
        return reverse(
            "content:page_detail",
            kwargs={"slug": obj.slug},
        )

    def lastmod(self, obj):
        return obj.updated_at


class ArticleSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Article.objects.published().filter(no_index=False)

    def location(self, obj):
        return reverse(
            "content:article_detail",
            kwargs={"slug": obj.slug},
        )

    def lastmod(self, obj):
        return obj.updated_at