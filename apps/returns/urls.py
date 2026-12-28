from django.urls import path

from . import views

app_name = "returns"

urlpatterns = [
    path(
        "orders/<str:order_number>/request/",
        views.return_request_create,
        name="create",
    ),
    path(
        "",
        views.return_request_list,
        name="list",
    ),
    path(
        "<str:request_number>/",
        views.return_request_detail,
        name="detail",
    ),
]