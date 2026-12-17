"""Đọc secret từ HashiCorp Vault (KV v2) để settings.py dùng thay cho .env."""
import os

import hvac
from django.core.exceptions import ImproperlyConfigured


def load_vault_secrets() -> dict:
    """Trả về dict secret lấy từ Vault; trả {} nếu chưa cấu hình VAULT_ADDR.

    Biến môi trường (đặt trong .env hoặc hệ thống):
      VAULT_ADDR         địa chỉ Vault, ví dụ http://127.0.0.1:8200
      VAULT_ROLE_ID      }  đăng nhập bằng AppRole (nên dùng)
      VAULT_SECRET_ID    }
      VAULT_TOKEN        token trực tiếp (chỉ để thử nhanh)
      VAULT_MOUNT        tên secrets engine, mặc định "secret"
      VAULT_SECRET_PATH  đường dẫn secret trong engine, mặc định "django/local"
    """
    addr = os.getenv("VAULT_ADDR")
    if not addr:
        return {}

    role_id = os.getenv("VAULT_ROLE_ID")
    secret_id = os.getenv("VAULT_SECRET_ID")
    token = os.getenv("VAULT_TOKEN")
    if not (role_id and secret_id) and not token:
        raise ImproperlyConfigured(
            "Đã đặt VAULT_ADDR nhưng thiếu VAULT_ROLE_ID + VAULT_SECRET_ID (hoặc VAULT_TOKEN)."
        )

    mount = os.getenv("VAULT_MOUNT", "secret")
    path = os.getenv("VAULT_SECRET_PATH", "django/local")

    try:
        client = hvac.Client(url=addr, timeout=5)
        if role_id and secret_id:
            # AppRole: đổi role_id + secret_id lấy token ngắn hạn, chỉ có quyền của policy.
            client.auth.approle.login(role_id=role_id, secret_id=secret_id)
        else:
            client.token = token
        if not client.is_authenticated():
            raise ImproperlyConfigured("Vault từ chối đăng nhập (sai hoặc hết hạn).")
        response = client.secrets.kv.v2.read_secret_version(
            path=path, mount_point=mount, raise_on_deleted_version=True
        )
    except ImproperlyConfigured:
        raise
    except Exception as exc:  # lỗi mạng, không tìm thấy path, không đủ quyền...
        raise ImproperlyConfigured(
            f"Không đọc được secret '{mount}/{path}' từ Vault {addr}: {type(exc).__name__}"
        ) from exc

    return response["data"]["data"]
