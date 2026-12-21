"""Model tài khoản của project."""
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models

__all__ = [
    "EmailUserManager",
    "User",
]


class EmailUserManager(UserManager):
    def get_by_natural_key(self, email):
        # Django gọi hàm này khi đăng nhập: so email không phân biệt hoa/thường.
        return self.get(email__iexact=email)


class User(AbstractUser):
    """User riêng: giữ toàn bộ field của Django, thêm phone, address; email duy nhất."""

    email = models.EmailField("email", unique=True)
    phone = models.CharField(max_length=20, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")

    # Đăng nhập bằng email thay cho username (áp dụng cho cả API và /admin/).
    USERNAME_FIELD = "email"
    # Field createsuperuser hỏi thêm ngoài email và password.
    REQUIRED_FIELDS = ["username"]

    objects = EmailUserManager()

    def __str__(self):
        return self.username
