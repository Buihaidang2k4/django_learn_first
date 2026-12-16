"""Service Layer: đặt các thao tác nghiệp vụ/truy cập dữ liệu ở đây.

View chỉ điều phối HTTP; service thực hiện hành động với Product.
Với project lớn, đây là nơi phù hợp để thêm transaction, kiểm tra tồn kho,
gọi dịch vụ khác hoặc ghi audit log.
"""
import uuid

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from .dto import (
    CreateProductDTO,
    ProductResponseDTO,
    UpdateProductDTO,
    _UNSET,
)
from .models import Category, Product


def _to_response_dto(product: Product) -> ProductResponseDTO:
    """Chuyển Product model sang DTO phản hồi."""
    return ProductResponseDTO(
        id=product.id,
        code=product.code,
        name=product.name,
        price=product.price,
        quantity=product.quantity,
        is_active=product.is_active,
        category_id=product.category_id,
    )


def _validate_category_exists(category_id: int) -> None:
    """Kiểm tra category_id có tồn tại trong bảng Category."""
    if not Category.objects.filter(pk=category_id).exists():
        raise Category.DoesNotExist(f"Category with id {category_id} does not exist.")


def _generate_product_code(category_id: int | None = None) -> str:
    """Sinh mã sản phẩm duy nhất, không cần client truyền vào."""
    date_part = timezone.now().strftime("%Y%m%d")
    random_part = uuid.uuid4().hex[:6].upper()
    prefix = f"PRD-{category_id}" if category_id is not None else "PRD"
    return f"{prefix}-{date_part}-{random_part}"


def to_response_dto(product: Product) -> ProductResponseDTO:
    """Bản public của _to_response_dto để view map từng trang kết quả."""
    return _to_response_dto(product)


def list_products(
    name: str | None = None,
    min_price=None,
    max_price=None,
    is_active: bool | None = None,
    category_id: int | None = None,
) -> QuerySet[Product]:
    """Trả về QuerySet đã lọc ở tầng database (lazy, chưa chạy query).

    View phân trang QuerySet này (LIMIT/OFFSET) rồi mới map sang DTO,
    nên không bao giờ nạp toàn bộ bảng vào bộ nhớ.
    """
    queryset = Product.objects.all().order_by("-created_at", "-id")

    if name:
        queryset = queryset.filter(name__icontains=name.strip())
    if min_price is not None:
        queryset = queryset.filter(price__gte=min_price)
    if max_price is not None:
        queryset = queryset.filter(price__lte=max_price)
    if is_active is not None:
        queryset = queryset.filter(is_active=is_active)
    if category_id is not None:
        queryset = queryset.filter(category_id=category_id)

    return queryset


def create_category(name: str, description: str = "") -> Category:
    """Tạo danh mục mới và trả về model Category."""
    return Category.objects.create(name=name, description=description)


def get_product_by_id(product_id: int) -> ProductResponseDTO:
    """Lấy một sản phẩm theo id; DoesNotExist sẽ được view xử lý thành HTTP 404."""
    product = Product.objects.get(pk=product_id)
    return _to_response_dto(product)


@transaction.atomic
def create_product(dto: CreateProductDTO) -> ProductResponseDTO:
    """Tạo sản phẩm từ DTO, tự sinh code và trả về Response DTO."""
    if dto.category_id is not None:
        _validate_category_exists(dto.category_id)

    code = _generate_product_code(dto.category_id)

    product = Product.objects.create(
        category_id=dto.category_id,
        code=code,
        name=dto.name,
        description=dto.description,
        price=dto.price,
        quantity=dto.quantity,
        is_active=dto.is_active,
    )
    return _to_response_dto(product)


@transaction.atomic
def update_product(product_id: int, dto: UpdateProductDTO) -> ProductResponseDTO:
    """Cập nhật sản phẩm theo id; hỗ trợ PATCH một phần qua _UNSET."""
    product = Product.objects.get(pk=product_id)

    if dto.category_id is not _UNSET and dto.category_id is not None:
        _validate_category_exists(dto.category_id)

    updates = {
        "name": dto.name,
        "description": dto.description,
        "price": dto.price,
        "quantity": dto.quantity,
        "is_active": dto.is_active,
        "category_id": dto.category_id,
    }

    for field, value in updates.items():
        if value is not _UNSET:
            setattr(product, field, value)

    product.save()
    return _to_response_dto(product)


@transaction.atomic
def delete_product(product_id: int) -> None:
    """Xóa sản phẩm theo id trong transaction."""
    product = Product.objects.get(pk=product_id)
    product.delete()