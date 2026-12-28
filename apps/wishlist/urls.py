from django.urls import path

from . import views

app_name = "wishlist"

urlpatterns = [
    path("", views.my_wishlist, name="my_wishlist"),
    path(
        "toggle/<int:product_id>/",
        views.toggle_wishlist,
        name="toggle",
    ),
    path(
        "remove/<int:product_id>/",
        views.remove_wishlist_item,
        name="remove",
    ),
]