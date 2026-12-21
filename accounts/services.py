"""Service Layer cho tài khoản: mọi thao tác ghi dữ liệu user nằm ở đây."""
from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()

__all__ = [
    "register_user",
    "change_password",
]


@transaction.atomic
def register_user(
    username: str,
    email: str,
    password: str,
    phone: str = "",
    address: str = "",
):
    """Tạo user mới; create_user tự băm password."""
    return User.objects.create_user(
        username=username,
        email=email,
        password=password,
        phone=phone,
        address=address,
    )


def change_password(user, new_password: str) -> None:
    """Băm và lưu mật khẩu mới."""
    user.set_password(new_password)
    user.save(update_fields=["password"])







