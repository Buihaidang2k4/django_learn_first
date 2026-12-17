"""Đăng ký User riêng vào Django Admin."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("id", "username", "email", "phone", "is_staff", "is_active")
    search_fields = ("username", "email", "phone")
    fieldsets = UserAdmin.fieldsets + (("Liên hệ", {"fields": ("phone", "address")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Liên hệ", {"fields": ("email", "phone", "address")}),
    )
