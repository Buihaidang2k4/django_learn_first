from dataclasses import dataclass
from decimal import Decimal

__all__ = [
    "CreateProductDTO",
    "UpdateProductDTO",
    "BulkUpdateProductItemDTO",
    "ProductResponseDTO",
]

_UNSET = object()

@dataclass(frozen=True)
class CreateProductDTO:
    name: str
    price: Decimal
    category_id: int | None = None
    quantity: int = 0
    is_active: bool = True
    description: str = ""


@dataclass(frozen=True)
class UpdateProductDTO:
    name: str | object = _UNSET
    description: str | object = _UNSET
    price: Decimal | object = _UNSET
    quantity: int | object = _UNSET
    is_active: bool | object = _UNSET
    category_id: int | None | object = _UNSET


@dataclass(frozen=True)
class BulkUpdateProductItemDTO:
    id: int
    name: str | object = _UNSET
    description: str | object = _UNSET
    price: Decimal | object = _UNSET
    quantity: int | object = _UNSET
    is_active: bool | object = _UNSET
    category_id: int | None | object = _UNSET


@dataclass(frozen=True)
class ProductResponseDTO:
    id: int
    code: str
    name: str
    price: Decimal
    quantity: int
    is_active: bool
    category_id: int | None