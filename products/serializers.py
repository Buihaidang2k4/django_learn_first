"""Serializer kiểm tra và chuẩn hóa dữ liệu đầu vào cho API Product."""
from decimal import Decimal
from rest_framework import serializers
from .models import Category, Product


class CategorySerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=120)
    description = serializers.CharField(allow_blank=True, required=False, default="")
    created_at = serializers.DateTimeField(read_only=True)

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Tên danh mục không được để trống.")

        # Chặn tên trùng để trả 400 thay vì IntegrityError (500).
        if Category.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError("Tên danh mục đã tồn tại.")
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
            raise serializers.ValidationError("Tên sản phẩm không được để trống.")
        return value

    def validate_price(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Price phải lớn hơn 0.")
        return value

    def validate_quantity(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError("Quantity không được âm.")
        return value

    def validate_category_id(self, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise serializers.ValidationError("category_id phải là số nguyên dương.")
        return value
