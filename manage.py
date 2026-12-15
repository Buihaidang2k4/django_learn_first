#!/usr/bin/env python
"""Điểm khởi chạy các lệnh quản trị Django: runserver, migrate, createsuperuser..."""
import os
import sys

if __name__ == "__main__":
    # Chỉ định module settings mặc định của project.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
