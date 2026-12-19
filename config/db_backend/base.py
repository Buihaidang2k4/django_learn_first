"""Database backend PostgreSQL lấy user/password động từ Vault cho mỗi kết nối mới.

Dùng trong settings.py:  "ENGINE": "config.db_backend"
Django tự import module `config.db_backend.base` và dùng class DatabaseWrapper bên dưới.
Chưa cấu hình Vault (không có VAULT_ADDR hoặc đường dẫn creds) thì giữ nguyên
USER/PASSWORD trong DATABASES, backend hoạt động như PostgreSQL thường.
"""
from django.conf import settings
from django.db.backends.postgresql import base

from config.vault import get_dynamic_db_credentials


class DatabaseWrapper(base.DatabaseWrapper):
    def get_connection_params(self):
        params = super().get_connection_params()
        creds = get_dynamic_db_credentials(getattr(settings, "VAULT_DB_CREDS_PATH", None))
        if creds is not None:
            params["user"], params["password"] = creds
        return params
