"""Khai báo URL cấp project và include URL của từng app."""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Tất cả endpoint sản phẩm nằm dưới /api/v1/.
    path("api/v1/", include("products.urls")),
    # Endpoint đăng ký/đăng nhập/refresh token.
    path("api/v1/auth/", include("accounts.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
