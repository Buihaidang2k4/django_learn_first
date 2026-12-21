"""Endpoint đăng ký và đổi mật khẩu; đăng nhập và refresh token do SimpleJWT cung cấp."""
from rest_framework import permissions, status
from rest_framework.views import APIView

from commons.dto.responses import api_response

from . import services
from .serializers import ChangePasswordSerializer, RegisterSerializer, UserSerializer

__all__ = [
    "RegisterAPIView",
    "MeAPIView",
    "ChangePasswordAPIView",
]


class RegisterAPIView(APIView):
    # Người chưa đăng nhập phải được phép đăng ký.
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.register_user(**serializer.validated_data)

        return api_response(
            code=status.HTTP_201_CREATED,
            message="Đăng ký tài khoản thành công.",
            data=UserSerializer(user).data,
        )


class MeAPIView(APIView):
    """GET /auth/me/: thông tin của user đang đăng nhập."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # request.user do JWTAuthentication gán từ access token.
        return api_response(data=UserSerializer(request.user).data)


class ChangePasswordAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        services.change_password(request.user, serializer.validated_data["new_password"])

        return api_response(message="Đổi mật khẩu thành công.")
