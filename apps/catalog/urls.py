from django.urls import path

from apps.catalog import views


app_name = "catalog"

urlpatterns = [
    path("", views.category_list, name="category_list"),

    path(
        "products/",
        views.product_list,
        name="product_list",
    ),

    path(
        "products/suggestions/",
        views.product_suggestions,
        name="product_suggestions",
    ),

    path(
        "product/<slug:slug>/",
        views.product_detail,
        name="product_detail",
    ),

    path(
        "<slug:slug>/",
        views.category_detail,
        name="category_detail",
    ),
]