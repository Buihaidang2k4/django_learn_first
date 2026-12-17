"""API endpoint viết bằng APIView, điều phối HTTP và gọi Service Layer."""
from dataclasses import asdict

from rest_framework import permissions, status, mixins, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from commons.permissions import AUTHENTICATED, MANAGER, PUBLIC, STAFF, GroupAccess

from .dto import CreateProductDTO, UpdateProductDTO, _UNSET
from .models import Category, Product
from .pagination import ProductPagination
from .serializers import (
    CategorySerializer,
    ProductWriteSerializer, ProductSerializer,
    ProductFilterSerializer,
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

class ProductViewSet(mixins.CreateModelMixin,mixins.ListModelMixin,viewsets.GenericViewSet):
    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer
    permission_classes = [GroupAccess]
    group_access = {"GET": PUBLIC, "POST": [STAFF, MANAGER]}

class ProductListCreateAPIView(APIView):
    """GET /products/ để list (có filter & phân trang); POST /products/ để tạo mới."""

    permission_classes = [GroupAccess]
    group_access = {"GET": PUBLIC, "POST": [STAFF, MANAGER]}

    def get(self, request):
        # Kiểm tra query params, sai định dạng -> 400.
        filters = ProductFilterSerializer(data=request.query_params.dict())
        filters.is_valid(raise_exception=True)

        # Service trả QuerySet đã lọc trong database (chưa chạy query).
        queryset = services.list_products(**filters.validated_data)

        # Phân trang bằng LIMIT/OFFSET, chỉ nạp đúng một trang rồi mới map sang DTO.
        paginator = ProductPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        payload = [asdict(services.to_response_dto(product)) for product in page]
        return paginator.get_paginated_response(payload)

    def post(self, request):
        serializer = ProductWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dto = _to_create_product_dto(serializer.validated_data)
        try:
            created = services.create_product(dto)
        except Category.DoesNotExist as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(asdict(created), status=status.HTTP_201_CREATED)


class ProductDetailAPIView(APIView):
    """GET/PUT/PATCH/DELETE /products/<pk>/."""

    permission_classes = [GroupAccess]
    group_access = {
        "GET": AUTHENTICATED,
        "PUT": [STAFF, MANAGER],
        "PATCH": [STAFF, MANAGER],
        "DELETE": [MANAGER],
    }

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
        # PUT dùng ProductWriteSerializer để yêu cầu đủ field tạo/cập nhật toàn bộ.
        serializer = ProductWriteSerializer(data=request.data)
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
        serializer = ProductWriteSerializer(data=request.data, partial=True)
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

    permission_classes = [GroupAccess]
    group_access = {"GET": AUTHENTICATED, "POST": [STAFF, MANAGER]}

    def get(self, request):
        categories = Category.objects.all()
        return Response(CategorySerializer(categories, many=True).data)

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = services.create_category(**serializer.validated_data)
        return Response(
            CategorySerializer(category).data,
            status=status.HTTP_201_CREATED,
        )