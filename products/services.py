"""Service Layer: đặt các thao tác nghiệp vụ/truy cập dữ liệu ở đây.

View chỉ điều phối HTTP; service thực hiện hành động với Product.
Với project lớn, đây là nơi phù hợp để thêm transaction, kiểm tra tồn kho,
gọi dịch vụ khác hoặc ghi audit log.
"""
import uuid

from django.core.cache import cache
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from django.utils.translation import gettext as _

from .dto import (
    BulkUpdateProductItemDTO,
    CreateProductDTO,
    ProductResponseDTO,
    UpdateProductDTO,
    _UNSET,
)
from .models import Category, Product

__all__ = [
    "BULK_BATCH_SIZE",
    "PRODUCT_CACHE_TTL",
    "to_response_dto",
    "list_products",
    "create_category",
    "get_product_by_id",
    "create_product",
    "update_product",
    "delete_product",
    "bulk_create_products",
    "bulk_update_products",
    "bulk_delete_products",
]

BULK_BATCH_SIZE = 500
PRODUCT_CACHE_TTL = 300


def _product_cache_key(product_id: int) -> str:
    return f"products:detail:{product_id}"


def _invalidate_product_caches(product_ids: list[int]) -> None:
    if product_ids:
        cache.delete_many([_product_cache_key(pid) for pid in product_ids])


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
        raise Category.DoesNotExist(
            _("Category with id %(id)s does not exist.") % {"id": category_id}
        )


def _validate_categories_exist(category_ids: set[int]) -> None:
    """Kiểm tra nhiều category_id trong 1 câu query thay vì query lặp từng dòng."""
    if not category_ids:
        return
    existing_ids = set(
        Category.objects.filter(pk__in=category_ids).values_list("pk", flat=True)
    )
    missing_ids = sorted(category_ids - existing_ids)
    if missing_ids:
        raise Category.DoesNotExist(
            _("Categories with ids %(ids)s do not exist.") % {"ids": missing_ids}
        )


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
    """Lấy một sản phẩm theo id; ưu tiên đọc từ Redis cache trước khi query DB."""
    cache_key = _product_cache_key(product_id)
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    product = Product.objects.get(pk=product_id)
    dto = _to_response_dto(product)
    cache.set(cache_key, dto, timeout=PRODUCT_CACHE_TTL)
    return dto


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
    transaction.on_commit(lambda: _invalidate_product_caches([product_id]))
    return _to_response_dto(product)


@transaction.atomic
def delete_product(product_id: int) -> None:
    """Xóa sản phẩm theo id trong transaction."""
    product = Product.objects.get(pk=product_id)
    product.delete()
    transaction.on_commit(lambda: _invalidate_product_caches([product_id]))


@transaction.atomic
def bulk_create_products(dtos: list[CreateProductDTO]) -> list[ProductResponseDTO]:
    """Tạo hàng loạt sản phẩm bằng QuerySet.bulk_create().

    Chỉ tốn 1 query kiểm tra category + (N / batch_size) query INSERT thay vì N query lẻ.
    Lưu ý: bulk_create bỏ qua save() và Django signals.
    """
    category_ids = {dto.category_id for dto in dtos if dto.category_id is not None}
    _validate_categories_exist(category_ids)

    products = [
        Product(
            category_id=dto.category_id,
            code=_generate_product_code(dto.category_id),
            name=dto.name,
            description=dto.description,
            price=dto.price,
            quantity=dto.quantity,
            is_active=dto.is_active,
        )
        for dto in dtos
    ]

    # PostgreSQL tự gán lại id cho từng object trong danh sách trả về.
    created = Product.objects.bulk_create(products, batch_size=BULK_BATCH_SIZE)
    return [_to_response_dto(product) for product in created]


@transaction.atomic
def bulk_update_products(
    dtos: list[BulkUpdateProductItemDTO],
) -> list[ProductResponseDTO]:
    """Cập nhật hàng loạt sản phẩm (mỗi dòng có thể khác giá trị) bằng bulk_update().

    Dùng 1 query in_bulk() để nạp dữ liệu hiện tại, sau đó 1 query UPDATE cho mỗi batch.
    Lưu ý: bulk_update không tự cập nhật auto_now nên phải gán tay updated_at.
    """
    product_ids = [dto.id for dto in dtos]
    category_ids = {
        dto.category_id
        for dto in dtos
        if dto.category_id is not _UNSET and dto.category_id is not None
    }
    _validate_categories_exist(category_ids)

    existing_map = Product.objects.in_bulk(product_ids)
    missing_ids = [pid for pid in product_ids if pid not in existing_map]
    if missing_ids:
        raise Product.DoesNotExist(
            _("Products not found for ids: %(ids)s.") % {"ids": missing_ids}
        )

    now = timezone.now()
    to_update: list[Product] = []
    fields_to_update: set[str] = set()

    for dto in dtos:
        product = existing_map.get(dto.id)
        updates = {
            "name": dto.name,
            "description": dto.description,
            "price": dto.price,
            "quantity": dto.quantity,
            "is_active": dto.is_active,
            "category_id": dto.category_id,
        }

        changed = False
        for field, value in updates.items():
            if value is not _UNSET:
                setattr(product, field, value)
                fields_to_update.add(field)
                changed = True

        if changed:
            product.updated_at = now
            to_update.append(product)

    if to_update and fields_to_update:
        fields_to_update.add("updated_at")
        Product.objects.bulk_update(
            to_update,
            fields=sorted(fields_to_update),
            batch_size=BULK_BATCH_SIZE,
        )
        updated_ids = [p.id for p in to_update]
        transaction.on_commit(lambda: _invalidate_product_caches(updated_ids))

    return [_to_response_dto(existing_map[dto.id]) for dto in dtos]


@transaction.atomic
def bulk_delete_products(product_ids: list[int]) -> int:
    """Xóa hàng loạt sản phẩm bằng QuerySet.delete(), trả về số bản ghi đã xóa."""
    unique_ids = list(dict.fromkeys(product_ids))
    deleted_count, _ = Product.objects.filter(pk__in=unique_ids).delete()
    transaction.on_commit(lambda: _invalidate_product_caches(unique_ids))
    return deleted_count