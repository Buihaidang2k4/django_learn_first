"""Serializer kiểm tra và chuẩn hóa dữ liệu đầu vào cho API Product."""
from decimal import Decimal
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from .models import Category, Product

__all__ = [
    "CategorySerializer",
    "ProductFilterSerializer",
    "ProductSerializer",
    "ProductWriteSerializer",
    "ProductBulkCreateSerializer",
    "ProductBulkUpdateItemSerializer",
    "ProductBulkUpdateSerializer",
    "ProductBulkDeleteSerializer",
]


class CategorySerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=120)
    description = serializers.CharField(allow_blank=True, required=False, default="")
    created_at = serializers.DateTimeField(read_only=True)

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError(_("Category name cannot be blank."))

        # Chặn tên trùng để trả 400 thay vì IntegrityError (500).
        if Category.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError(_("Category name already exists."))
        return value


class ProductFilterSerializer(serializers.Serializer):
    """Kiểm tra query params của GET /products/; sai định dạng sẽ trả 400."""
    name = serializers.CharField(required=False, allow_blank=True)
    min_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    max_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    is_active = serializers.BooleanField(required=False)
    category_id = serializers.IntegerField(required=False, min_value=1)


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["category_id",'code','name','description','price','quantity','is_active','created_at', 'updated_at']
        read_only_fields = ["is_active",'created_at', 'updated_at']

class ProductWriteSerializer(serializers.Serializer):
    """Dùng chung cho POST/PUT (đủ field) và PATCH (partial=True, field nào cũng tùy chọn).

    Khi partial=True, DRF bỏ qua `required` và không áp `default` cho field vắng mặt,
    nên validated_data chỉ chứa các field client thật sự gửi lên.
    """
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(allow_blank=True, required=False, default="")
    price = serializers.DecimalField(max_digits=12, decimal_places=2)
    quantity = serializers.IntegerField(required=False, default=0)
    is_active = serializers.BooleanField(required=False, default=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError(_("Product name cannot be blank."))
        return value

    def validate_price(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError(_("Price must be greater than 0."))
        return value

    def validate_quantity(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError(_("Quantity cannot be negative."))
        return value

    def validate_category_id(self, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise serializers.ValidationError(_("category_id must be a positive integer."))
        return value


class ProductBulkCreateSerializer(serializers.Serializer):
    """Dùng cho POST /products/bulk/: tạo nhiều sản phẩm trong 1 request."""

    items = serializers.ListField(
        child=ProductWriteSerializer(),
        allow_empty=False,
        max_length=500,
    )


class ProductBulkUpdateItemSerializer(ProductWriteSerializer):
    """Một phần tử trong PATCH /products/bulk/: bắt buộc `id`, các field còn lại tùy chọn."""

    id = serializers.IntegerField(min_value=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Bỏ required & default cho các field khác để field không gửi lên
        # sẽ không xuất hiện trong validated_data (service giữ nguyên giá trị cũ).
        for field_name, field in self.fields.items():
            if field_name != "id":
                field.required = False
                field.default = serializers.empty


class ProductBulkUpdateSerializer(serializers.Serializer):
    """Dùng cho PATCH /products/bulk/: sửa nhiều sản phẩm, mỗi dòng có thể khác nhau."""

    items = serializers.ListField(
        child=ProductBulkUpdateItemSerializer(),
        allow_empty=False,
        max_length=500,
    )

    def validate_items(self, value: list[dict]) -> list[dict]:
        seen_ids: set[int] = set()
        duplicate_ids: list[int] = []
        for item in value:
            product_id = item["id"]
            if product_id in seen_ids:
                duplicate_ids.append(product_id)
            seen_ids.add(product_id)

        if duplicate_ids:
            raise serializers.ValidationError(
                _("Duplicate ids in list: %(ids)s.")
                % {"ids": sorted(set(duplicate_ids))}
            )
        return value


class ProductBulkDeleteSerializer(serializers.Serializer):
    """Dùng cho DELETE /products/bulk/: xóa nhiều sản phẩm theo danh sách id."""

    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
        max_length=500,
    )
