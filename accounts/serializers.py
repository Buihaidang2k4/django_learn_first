"""Serializer chỉ kiểm tra và chuyển đổi dữ liệu; việc lưu do services đảm nhận."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

User = get_user_model()

__all__ = [
    "RegisterSerializer",
    "UserSerializer",
    "ChangePasswordSerializer",
]


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(
        max_length=150,
        validators=[
            User.username_validator,
            UniqueValidator(queryset=User.objects.all(), message="Username đã tồn tại."),
        ],
    )
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    phone = serializers.RegexField(
        r"^\+?\d{8,15}$",
        required=False,
        allow_blank=True,
        default="",
        error_messages={"invalid": "Số điện thoại gồm 8-15 chữ số, có thể bắt đầu bằng +."},
    )
    address = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email đã được sử dụng.")
        return value

    def validate(self, attrs):
        # Truyền user tạm để chặn mật khẩu quá giống username/email.
        candidate = User(username=attrs["username"], email=attrs["email"])
        try:
            validate_password(attrs["password"], candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """Chỉ dùng để trả dữ liệu ra ngoài (không có password)."""

    class Meta:
        model = User
        fields = ["id", "username", "email", "phone", "address"]
        read_only_fields = fields


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Mật khẩu hiện tại không đúng.")
        return value

    def validate_new_password(self, value):
        validate_password(value, self.context["request"].user)
        return value
