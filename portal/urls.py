from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.sign_in, name="sign_in"),
    path("employee/", views.dashboard, {"role": "employee"}, name="employee"),
    path("manager/", views.dashboard, {"role": "manager"}, name="manager"),
    path(
        "timesheets/<str:timesheet_id>/",
        views.timesheet_detail,
        name="timesheet_detail",
    ),
    path("sign-out/", views.sign_out, name="sign_out"),
]
