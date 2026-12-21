"""Phân quyền theo group (nhóm) của Django, không dùng bảng auth_permission."""
from rest_framework import permissions

__all__ = [
    "STAFF",
    "MANAGER",
    "PUBLIC",
    "AUTHENTICATED",
    "GroupAccess",
]

# Tên các group; được tạo sẵn bằng migration accounts/0003.
STAFF = "staff"
MANAGER = "manager"

# Giá trị đặc biệt dùng trong group_access của view.
PUBLIC = None                  # ai cũng gọi được, kể cả chưa đăng nhập
AUTHENTICATED = "authenticated"  # chỉ cần đăng nhập, không cần thuộc group nào


class GroupAccess(permissions.BasePermission):
    """View khai báo group được phép cho từng HTTP method:

        group_access = {
            "GET": PUBLIC,
            "POST": [STAFF, MANAGER],
            "DELETE": [MANAGER],
        }

    Method không có trong dict thì bị từ chối. Superuser luôn được qua.
    """

    def has_permission(self, request, view):
        access_map = getattr(view, "group_access", {})
        method = "GET" if request.method in ("HEAD", "OPTIONS") else request.method
        rule = access_map.get(method, [])

        if rule is PUBLIC:
            return True

        user = request.user
        if not (user and user.is_authenticated):
            return False  # DRF trả 401 vì chưa đăng nhập
        if user.is_superuser or rule == AUTHENTICATED:
            return True

        return user.groups.filter(name__in=rule).exists()  # sai nhóm -> 403
