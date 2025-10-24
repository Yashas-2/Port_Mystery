from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from scanner import views as scanner_views
from accounts import views as accounts_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", accounts_views.launch_screen_view, name="launch_screen"),
    path("dashboard/", include("scanner.urls")),
    path("accounts/", include("accounts.urls")),
]