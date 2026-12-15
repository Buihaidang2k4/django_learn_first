"""Serializer cho đăng ký tài khoản."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    # write_only=True đảm bảo password không bao giờ xuất hiện trong response.
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]
        read_only_fields = ["id"]

    def validate_username(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Username không được để trống.")
        return value

    def create(self, validated_data):
        # create_user tự hash password; tuyệt đối không lưu password dạng plain text.
        return User.objects.create_user(**validated_data)
