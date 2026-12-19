"""Đọc secret từ HashiCorp Vault (KV v2 và Dynamic Database Secrets)."""
import os
import threading
import time

import hvac
from django.core.exceptions import ImproperlyConfigured

_DB_CREDS_LOCK = threading.Lock()
_DB_CREDS_CACHE: dict[str, object] = {}


def _build_vault_client() -> hvac.Client | None:
    """Tạo và xác thực hvac.Client; trả None nếu chưa cấu hình VAULT_ADDR."""
    addr = os.getenv("VAULT_ADDR")
    if not addr:
        return None

    role_id = os.getenv("VAULT_ROLE_ID")
    secret_id = os.getenv("VAULT_SECRET_ID")
    token = os.getenv("VAULT_TOKEN")
    if not (role_id and secret_id) and not token:
        raise ImproperlyConfigured(
            "Đã đặt VAULT_ADDR nhưng thiếu VAULT_ROLE_ID + VAULT_SECRET_ID (hoặc VAULT_TOKEN)."
        )

    try:
        client = hvac.Client(url=addr, timeout=5)
        if role_id and secret_id:
            # AppRole: đổi role_id + secret_id lấy token ngắn hạn, chỉ có quyền của policy.
            client.auth.approle.login(role_id=role_id, secret_id=secret_id)
        else:
            client.token = token
        if not client.is_authenticated():
            raise ImproperlyConfigured("Vault từ chối đăng nhập (sai hoặc hết hạn).")
        return client
    except ImproperlyConfigured:
        raise
    except Exception as exc:
        raise ImproperlyConfigured(
            f"Không kết nối/xác thực được tới Vault {addr}: {type(exc).__name__}"
        ) from exc


def load_vault_secrets() -> dict:
    """Trả về dict secret lấy từ Vault KV v2; trả {} nếu chưa cấu hình VAULT_ADDR hoặc VAULT_SECRET_PATH."""
    path = os.getenv("VAULT_SECRET_PATH")
    if not path:
        return {}

    client = _build_vault_client()
    if client is None:
        return {}

    addr = os.getenv("VAULT_ADDR")
    mount = os.getenv("VAULT_MOUNT", "secret")

    try:
        response = client.secrets.kv.v2.read_secret_version(
            path=path, mount_point=mount, raise_on_deleted_version=True
        )
    except Exception as exc:  # lỗi mạng, không tìm thấy path, không đủ quyền...
        raise ImproperlyConfigured(
            f"Không đọc được secret '{mount}/{path}' từ Vault {addr}: {type(exc).__name__}"
        ) from exc

    return response["data"]["data"]


def get_dynamic_db_credentials(
    creds_path: str | None = None,
    refresh_buffer_seconds: int = 60,
) -> tuple[str, str] | None:
    """Lấy username/password động từ Vault Database Secrets Engine (có cache theo lease).

    Tự động xin credential mới trước khi lease hết hạn `refresh_buffer_seconds` giây.
    Trả về None nếu chưa cấu hình VAULT_ADDR hoặc VAULT_DB_CREDS_PATH.
    """
    path = creds_path or os.getenv("VAULT_DB_CREDS_PATH")
    if not path or not os.getenv("VAULT_ADDR"):
        return None

    now = time.monotonic()
    with _DB_CREDS_LOCK:
        cached_path = _DB_CREDS_CACHE.get("path")
        expires_at = _DB_CREDS_CACHE.get("expires_at", 0.0)
        if cached_path == path and now < float(expires_at):
            return str(_DB_CREDS_CACHE["username"]), str(_DB_CREDS_CACHE["password"])

        client = _build_vault_client()
        if client is None:
            return None

        addr = os.getenv("VAULT_ADDR")
        try:
            response = client.read(path)
        except Exception as exc:
            raise ImproperlyConfigured(
                f"Không đọc được dynamic DB creds '{path}' từ Vault {addr}: {type(exc).__name__}"
            ) from exc

        if not response or "data" not in response:
            raise ImproperlyConfigured(
                f"Vault không trả về dữ liệu tại '{path}'."
            )

        data = response["data"]
        username = data["username"]
        password = data["password"]
        lease_duration = int(response.get("lease_duration") or 900)
        ttl = max(10, lease_duration - refresh_buffer_seconds)

        _DB_CREDS_CACHE.update(
            {
                "path": path,
                "username": username,
                "password": password,
                "expires_at": now + ttl,
            }
        )
        return username, password
