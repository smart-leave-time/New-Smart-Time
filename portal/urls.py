from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.sign_in, name="sign_in"),
    path("employee/", views.dashboard, {"role": "employee"}, name="employee"),
    path("employee/my-timesheet/", views.my_timesheet, name="my_timesheet"),
    path(
        "employee/my-timesheet/<str:reference>/suggestions/<int:row_id>/",
        views.record_work, name="decision",
    ),
    path(
        "employee/my-timesheet/<str:reference>/manual/",
        views.record_work, name="manual_entry",
    ),
    path("manager/", views.dashboard, {"role": "manager"}, name="manager"),
    path(
        "timesheets/<str:timesheet_id>/",
        views.timesheet_detail,
        name="timesheet_detail",
    ),
    path("sign-out/", views.sign_out, name="sign_out"),
]
