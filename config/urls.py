from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path

from django.views.static import serve

from apps.accounts.oauth_views import google_login
from apps.storefront.views import home

from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse

from apps.content.sitemaps import (
    ArticleSitemap,
    PageSitemap,
    StaticViewSitemap,
)


sitemaps = {
    "static": StaticViewSitemap,
    "pages": PageSitemap,
    "articles": ArticleSitemap,
}

urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path("account/", include("apps.accounts.urls")),
    path("cart/", include("apps.cart.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("oauth/google/login/", google_login, name="google_login"),
    path("oauth/", include("allauth.urls")),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("orders/", include("apps.orders.urls")),
    path("payments/", include("apps.payments.urls")),
    path("returns/", include("apps.returns.urls")),
    path(
    "notifications/",
    include("apps.notifications.urls"),
    ),
    path("content/", include("apps.content.urls")),

    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
    ),

    path(
        "robots.txt",
        lambda request: HttpResponse(
            "User-agent: *\n"
            "Allow: /\n"
            "Disallow: /admin/\n"
            "Disallow: /account/\n"
            "Disallow: /cart/\n"
            "Disallow: /orders/\n"
            "Disallow: /payments/\n"
            "Sitemap: "
            f"{request.scheme}://{request.get_host()}/sitemap.xml\n",
            content_type="text/plain",
        ),
        name="robots_txt",
    ),

    path(
    "reviews/",
    include("apps.reviews.urls"),
    ),

    path("wishlist/", include("apps.wishlist.urls")),

    path("staff/reports/", include("apps.analytics.urls")),
    
    re_path(
        r"^(?P<path>.+)/$",
        lambda request, path: (
            __import__(
                "apps.content.views",
                fromlist=["redirect_legacy_path"],
            ).redirect_legacy_path(request)
        ),
    ),

]

# Development only. In production, Nginx should serve uploaded media.
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )


# Temporary media serving for the Render demo only.
# Do not use this as a permanent production media solution.
if getattr(settings, "DEMO_SERVE_MEDIA", False):
    urlpatterns.insert(
        0,
        re_path(
            r"^media/(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    )