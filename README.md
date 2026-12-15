# Django Product Management API

Project học Django REST Framework qua 7 chủ đề: APIView CRUD, validation,
filter, pagination, ForeignKey relationship, Service Layer và JWT.

## 1. Công nghệ

- Python 3.10+
- Django 5.x
- Django REST Framework
- PostgreSQL
- SimpleJWT
- django-filter (đã cài để mở rộng filter)

## 2. Cấu trúc thư mục

```text
django_product_management/
├── config/                 # Settings, root URLs, ASGI/WSGI
├── products/
│   ├── migrations/         # Django schema migrations
│   ├── models.py           # Category và Product
│   ├── serializers.py      # JSON conversion + validation
│   ├── views.py            # APIView endpoints
│   ├── services.py         # Nghiệp vụ và thao tác DB
│   ├── pagination.py       # 10 sản phẩm/trang
│   ├── urls.py             # Product/Category routes
│   ├── admin.py            # Django Admin
│   └── tests.py            # Test API cơ bản
├── accounts/
│   ├── serializers.py      # Register validation + hash password
│   ├── views.py             # Register endpoint
│   └── urls.py              # Register/Login/Refresh
├── .env.example
├── requirements.txt
└── manage.py
```

## 3. Cài đặt và chạy

### Bước 1: Tạo virtual environment

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Bước 2: Cài thư viện

```powershell
pip install -r requirements.txt
```

### Bước 3: Cấu hình môi trường

```powershell
Copy-Item .env.example .env
```

Mở `.env`, điền DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT theo PostgreSQL
trên máy của bạn. Tạo database trước:

```sql
CREATE DATABASE django_product_db;
```

### Bước 4: Tạo bảng và chạy server

```powershell
python manage.py makemigrations products
python manage.py migrate
python manage.py runserver
```

API chạy tại `http://127.0.0.1:8000/`.

### Nếu chưa có PostgreSQL (chỉ để học nhanh)

Trong `config/settings.py`, thay `DATABASES` bằng:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
```

SQLite không cần cài server database. Khi dùng PostgreSQL, khôi phục cấu hình gốc.

## 4. Endpoint

| Method | Endpoint | Auth | Chức năng |
|---|---|---|---|
| POST | `/api/v1/auth/register/` | Không | Đăng ký |
| POST | `/api/v1/auth/login/` | Không | Đăng nhập, nhận JWT |
| POST | `/api/v1/auth/refresh/` | Không | Làm mới access token |
| GET | `/api/v1/products/` | Không | Danh sách + filter + pagination |
| POST | `/api/v1/products/` | Không | Tạo sản phẩm |
| GET | `/api/v1/products/{id}/` | JWT | Chi tiết |
| PUT | `/api/v1/products/{id}/` | JWT | Cập nhật toàn bộ |
| PATCH | `/api/v1/products/{id}/` | JWT | Cập nhật một phần |
| DELETE | `/api/v1/products/{id}/` | JWT | Xóa |
| GET | `/api/v1/categories/` | JWT | Danh sách danh mục |
| POST | `/api/v1/categories/` | JWT | Tạo danh mục |

> Bài tập này để GET/POST product list mở công khai nhằm đơn giản hóa việc học.
> Detail/update/delete và category yêu cầu JWT. Trong hệ thống thực tế, cần quyết định
> quyền theo nghiệp vụ và thường bảo vệ cả thao tác tạo/sửa/xóa.

## 5. Test API theo thứ tự

### 5.1 Đăng ký

`POST http://127.0.0.1:8000/api/v1/auth/register/`

```json
{
  "username": "student01",
  "email": "student01@example.com",
  "password": "StrongPass123!"
}
```

### 5.2 Đăng nhập lấy JWT

`POST http://127.0.0.1:8000/api/v1/auth/login/`

```json
{
  "username": "student01",
  "password": "StrongPass123!"
}
```

Response gồm `refresh` và `access`. Copy access token để gọi API bảo vệ.

Header:

```http
Authorization: Bearer <ACCESS_TOKEN>
```

### 5.3 Tạo Category

`POST http://127.0.0.1:8000/api/v1/categories/`

Header Authorization như trên.

```json
{
  "name": "Electronics",
  "description": "Electronic devices"
}
```

Ghi lại `id` category trả về.

### 5.4 Tạo Product

`POST http://127.0.0.1:8000/api/v1/products/`

```json
{
  "name": "Laptop Dell",
  "description": "Laptop for developer",
  "price": "15000000",
  "quantity": 10,
  "is_active": true,
  "category_id": 1
}
```

Trong ví dụ, `category_id: 1` phải là ID Category tồn tại. Endpoint tạo product hiện mở công khai.

### 5.5 Danh sách, filter và pagination

```http
GET /api/v1/products/
GET /api/v1/products/?name=laptop
GET /api/v1/products/?min_price=1000000&max_price=20000000
GET /api/v1/products/?is_active=true
GET /api/v1/products/?category_id=1
GET /api/v1/products/?name=laptop&is_active=true&page=1
GET /api/v1/products/?page=1&page_size=5
```

Pagination mặc định 10 item/trang; `page_size` cho phép tối đa 100.

Response dạng:

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "name": "Laptop Dell",
      "price": "15000000.00",
      "quantity": 10,
      "category_detail": {
        "id": 1,
        "name": "Electronics",
        "description": "Electronic devices",
        "created_at": "2026-01-01T00:00:00Z"
      }
    }
  ]
}
```

### 5.6 Chi tiết / cập nhật / xóa

```http
GET    /api/v1/products/1/
PUT    /api/v1/products/1/
PATCH  /api/v1/products/1/
DELETE /api/v1/products/1/
```

Các endpoint này yêu cầu header `Authorization: Bearer <ACCESS_TOKEN>`.

PUT gửi đủ các field bắt buộc. PATCH chỉ gửi field cần thay đổi.

### 5.7 Refresh token

`POST /api/v1/auth/refresh/`

```json
{
  "refresh": "<REFRESH_TOKEN>"
}
```

## 6. Luồng xử lý request

```text
HTTP Request
    |
    v
config/urls.py
    |
    v
products/urls.py
    |
    v
APIView (products/views.py)
    |
    +----> ProductSerializer: validate input
    |
    +----> products/services.py: business/data operation
                    |
                    v
              Django ORM
                    |
                    v
                PostgreSQL
    |
    v
ProductSerializer: Python object -> JSON
    |
    v
HTTP Response
```

## 7. Chạy test

```powershell
python manage.py test products
```

## 8. Những điểm cần hiểu

- `APIView.as_view()` biến class-based view thành callable để URL dispatcher gọi.
- `request.data` đọc body JSON đã được DRF parse.
- `serializer.is_valid(raise_exception=True)` chạy validation; lỗi trả HTTP 400.
- `serializer.validated_data` là dữ liệu đã được kiểm tra.
- `Product.objects...` là Django ORM, không phải SQL viết tay.
- `transaction.atomic` đảm bảo transaction commit/rollback theo exception.
- `select_related("category")` dùng SQL JOIN để tránh query riêng cho từng category.
- `permission_classes = [IsAuthenticated]` yêu cầu xác thực JWT hợp lệ.
- `SimpleJWT` cung cấp access/refresh token; đây không phải cơ chế phân quyền theo role.

## 9. Gợi ý nâng cấp sau khi hoàn thành

1. Tách permission cho admin và user.
2. Thêm owner cho Product để user chỉ xem/sửa sản phẩm của mình.
3. Thêm soft delete.
4. Thêm unit test cho validation, filter, pagination và service.
5. Thêm Docker Compose cho Django + PostgreSQL.
6. Dùng environment riêng cho development và production.
