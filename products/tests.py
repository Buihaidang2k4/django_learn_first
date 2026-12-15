"""Một số test API cơ bản; chạy bằng python manage.py test."""
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from .models import Category, Product
from django.contrib.auth import get_user_model


class ProductApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="tester", password="StrongPass123!"
        )
        self.category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            name="Laptop", price="1000.00", quantity=3,
            category=self.category,
        )

    def test_list_products_returns_paginated_data(self):
        response = self.client.get("/api/v1/products/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("results", response.data)

    def test_create_product_rejects_negative_price(self):
        response = self.client.post("/api/v1/products/", {
            "name": "Invalid", "price": "-10", "quantity": 1,
            "category_id": self.category.id,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_detail_requires_authentication(self):
        response = self.client.get(f"/api/v1/products/{self.product.id}/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_can_get_detail(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(f"/api/v1/products/{self.product.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
