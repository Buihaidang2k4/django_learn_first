"""Định tuyến các endpoint thuộc app products."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProductListCreateAPIView,
    ProductDetailAPIView,
    ProductBulkAPIView,
    CategoryListCreateAPIView,
    ProductViewSet,
)

router = DefaultRouter()
router.register(r"v2/products", ProductViewSet, basename="product-v2")

urlpatterns = [
    path("products/", ProductListCreateAPIView.as_view(), name="product-list-create"),
    path("products/bulk/", ProductBulkAPIView.as_view(), name="product-bulk"),
    path("products/<int:pk>/", ProductDetailAPIView.as_view(), name="product-detail"),
    path("categories/", CategoryListCreateAPIView.as_view(), name="category-list-create"),
    path("", include(router.urls)),
]
