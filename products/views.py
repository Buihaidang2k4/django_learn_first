"""API endpoint viết bằng APIView, điều phối HTTP và gọi Service Layer."""
from dataclasses import asdict

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .dto import CreateProductDTO, UpdateProductDTO, _UNSET
from .models import Category, Product
from .pagination import ProductPagination
from .serializers import (
    CategorySerializer,
    ProductCreateSerializer,
    ProductUpdateSerializer,
)
from . import services


def _to_create_product_dto(validated_data: dict) -> CreateProductDTO:
    """Map dữ liệu đã validate từ serializer sang CreateProductDTO."""
    return CreateProductDTO(
        name=validated_data["name"],
        price=validated_data["price"],
        category_id=validated_data.get("category_id"),
        quantity=validated_data.get("quantity", 0),
        is_active=validated_data.get("is_active", True),
        description=validated_data.get("description", ""),
    )


def _to_update_product_dto(validated_data: dict) -> UpdateProductDTO:
    """Map dữ liệu đã validate sang UpdateProductDTO, giữ _UNSET cho field vắng mặt."""
    return UpdateProductDTO(
        name=validated_data.get("name", _UNSET),
        description=validated_data.get("description", _UNSET),
        price=validated_data.get("price", _UNSET),
        quantity=validated_data.get("quantity", _UNSET),
        is_active=validated_data.get("is_active", _UNSET),
        category_id=validated_data.get("category_id", _UNSET),
    )


class ProductListCreateAPIView(APIView):
    """GET /products/ để list (có filter & phân trang); POST /products/ để tạo mới."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        items = services.list_products()

        # Lọc theo tên (không phân biệt hoa/thường).
        name = request.query_params.get("name")
        if name:
            keyword = name.strip().lower()
            items = [item for item in items if keyword in item.name.lower()]

        # Lọc theo khoảng giá.
        min_price = request.query_params.get("min_price")
        if min_price:
            items = [item for item in items if item.price >= type(item.price)(min_price)]

        max_price = request.query_params.get("max_price")
        if max_price:
            items = [item for item in items if item.price <= type(item.price)(max_price)]

        # Lọc theo trạng thái hoạt động.
        is_active = request.query_params.get("is_active")
        if is_active is not None:
            normalized = is_active.lower()
            if normalized not in ("true", "false"):
                return Response(
                    {"detail": "is_active chỉ nhận true hoặc false."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target_active = normalized == "true"
            items = [item for item in items if item.is_active is target_active]

        # Lọc theo category_id.
        category_id = request.query_params.get("category_id")
        if category_id:
            items = [item for item in items if str(item.category_id) == str(category_id)]

        paginator = ProductPagination()
        page = paginator.paginate_queryset(items, request, view=self)
        payload = [asdict(item) for item in page]
        return paginator.get_paginated_response(payload)

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = _to_create_product_dto(serializer.validated_data)
        try:
            created = services.create_product(dto)
        except Category.DoesNotExist as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(asdict(created), status=status.HTTP_201_CREATED)


class ProductDetailAPIView(APIView):
    """GET/PUT/PATCH/DELETE /products/<pk>/."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk: int):
        try:
            product_dto = services.get_product_by_id(pk)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Không tìm thấy sản phẩm."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(asdict(product_dto), status=status.HTTP_200_OK)

    def put(self, request, pk: int):
        # PUT dùng ProductCreateSerializer để yêu cầu đủ field tạo/cập nhật toàn bộ.
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Với PUT, coi mọi field đều được gửi lên (nếu thiếu thì dùng giá trị mặc định của Create DTO).
        create_dto = _to_create_product_dto(serializer.validated_data)
        update_dto = UpdateProductDTO(
            name=create_dto.name,
            description=create_dto.description,
            price=create_dto.price,
            quantity=create_dto.quantity,
            is_active=create_dto.is_active,
            category_id=create_dto.category_id,
        )

        try:
            updated = services.update_product(pk, update_dto)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Không tìm thấy sản phẩm."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Category.DoesNotExist as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(asdict(updated), status=status.HTTP_200_OK)

    def patch(self, request, pk: int):
        serializer = ProductUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        dto = _to_update_product_dto(serializer.validated_data)
        try:
            updated = services.update_product(pk, dto)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Không tìm thấy sản phẩm."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Category.DoesNotExist as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(asdict(updated), status=status.HTTP_200_OK)

    def delete(self, request, pk: int):
        try:
            services.delete_product(pk)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Không tìm thấy sản phẩm."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryListCreateAPIView(APIView):
    """GET/POST /categories/ để quản lý danh mục."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        categories = Category.objects.all()
        return Response(CategorySerializer(categories, many=True).data)

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = serializer.save()
        return Response(
            CategorySerializer(category).data,
            status=status.HTTP_201_CREATED,
        )