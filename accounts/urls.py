"""URL đăng ký và các endpoint JWT của SimpleJWT."""
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)
from .views import RegisterAPIView, ChangePasswordAPIView, MeAPIView

urlpatterns = [
    path("register/", RegisterAPIView.as_view(), name="register"),
    # POST username/password -> access + refresh token.
    path("login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    # POST refresh -> access token mới.
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    # POST token -> 200 nếu token còn hợp lệ.
    path("verify/", TokenVerifyView.as_view(), name="token_verify"),
    # POST refresh -> đưa refresh token vào blacklist (đăng xuất).
    path("logout/", TokenBlacklistView.as_view(), name="logout"),
    # GET (kèm Bearer token) -> thông tin user hiện tại.
    path("me/", MeAPIView.as_view(), name="me"),
    path("change_password/", ChangePasswordAPIView.as_view(), name="change_password"),
]
