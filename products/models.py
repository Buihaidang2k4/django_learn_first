"""Định nghĩa các bảng Category và Product bằng Django ORM."""
from django.db import models

__all__ = [
    "Category",
    "Product",
]


class Category(models.Model):
    # Tên danh mục không được trùng nhau.
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=100,unique=True,null=True,blank=True)
    is_active = models.IntegerField(default=1)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        db_table = "categories"
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    # CASCADE: xóa Category thì các Product thuộc Category cũng bị xóa.
    # Nếu muốn giữ Product khi xóa Category, cân nhắc PROTECT hoặc SET_NULL.
    category_id = models.PositiveBigIntegerField(db_index=True,null=True,blank=True)
    code = models.CharField(max_length=100,unique=True,null=True,blank=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
