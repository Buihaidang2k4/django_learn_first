"""Đăng ký model để quản trị dữ liệu bằng Django Admin."""
from django.contrib import admin
from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at")
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name", "price", "quantity", "is_active", "category_id")
    list_filter = ("is_active", "category_id")
    search_fields = ("code", "name", "description")