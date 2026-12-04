# Technical Documentation — Private AI Platform (MVP)

> Backend: FastAPI · Xác thực: JWT (access) + refresh token trong PostgreSQL · CSDL: PostgreSQL · Hàng đợi: Celery + Redis · Triển khai: Docker Compose
>
> Phiên bản MVP cho 1 người làm trong 1 tuần. Tài liệu gốc: `technical-documentation.md`; yêu cầu nghiệp vụ tương ứng: `business-documentation-mvp.md`.

---

## 1. System Architecture

### 1.1 Tổng quan

Hệ thống theo kiến trúc **modular monolith** kết hợp **Celery worker**. API FastAPI nhận yêu cầu, tạo bản ghi tác vụ và trả `task_id` ngay; việc nặng (trích văn bản PDF, gọi LLM) chạy ở worker. Redis có hai vai trò: broker cho Celery và danh sách chặn access token. Refresh token nằm trong PostgreSQL.

```mermaid
flowchart LR
    Client[Client / Swagger UI] -->|HTTP| API[FastAPI API]

    API --> DB[(PostgreSQL)]
    API --> Redis[(Redis)]
    API --> Storage[(File Storage)]

    Redis --> Worker[Celery Worker]
    Worker --> DB
    Worker --> Storage
    Worker --> LLM[LLM Service]
```

### 1.2 Thành phần

| Thành phần    | Vai trò                                                                                  |
| ------------- | ---------------------------------------------------------------------------------------- |
| FastAPI API   | REST API, xác thực JWT, kiểm tra quyền sở hữu, nhận upload, tạo tác vụ và đẩy vào Celery |
| Celery worker | Thực thi tác vụ AI bất đồng bộ (tóm tắt, sinh câu hỏi); thử lại khi lỗi                  |
| PostgreSQL    | Dữ liệu quan hệ: người dùng, refresh token, tài liệu, tác vụ, kết quả                    |
| Redis         | Broker cho Celery; khóa `bl:{jti}` chặn access token đã đăng xuất                        |
| File Storage  | Lưu tệp PDF upload trên volume cục bộ                                                    |
| LLM Service   | Mô hình ngôn ngữ gọi qua API ngoài, đặt sau adapter                                      |

### 1.3 Cấu trúc module backend

```
app/
├── main.py
├── core/            # config, security (JWT, hash), dependencies, redis client, logging
├── db/              # session (sync, dùng chung cho API và worker), base, migrations
├── modules/
│   ├── auth/        # router, schemas, service: register, login, refresh, logout
│   ├── documents/   # upload, quản lý tệp PDF
│   └── ai/          # summarize, quiz, tasks (gộp một module)
├── ai/
│   └── llm.py       # adapter LLM, một interface chung
└── workers/
    ├── celery_app.py
    └── tasks.py     # summarize_document, generate_quiz
```

### 1.4 Nguyên tắc thiết kế

- **Adapter cho dịch vụ AI:** đặt sau một interface chung (`app/ai/llm.py`) để đổi nhà cung cấp mà không sửa nghiệp vụ.
- **Bất đồng bộ:** API không chờ AI; client kiểm tra trạng thái qua polling `GET /tasks/{id}`.
- **Cô lập dữ liệu:** mọi truy vấn lọc theo `user_id` ở tầng service.
- **Nguồn sự thật duy nhất cho kết quả:** trạng thái và kết quả tác vụ ghi trong PostgreSQL; Redis chỉ giữ trạng thái nội bộ của Celery.
- **Cấu hình qua biến môi trường** (12-factor).
- **SQLAlchemy sync cho cả API và worker:** endpoint khai báo `def` (FastAPI chạy trong thread pool), một kiểu session duy nhất, không cần `await` cho DB.

### 1.5 Celery worker

| Mục                      | Giá trị                                                                                                                                        |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Broker và result backend | Redis (`redis://redis:6379/0`)                                                                                                                 |
| Task                     | `summarize_document(task_id)`, `generate_quiz(task_id)`                                                                                        |
| Luồng                    | API tạo `ai_tasks` (`pending`), gọi `.delay(task_id)`, trả `202`. Worker đặt `running`, xử lý, ghi `ai_results`, đặt `succeeded` hoặc `failed` |
| Thử lại                  | `autoretry_for` lỗi gọi LLM, `max_retries=3`, backoff tăng dần; lỗi PDF không có văn bản không thử lại                                         |
| Kết nối DB               | Worker dùng cùng cấu hình session sync (`psycopg`) với API; mỗi task mở một session riêng và đóng khi xong                                     |
| Khởi động lại            | Khi worker khởi động, tác vụ `running` quá hạn được đánh dấu `failed`                                                                          |

### 1.6 Triển khai Docker

```mermaid
flowchart TB
    subgraph Docker Compose
        api[api - FastAPI]
        worker[worker - Celery]
        db[(postgres)]
        redis[(redis)]
    end
    api --> db
    api --> redis
    worker --> redis
    worker --> db
```

`docker-compose.yml` rút gọn:

```yaml
services:
  api:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000
    env_file: .env
    ports: ["8000:8000"]
    volumes: [uploads:/data/uploads]
    depends_on: [db, redis]
  worker:
    build: .
    command: celery -A app.workers.celery_app worker --loglevel=info
    env_file: .env
    volumes: [uploads:/data/uploads]
    depends_on: [db, redis]
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes: [pgdata:/var/lib/postgresql/data]
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes: [redisdata:/data]
volumes:
  pgdata:
  redisdata:
  uploads:
```

`api` và `worker` dùng chung volume `uploads` để worker đọc được tệp PDF.

---

## 2. Database Design

### 2.1 ERD

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : has
    USERS ||--o{ DOCUMENTS : owns
    USERS ||--o{ AI_TASKS : creates
    DOCUMENTS ||--o{ AI_TASKS : input_of
    AI_TASKS ||--o| AI_RESULTS : produces

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        string role
        boolean is_active
        timestamptz created_at
    }
    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        uuid family_id
        string token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        uuid replaced_by FK
        timestamptz created_at
    }
    DOCUMENTS {
        uuid id PK
        uuid user_id FK
        string file_name
        string file_type
        string storage_path
        bigint size_bytes
        timestamptz created_at
    }
    AI_TASKS {
        uuid id PK
        uuid user_id FK
        uuid document_id FK
        string task_type
        string status
        jsonb params
        int attempts
        text error_message
        timestamptz created_at
        timestamptz finished_at
    }
    AI_RESULTS {
        uuid id PK
        uuid task_id FK
        text content
        jsonb payload
        timestamptz created_at
    }
```

### 2.2 Giá trị liệt kê

| Trường                | Giá trị                                     |
| --------------------- | ------------------------------------------- |
| `users.role`          | `user` (giữ chỗ cho `admin` ở v2)           |
| `documents.file_type` | `pdf`                                       |
| `ai_tasks.task_type`  | `summarize`, `quiz`                         |
| `ai_tasks.status`     | `pending`, `running`, `succeeded`, `failed` |

### 2.3 Nội dung `ai_results`

| Loại tác vụ | `content`       | `payload`                                                                                                                                |
| ----------- | --------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `summarize` | Văn bản tóm tắt | `{ "pages": 42, "length": "medium", "language": "vi" }`                                                                                  |
| `quiz`      | `null`          | `{ "title": "...", "questions": [ { "question": "...", "options": ["...", "...", "..."], "correct_index": 1, "explanation": "..." } ] }` |

> Cột được đặt tên `payload` thay vì `metadata` vì `metadata` là tên dành riêng trong SQLAlchemy Declarative. Bộ câu hỏi lưu thẳng trong `payload`, không tách bảng riêng ở MVP.

### 2.4 DDL mẫu

```sql
CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(150),
    role          VARCHAR(20)  NOT NULL DEFAULT 'user',
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    family_id   UUID NOT NULL,              -- một phiên đăng nhập = một family
    token_hash  CHAR(64) NOT NULL UNIQUE,   -- SHA-256 dạng hex
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ,                -- NULL = chưa dùng / chưa thu hồi
    replaced_by UUID REFERENCES refresh_tokens(id),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_rt_user   ON refresh_tokens(user_id);
CREATE INDEX idx_rt_family ON refresh_tokens(family_id);

CREATE TABLE documents (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name    VARCHAR(255) NOT NULL,
    file_type    VARCHAR(20)  NOT NULL DEFAULT 'pdf',
    storage_path TEXT         NOT NULL,
    size_bytes   BIGINT       NOT NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_documents_user ON documents(user_id, created_at DESC);

CREATE TABLE ai_tasks (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_id   UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    task_type     VARCHAR(20) NOT NULL,
    status        VARCHAR(20) NOT NULL DEFAULT 'pending',
    params        JSONB,
    attempts      INT NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at   TIMESTAMPTZ
);
CREATE INDEX idx_tasks_user ON ai_tasks(user_id, created_at DESC);

CREATE TABLE ai_results (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id    UUID NOT NULL UNIQUE REFERENCES ai_tasks(id) ON DELETE CASCADE,
    content    TEXT,
    payload    JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

> `gen_random_uuid()` có sẵn trong PostgreSQL 13 trở lên, không cần cài extension. Xóa tài liệu sẽ xóa theo tác vụ và kết quả (`ON DELETE CASCADE`), khớp BR-06; tệp gốc trên đĩa do tầng service xóa.

---

## 3. API Specification

- **Base URL:** `/api/v1`
- **Định dạng:** JSON (trừ upload dùng `multipart/form-data`)
- **Xác thực:** header `Authorization: Bearer <access_token>`
- **Tài liệu tự động:** Swagger UI tại `/docs`, OpenAPI tại `/openapi.json`
- **Tổng cộng:** 12 endpoint

### 3.1 Quy ước phản hồi lỗi

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Email không hợp lệ",
    "details": []
  }
}
```

| HTTP    | Ý nghĩa                                                               |
| ------- | --------------------------------------------------------------------- |
| 400/422 | Dữ liệu không hợp lệ                                                  |
| 401     | Chưa xác thực, token hết hạn, bị thu hồi hoặc bị chặn                 |
| 404     | Không tìm thấy tài nguyên (cũng dùng khi tài nguyên thuộc người khác) |
| 409     | Xung đột (ví dụ email đã tồn tại)                                     |
| 413     | Tệp quá lớn                                                           |

### 3.2 Auth

| Method | Endpoint         | Mô tả                                       | Auth                                            |
| ------ | ---------------- | ------------------------------------------- | ----------------------------------------------- |
| POST   | `/auth/register` | Đăng ký                                     | Không                                           |
| POST   | `/auth/login`    | Đăng nhập, nhận cặp token                   | Không                                           |
| POST   | `/auth/refresh`  | Xoay vòng refresh token, nhận cặp token mới | Refresh token trong body                        |
| POST   | `/auth/logout`   | Thu hồi phiên, chặn access token            | Refresh token trong body; access token tùy chọn |

**POST `/auth/register`**

```json
// Request
{ "email": "an@example.com", "password": "Passw0rd123", "full_name": "Nguyen Van An" }

// Response 201
{ "id": "7b1f...", "email": "an@example.com", "full_name": "Nguyen Van An", "role": "user" }
```

**POST `/auth/login`**

```json
// Request
{ "email": "an@example.com", "password": "Passw0rd123" }

// Response 200
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "kG3x9...",
  "token_type": "bearer",
  "expires_in": 900
}
```

**POST `/auth/refresh`**

```json
// Request
{ "refresh_token": "kG3x9..." }

// Response 200 (refresh token cũ bị thu hồi, trả cặp mới)
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "Pq7m2...",
  "token_type": "bearer",
  "expires_in": 900
}
```

**POST `/auth/logout`**

```json
// Request  (header Authorization: Bearer <access_token> là tùy chọn)
{ "refresh_token": "Pq7m2..." }

// Response 204 (không có nội dung; luôn trả 204 kể cả khi token không tồn tại)
```

### 3.3 Documents

| Method | Endpoint          | Mô tả                                               |
| ------ | ----------------- | --------------------------------------------------- |
| POST   | `/documents`      | Upload PDF (`multipart/form-data`, trường `file`)   |
| GET    | `/documents`      | Danh sách; query `q` (tên tệp), `page`, `page_size` |
| GET    | `/documents/{id}` | Chi tiết                                            |
| DELETE | `/documents/{id}` | Xóa tài liệu, tệp gốc, tác vụ và kết quả liên quan  |

```json
// Response 201 - POST /documents
{
  "id": "c2a9...",
  "file_name": "giao-trinh-ml.pdf",
  "file_type": "pdf",
  "size_bytes": 2480123,
  "created_at": "2026-12-02T09:30:00Z"
}
```

### 3.4 Công cụ AI (tạo tác vụ)

Cả hai endpoint trả `202 Accepted` kèm `task_id`.

| Method | Endpoint        | Mô tả                                   |
| ------ | --------------- | --------------------------------------- |
| POST   | `/ai/summarize` | Tóm tắt tài liệu PDF                    |
| POST   | `/ai/quiz`      | Tạo câu hỏi trắc nghiệm từ tài liệu PDF |

```json
// POST /ai/summarize   (length: short | medium | long)
{ "document_id": "c2a9...", "length": "medium", "language": "vi" }

// POST /ai/quiz        (num_questions: 1-30)
{ "document_id": "c2a9...", "num_questions": 10, "difficulty": "medium" }

// Response 202
{ "task_id": "9f3c...", "status": "pending" }
```

### 3.5 Tasks

| Method | Endpoint      | Mô tả                                                         |
| ------ | ------------- | ------------------------------------------------------------- |
| GET    | `/tasks`      | Danh sách tác vụ của tôi; query `status`, `page`, `page_size` |
| GET    | `/tasks/{id}` | Trạng thái và kết quả                                         |

```json
// Response 200 - GET /tasks/{id}  (tóm tắt, đã xong)
{
  "id": "9f3c...",
  "task_type": "summarize",
  "status": "succeeded",
  "result": {
    "content": "Tài liệu trình bày...",
    "payload": { "pages": 42, "length": "medium", "language": "vi" }
  },
  "created_at": "2026-12-02T09:31:00Z",
  "finished_at": "2026-12-02T09:31:40Z"
}

// Response 200 - GET /tasks/{id}  (trắc nghiệm, đã xong)
{
  "id": "a81d...",
  "task_type": "quiz",
  "status": "succeeded",
  "result": {
    "content": null,
    "payload": {
      "title": "Ôn tập chương 3",
      "questions": [
        {
          "question": "Gradient descent dùng để làm gì?",
          "options": ["Tối ưu hàm mất mát", "Chuẩn hóa dữ liệu", "Chia tập dữ liệu"],
          "correct_index": 0,
          "explanation": "..."
        }
      ]
    }
  }
}

// Response 200 - GET /tasks/{id}  (lỗi)
{
  "id": "b02e...",
  "task_type": "summarize",
  "status": "failed",
  "error_message": "PDF không có văn bản có thể trích xuất"
}
```

---

## 4. Authentication & Authorization Design

### 4.1 Mô hình token

|            | Access token                                    | Refresh token                                                 |
| ---------- | ----------------------------------------------- | ------------------------------------------------------------- |
| Định dạng  | JWT (HS256)                                     | Chuỗi ngẫu nhiên không rõ nghĩa, `secrets.token_urlsafe(48)`  |
| Thời hạn   | 15 phút                                         | 7 ngày                                                        |
| Trạng thái | Stateless; thu hồi sớm qua danh sách chặn Redis | Stateful; lưu **bản băm SHA-256** trong bảng `refresh_tokens` |
| Gửi qua    | Header `Authorization: Bearer`                  | Body của `/auth/refresh` và `/auth/logout`                    |

**Payload access token:**

```json
{
  "sub": "7b1f...",
  "role": "user",
  "type": "access",
  "iat": 1764667800,
  "exp": 1764668700,
  "jti": "a1b2..."
}
```

Refresh token dạng opaque nên không cần ký hay giải mã: thu hồi bằng cách đánh dấu dòng trong DB, và không lộ thông tin nếu bị đọc trộm. Ở MVP refresh token trả trong body (chưa có frontend); khi có frontend nên chuyển sang cookie `HttpOnly`, `Secure`, `SameSite=Strict`.

### 4.2 Nơi lưu trạng thái

| Nơi                         | Dữ liệu                                                         | Vai trò                                 |
| --------------------------- | --------------------------------------------------------------- | --------------------------------------- |
| PostgreSQL `refresh_tokens` | Bản băm refresh token, `family_id`, `revoked_at`, `replaced_by` | Nguồn sự thật cho refresh token         |
| Redis `bl:{access_jti}`     | `1`, TTL bằng thời gian còn lại của access token                | Vô hiệu access token ngay khi đăng xuất |

### 4.3 Các luồng

**Đăng nhập (`/auth/login`)**

1. Tìm user theo email và xác minh mật khẩu (argon2). Sai hoặc `is_active = false` thì trả `401` với một thông báo chung, không lộ email có tồn tại hay không.
2. Tạo `family_id` mới.
3. Sinh access JWT (có `jti` mới) và refresh token ngẫu nhiên; chèn một dòng `refresh_tokens` với `expires_at = now + 7 ngày`.
4. Trả cặp token.

**Làm mới (`/auth/refresh`, xoay vòng)**

Chạy trong một transaction, khóa dòng bằng `SELECT ... FOR UPDATE` để hai request đồng thời không cùng thành công.

| Điều kiện (băm token rồi tra theo `token_hash`)          | Kết quả                                                                                                    |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Không tìm thấy                                           | `401`                                                                                                      |
| `expires_at` đã qua                                      | `401`                                                                                                      |
| `revoked_at` khác NULL (token đã dùng hoặc đã đăng xuất) | **Phát hiện dùng lại**: thu hồi mọi dòng của `family_id`, trả `401`                                        |
| User không còn `is_active`                               | `401`                                                                                                      |
| Hợp lệ                                                   | Đặt `revoked_at = now()` cho dòng cũ, chèn dòng mới cùng `family_id`, ghi `replaced_by`, trả cặp token mới |

**Đăng xuất (`/auth/logout`)**

1. Băm refresh token trong body, tra dòng tương ứng; nếu có thì thu hồi cả `family_id`.
2. Nếu header có access token hợp lệ: ghi `bl:{jti}` vào Redis với TTL = `exp - now`.
3. Luôn trả `204` (idempotent).

**Mỗi request có bảo vệ (`get_current_user`)**

1. Giải mã JWT: kiểm tra chữ ký, `exp`, `type == "access"`.
2. Kiểm tra `bl:{jti}` không tồn tại trong Redis. Nếu Redis không truy cập được thì **fail-open** (bỏ qua kiểm tra, ghi log cảnh báo), vì access token chỉ sống 15 phút.
3. Lấy user từ DB, kiểm tra `is_active`.

### 4.4 Vòng đời refresh token

```mermaid
stateDiagram-v2
    [*] --> Active: đăng nhập hoặc làm mới (chèn dòng mới)
    Active --> Rotated: làm mới thành công (revoked_at và replaced_by được ghi)
    Active --> Revoked: đăng xuất (thu hồi cả family)
    Active --> Expired: quá 7 ngày
    Rotated --> FamilyRevoked: bị dùng lại, thu hồi cả family
    Revoked --> FamilyRevoked: bị dùng lại, thu hồi cả family
    Rotated --> [*]
    Revoked --> [*]
    Expired --> [*]
    FamilyRevoked --> [*]
```

Dòng hết hạn hoặc đã thu hồi cần giữ ít nhất 7 ngày sau `expires_at` để phát hiện dùng lại. MVP chưa có job xóa; v2 dùng Celery beat dọn các dòng cũ. Xóa user thì dòng tự xóa theo (`ON DELETE CASCADE`).

### 4.5 Quy tắc bảo mật

- Access token ký bằng `HS256` với khóa bí mật đủ dài, đặt trong biến môi trường.
- Mật khẩu băm bằng **argon2**; refresh token chỉ lưu bản băm SHA-256.
- Xoay vòng refresh token mỗi lần dùng; dùng lại token cũ thì thu hồi cả phiên.
- Kiểm tra `is_active` ở đăng nhập, làm mới và mỗi request.
- Cấu hình CORS chỉ cho phép domain frontend (khi có).
- Chưa có rate limit và khóa đăng nhập sai (v2; Redis đã sẵn).

### 4.6 Phân quyền

Mô hình **kiểm tra quyền sở hữu (ownership)**: mọi truy vấn dữ liệu đều lọc theo `user_id` của người đang đăng nhập. Tài nguyên của người khác trả `404` để không lộ sự tồn tại. Trường `role` đã có sẵn trong token và bảng `users` để thêm RBAC (admin) ở v2.

| Tài nguyên / Hành động                        | Guest | User |
| --------------------------------------------- | :---: | :--: |
| Đăng ký, đăng nhập, làm mới, đăng xuất        |   ✔   |  ✔   |
| Upload, xem, xóa tài liệu của **chính mình**  |   ✘   |  ✔   |
| Gọi công cụ AI, xem tác vụ của **chính mình** |   ✘   |  ✔   |
| Xem dữ liệu của người khác                    |   ✘   |  ✘   |

### 4.7 Cài đặt tham khảo (FastAPI)

```python
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
REFRESH_TTL = timedelta(days=7)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def unauthorized(msg: str = "Token không hợp lệ") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, msg)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise unauthorized()
    if payload.get("type") != "access":
        raise unauthorized()

    try:
        blocked = redis.exists(f"bl:{payload['jti']}")
    except RedisError:
        logger.warning("Redis không truy cập được, bỏ qua kiểm tra blacklist")
        blocked = 0
    if blocked:
        raise unauthorized()

    user = users_repo.get(db, payload["sub"])
    if not user or not user.is_active:
        raise unauthorized("Tài khoản không khả dụng")
    return user


def refresh(db: Session, raw: str):
    """Xoay vòng refresh token. Trả (access_token, refresh_token mới)."""
    now = datetime.now(timezone.utc)
    with db.begin():
        row = rt_repo.get_for_update(db, hash_token(raw))  # SELECT ... FOR UPDATE
        if row is None or row.expires_at <= now:
            raise unauthorized()
        if row.revoked_at is None:
            user = users_repo.get(db, row.user_id)
            if not user or not user.is_active:
                raise unauthorized()
            new_raw = new_refresh_token()
            new_row = rt_repo.create(
                db,
                user_id=row.user_id,
                family_id=row.family_id,
                token_hash=hash_token(new_raw),
                expires_at=now + REFRESH_TTL,
            )
            row.revoked_at, row.replaced_by = now, new_row.id
            return make_access_token(user), new_raw  # thoát khối with: commit
        # Token đã thu hồi mà bị gửi lại: thu hồi cả phiên rồi commit
        rt_repo.revoke_family(db, row.family_id, now)
    raise unauthorized()  # raise sau khi transaction đã commit để việc thu hồi không bị rollback


# Ownership: luôn lọc theo user_id
# doc = documents_repo.get_by_id_and_user(db, doc_id, user.id)
```

Lưu ý khi dùng session sync: endpoint khai báo `def` (không phải `async def`); `get_db` và `get_redis` là dependency đồng bộ (`with SessionLocal() as db: yield db`, client `redis.Redis`). `with db.begin()` báo lỗi nếu session đã tự mở transaction do query trước đó; endpoint `/auth/refresh` không dùng `get_current_user` nên không gặp, nếu gặp thì bỏ `begin()` và tự `db.commit()` ở cuối từng nhánh.

---

## 5. Technology Stack

| Lớp              | Công nghệ                                                                         | Mục đích                                              |
| ---------------- | --------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Backend API      | Python 3.12, **FastAPI**, Uvicorn                                                 | REST API, OpenAPI tự động                             |
| Validation       | Pydantic v2                                                                       | Schema, kiểm tra dữ liệu, kiểm tra JSON do LLM trả về |
| ORM / Migration  | SQLAlchemy 2.0 (sync, driver `psycopg`), Alembic (hoặc `create_all` cho MVP)      | Truy cập CSDL, quản lý schema                         |
| Cơ sở dữ liệu    | **PostgreSQL 16**                                                                 | Dữ liệu quan hệ, refresh token                        |
| Hàng đợi / Cache | **Celery** + **Redis**                                                            | Tác vụ nền, danh sách chặn access token               |
| Xác thực         | **PyJWT**, `argon2-cffi`                                                          | Access token, băm mật khẩu                            |
| Lưu trữ tệp      | Volume Docker dùng chung giữa `api` và `worker`                                   | Tệp PDF upload                                        |
| Xử lý PDF        | PyMuPDF                                                                           | Trích xuất văn bản                                    |
| LLM              | API LLM qua adapter `app/ai/llm.py`                                               | Tóm tắt, sinh câu hỏi                                 |
| Container        | **Docker**, Docker Compose                                                        | Đóng gói, triển khai                                  |
| Kiểm thử         | pytest, FastAPI `TestClient` (Celery chạy chế độ eager trong test, LLM được mock) | Unit/integration test                                 |
| Chất lượng mã    | ruff (tùy chọn mypy)                                                              | Lint, kiểm tra kiểu                                   |

> Không còn trong MVP: pgvector và embedding, Nginx, MinIO, Whisper/STT, OCR, Prometheus/Grafana/Sentry, GitHub Actions.

---

## 6. Sequence Diagram

### 6.1 Đăng nhập

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant A as FastAPI
    participant D as PostgreSQL

    U->>A: POST /auth/login
    A->>D: Tìm user theo email
    D-->>A: User
    A->>A: Xác minh mật khẩu (argon2)
    alt Sai thông tin hoặc tài khoản không hoạt động
        A-->>U: 401 Unauthorized
    else Đúng
        A->>A: Tạo family_id, access JWT, refresh token ngẫu nhiên
        A->>D: Chèn refresh_tokens (hash, family_id, expires_at)
        A-->>U: 200 access_token và refresh_token
    end
```

### 6.2 Làm mới phiên (xoay vòng)

```mermaid
sequenceDiagram
    actor U as Client
    participant A as FastAPI
    participant D as PostgreSQL

    U->>A: POST /auth/refresh (refresh_token)
    A->>D: BEGIN, SELECT refresh_tokens WHERE token_hash FOR UPDATE
    alt Không có hoặc đã hết hạn
        A-->>U: 401
    else Đã bị thu hồi (dùng lại)
        A->>D: Thu hồi mọi dòng của family_id, COMMIT
        A-->>U: 401
    else Hợp lệ
        A->>D: Thu hồi dòng cũ, chèn dòng mới cùng family_id, COMMIT
        A-->>U: 200 access_token mới và refresh_token mới
    end
```

### 6.3 Đăng xuất

```mermaid
sequenceDiagram
    actor U as Client
    participant A as FastAPI
    participant D as PostgreSQL
    participant R as Redis

    U->>A: POST /auth/logout (refresh_token, access token tùy chọn)
    A->>D: Thu hồi mọi dòng của family_id (nếu tìm thấy)
    opt Có access token hợp lệ
        A->>R: SET bl:{jti} với TTL còn lại
    end
    A-->>U: 204 No Content
```

### 6.4 Upload tài liệu và tóm tắt PDF

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant A as FastAPI
    participant S as File Storage
    participant D as PostgreSQL
    participant Q as Redis (Celery broker)
    participant W as Celery Worker
    participant L as LLM Service

    U->>A: POST /documents (file PDF)
    A->>A: Kiểm tra JWT, loại tệp, dung lượng
    A->>S: Lưu tệp
    A->>D: Tạo bản ghi documents
    A-->>U: 201 document_id

    U->>A: POST /ai/summarize {document_id}
    A->>D: Kiểm tra quyền sở hữu, tạo ai_tasks (pending)
    A->>Q: delay(task_id)
    A-->>U: 202 task_id

    Q->>W: Nhận job
    W->>D: status = running
    W->>S: Đọc PDF
    W->>W: Trích văn bản (PyMuPDF), cắt đoạn nếu quá dài
    W->>L: Yêu cầu tóm tắt
    L-->>W: Bản tóm tắt
    W->>D: Lưu ai_results, status = succeeded

    loop Polling
        U->>A: GET /tasks/{id}
        A->>D: Đọc trạng thái
        A-->>U: status (và result khi xong)
    end
```

### 6.5 Tạo câu hỏi trắc nghiệm

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant A as FastAPI
    participant D as PostgreSQL
    participant W as Celery Worker
    participant L as LLM Service

    U->>A: POST /ai/quiz {document_id, num_questions}
    A->>D: Kiểm tra quyền sở hữu, tạo task (pending)
    A-->>U: 202 task_id
    W->>D: status = running
    W->>L: Prompt sinh câu hỏi (định dạng JSON)
    L-->>W: Danh sách câu hỏi
    W->>W: Kiểm tra bằng Pydantic, mỗi câu đúng một đáp án
    alt JSON sai định dạng
        W->>L: Thử lại (tối đa 3 lần)
    end
    W->>D: Lưu ai_results.payload, status = succeeded
    U->>A: GET /tasks/{id}
    A-->>U: Bộ câu hỏi, đáp án, giải thích
```

---

## Phụ lục: Biến môi trường chính

```env
# App
APP_ENV=development
SECRET_KEY=<chuỗi ngẫu nhiên dài>
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Database
POSTGRES_DB=ai_platform
POSTGRES_USER=ai_user
POSTGRES_PASSWORD=<mật khẩu mạnh>
DATABASE_URL=postgresql+psycopg://ai_user:...@db:5432/ai_platform

# Redis / Celery
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Storage
STORAGE_PATH=/data/uploads
MAX_PDF_MB=20

# AI provider
LLM_PROVIDER=<tên nhà cung cấp>
LLM_API_KEY=...
LLM_MODEL=<tên mô hình>
```
