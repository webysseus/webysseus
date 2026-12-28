from django.http import Http404, HttpResponsePermanentRedirect
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import cache_page

from .models import Article, ArticleCategory, Page, Redirect


def page_detail(request, slug):
    page = get_object_or_404(
        Page.objects.published(),
        slug=slug,
    )

    return render(
        request,
        "content/page_detail.html",
        {"page": page},
    )


def article_list(request):
    articles = (
        Article.objects.published()
        .select_related("category", "author")
    )

    categories = ArticleCategory.objects.all()

    category_slug = request.GET.get("category", "").strip()

    if category_slug:
        articles = articles.filter(category__slug=category_slug)

    return render(
        request,
        "content/article_list.html",
        {
            "articles": articles,
            "categories": categories,
            "selected_category": category_slug,
        },
    )


def article_detail(request, slug):
    article = get_object_or_404(
        Article.objects.published().select_related(
            "category",
            "author",
        ),
        slug=slug,
    )

    return render(
        request,
        "content/article_detail.html",
        {"article": article},
    )


def redirect_legacy_path(request):
    """
    Redirect only paths explicitly configured in the admin.
    """
    source_path = request.path

    redirect = Redirect.objects.filter(
        source_path=source_path,
        is_active=True,
    ).first()

    if redirect is None:
        raise Http404

    response_class = (
        HttpResponsePermanentRedirect
        if redirect.redirect_type == Redirect.RedirectType.PERMANENT
        else None
    )

    if response_class:
        return response_class(redirect.destination_path)

    from django.http import HttpResponseRedirect

    return HttpResponseRedirect(redirect.destination_path)