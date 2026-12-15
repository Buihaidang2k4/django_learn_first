"""Endpoint đăng ký và đổi mật khẩu; đăng nhập và refresh token do SimpleJWT cung cấp."""
from rest_framework import permissions, status
from rest_framework.views import APIView
from .serializers import RegisterSerializer
from commons.dto.responses import api_response

class RegisterAPIView(APIView):
    # Người chưa đăng nhập phải được phép đăng ký.
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return api_response(
            code=status.HTTP_201_CREATED,
            message="Đăng ký tài khoản thành công.",
            data={
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
        )


class ChangePasswordAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not old_password or not new_password:
            return api_response(
                code=status.HTTP_400_BAD_REQUEST,
                message="Vui lòng nhập đầy đủ mật khẩu cũ và mật khẩu mới.",
                data=None,
            )

        user = request.user
        if not user.check_password(old_password):
            return api_response(
                code=status.HTTP_400_BAD_REQUEST,
                message="Mật khẩu hiện tại không đúng.",
                data=None,
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])

        return api_response(
            code=status.HTTP_200_OK,
            message="Đổi mật khẩu thành công.",
            data=None,
        )