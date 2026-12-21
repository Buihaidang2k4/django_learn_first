"""Cấu hình phân trang chung cho API danh sách sản phẩm."""
from rest_framework.pagination import PageNumberPagination

__all__ = ["ProductPagination"]


class ProductPagination(PageNumberPagination):
    # Mỗi trang mặc định có 10 sản phẩm.
    page_size = 10
    page_size_query_param = "page_size"
    # Client có thể yêu cầu tối đa 100 bản ghi/trang.
    max_page_size = 100
