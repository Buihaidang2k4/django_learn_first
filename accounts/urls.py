"""URL đăng ký và các endpoint JWT của SimpleJWT."""
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from .views import RegisterAPIView,ChangePasswordAPIView

urlpatterns = [
    path("register/", RegisterAPIView.as_view(), name="register"),
    # POST username/password -> access + refresh token.
    path("login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    # POST refresh -> access token mới.
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("change_password/", ChangePasswordAPIView.as_view(), name="change_password"),
]
