from django.urls import path

from . import views


app_name = "analytics"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("export/sales.csv", views.sales_csv, name="sales_csv"),
    path("export/refunds.csv", views.refunds_csv, name="refunds_csv"),
]