from django.urls import path

from . import passwords, views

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
    path(
        "employee/my-timesheet/<str:reference>/send/",
        views.send_for_review, name="send_week",
    ),
    path(
        "employee/my-timesheet/<str:reference>/manual/<int:entry_id>/",
        views.correct_manual_entry, name="correct_manual",
    ),
    path("employee/leave/", views.request_leave, name="leave"),
    path("employee/leave/send/", views.send_leave, name="leave_send"),
    path("employee/leave/<str:request_id>/", views.leave_saved, name="leave_saved"),
    path("manager/timesheets/<str:reference>/review/", views.review_timesheet, name="review_timesheet"),
    path("manager/", views.dashboard, {"role": "manager"}, name="manager"),
    path(
        "timesheets/<str:timesheet_id>/",
        views.timesheet_detail,
        name="timesheet_detail",
    ),
    path("employee/projects/", views.my_projects, name="my_projects"),
    path("manager/projects/", views.project_list, name="projects"),
    path("manager/projects/new/", views.project_create, name="project_create"),
    path("manager/projects/<str:project_id>/", views.project_detail, name="project_detail"),
    path("manager/projects/<str:project_id>/edit/", views.project_edit, name="project_edit"),
    path(
        "manager/projects/<str:project_id>/environments/",
        views.project_add, {"section": "environment"}, name="project_environment",
    ),
    path(
        "manager/projects/<str:project_id>/team/",
        views.project_add, {"section": "member"}, name="project_member",
    ),
    path(
        "manager/projects/<str:project_id>/tasks/",
        views.project_add, {"section": "task"}, name="project_task",
    ),
    path(
        "manager/projects/<str:project_id>/tasks/load-jira/",
        views.project_load_jira, name="project_load_jira",
    ),
    path("manager/projects/<str:project_id>/progress/", views.project_progress, name="project_progress"),
    path("manager/projects/<str:project_id>/progress/collect/", views.project_collect, name="project_collect"),
    path("sign-out/", views.sign_out, name="sign_out"),
    path("password/change/", passwords.ChangePassword.as_view(), name="password_change"),
    path("password/reset/", passwords.ForgottenPassword.as_view(), name="password_reset"),
    path("password/reset/sent/", passwords.reset_page, {"state": "sent"}, name="password_reset_sent"),
    path("password/reset/done/", passwords.reset_page, {"state": "done"}, name="password_reset_done"),
    path(
        "password/reset/<uidb64>/<token>/",
        passwords.SetForgottenPassword.as_view(), name="password_reset_confirm",
    ),
]
