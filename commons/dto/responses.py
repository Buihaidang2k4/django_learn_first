from datetime import datetime, timezone
from typing import Any
from rest_framework import status
from rest_framework.response import Response

__all__ = ["api_response"]


def api_response(
    code: int = status.HTTP_200_OK,
    message: str = "Thành công.",
    data: Any = None,
    http_status: int | None = None,
) -> Response:
    return Response(
        {
            "code": code,
            "message": message,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        status=http_status if http_status is not None else code,
    )