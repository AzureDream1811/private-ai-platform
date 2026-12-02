# Technical Documentation — Private AI Platform

> Backend: FastAPI · Xác thực: JWT · CSDL: PostgreSQL · Triển khai: Docker

---

## 1. System Architecture

### 1.1 Tổng quan

Hệ thống theo kiến trúc **modular monolith** kết hợp **worker bất đồng bộ**. API FastAPI nhận yêu cầu và trả `task_id` ngay; các tác vụ AI nặng chạy ở worker riêng. Mỗi công cụ AI là một module độc lập, dùng chung xác thực, lưu trữ và hàng đợi, nên thêm công cụ mới không ảnh hưởng phần còn lại.

```mermaid
flowchart LR
    Client[Web / Mobile Browser] -->|HTTPS| Proxy[Nginx Reverse Proxy]
    Proxy --> API[FastAPI API]

    API --> DB[(PostgreSQL + pgvector)]
    API --> Redis[(Redis)]
    API --> Storage[(File Storage)]

    Redis --> Worker[Worker]
    Worker --> DB
    Worker --> Storage
    Worker --> LLM[LLM Service]
    Worker --> STT[Speech-to-Text]
    Worker --> OCR[OCR / Vision]
    Worker --> EMB[Embedding Model]
```

### 1.2 Thành phần

| Thành phần | Vai trò |
|-----------|---------|
| Nginx | Reverse proxy, TLS, giới hạn kích thước request, phục vụ file tĩnh |
| FastAPI API | REST API, xác thực JWT, kiểm tra quyền, nhận upload, tạo tác vụ |
| Worker | Thực thi tác vụ AI bất đồng bộ (tóm tắt, STT, OCR, sinh câu hỏi, lập chỉ mục) |
| PostgreSQL | Dữ liệu quan hệ; tiện ích `pgvector` lưu embedding cho chat với tài liệu |
| Redis | Hàng đợi tác vụ, cache, bộ đếm rate limit |
| File Storage | Lưu tệp upload (volume cục bộ hoặc S3-compatible như MinIO) |
| Dịch vụ AI | LLM, STT, OCR, Embedding: gọi qua API ngoài hoặc tự triển khai |

### 1.3 Cấu trúc module backend

```
app/
├── main.py
├── core/            # config, security (JWT, hash), dependencies, logging
├── db/              # session, base, migrations (Alembic)
├── modules/
│   ├── auth/        # router, schemas, service
│   ├── users/
│   ├── documents/   # upload, quản lý tệp
│   ├── tasks/       # trạng thái tác vụ AI
│   ├── summarizer/  # tóm tắt PDF
│   ├── transcriber/ # âm thanh → văn bản
│   ├── ocr/         # nhận diện hình ảnh
│   ├── quiz/        # tạo câu hỏi trắc nghiệm
│   ├── chat/        # chat với tài liệu (RAG)
│   ├── notes/
│   └── admin/
├── ai/              # adapter cho LLM, STT, OCR, embedding
└── workers/         # định nghĩa job
```

### 1.4 Nguyên tắc thiết kế

- **Adapter cho dịch vụ AI:** đặt sau một interface chung để đổi nhà cung cấp mà không sửa nghiệp vụ.
- **Bất đồng bộ:** API không chờ AI; client kiểm tra trạng thái qua polling (có thể nâng cấp lên SSE/WebSocket).
- **Cô lập dữ liệu:** mọi truy vấn lọc theo `user_id` ở tầng service.
- **Cấu hình qua biến môi trường** (12-factor).

### 1.5 Triển khai Docker

```mermaid
flowchart TB
    subgraph Docker Compose
        nginx[nginx]
        api[api - FastAPI]
        worker[worker]
        db[(postgres)]
        redis[(redis)]
        minio[(minio - tuỳ chọn)]
    end
    nginx --> api
    api --> db
    api --> redis
    worker --> redis
    worker --> db
    api --> minio
    worker --> minio
```

Ví dụ `docker-compose.yml` rút gọn:

```yaml
services:
  api:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000
    env_file: .env
    depends_on: [db, redis]
  worker:
    build: .
    command: python -m app.workers.run
    env_file: .env
    depends_on: [db, redis]
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes: [pgdata:/var/lib/postgresql/data]
  redis:
    image: redis:7-alpine
  nginx:
    image: nginx:stable-alpine
    ports: ["80:80", "443:443"]
    depends_on: [api]
volumes:
  pgdata:
```

---

## 2. Database Design

### 2.1 ERD

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : has
    USERS ||--o{ DOCUMENTS : owns
    USERS ||--o{ AI_TASKS : creates
    USERS ||--o{ NOTES : writes
    USERS ||--o{ CHAT_SESSIONS : opens
    USERS ||--o{ QUIZZES : owns
    DOCUMENTS ||--o{ AI_TASKS : input_of
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : split_into
    DOCUMENTS ||--o{ NOTES : referenced_by
    DOCUMENTS ||--o{ CHAT_SESSIONS : discussed_in
    AI_TASKS ||--o| AI_RESULTS : produces
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains
    QUIZZES ||--o{ QUIZ_QUESTIONS : contains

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
        string token_hash
        timestamptz expires_at
        timestamptz revoked_at
    }
    DOCUMENTS {
        uuid id PK
        uuid user_id FK
        string file_name
        string file_type
        string storage_path
        bigint size_bytes
        string status
        timestamptz created_at
    }
    DOCUMENT_CHUNKS {
        uuid id PK
        uuid document_id FK
        int chunk_index
        text content
        int page_number
        vector embedding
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
        jsonb metadata
        timestamptz created_at
    }
    QUIZZES {
        uuid id PK
        uuid user_id FK
        uuid task_id FK
        string title
        timestamptz created_at
    }
    QUIZ_QUESTIONS {
        uuid id PK
        uuid quiz_id FK
        text question
        jsonb options
        int correct_index
        text explanation
    }
    CHAT_SESSIONS {
        uuid id PK
        uuid user_id FK
        uuid document_id FK
        string title
        timestamptz created_at
    }
    CHAT_MESSAGES {
        uuid id PK
        uuid session_id FK
        string role
        text content
        jsonb citations
        timestamptz created_at
    }
    NOTES {
        uuid id PK
        uuid user_id FK
        uuid document_id FK
        string title
        text content
        timestamptz created_at
        timestamptz updated_at
    }
```

### 2.2 Giá trị liệt kê

| Trường | Giá trị |
|--------|---------|
| `users.role` | `user`, `admin` |
| `documents.file_type` | `pdf`, `image`, `audio` |
| `documents.status` | `uploaded`, `processing`, `indexed`, `failed` |
| `ai_tasks.task_type` | `summarize`, `transcribe`, `ocr`, `quiz`, `index` |
| `ai_tasks.status` | `pending`, `running`, `succeeded`, `failed` |
| `chat_messages.role` | `user`, `assistant` |

### 2.3 DDL mẫu (các bảng chính)

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(150),
    role          VARCHAR(20)  NOT NULL DEFAULT 'user',
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE documents (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name    VARCHAR(255) NOT NULL,
    file_type    VARCHAR(20)  NOT NULL,
    storage_path TEXT         NOT NULL,
    size_bytes   BIGINT       NOT NULL,
    status       VARCHAR(20)  NOT NULL DEFAULT 'uploaded',
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX idx_documents_user ON documents(user_id, created_at DESC);

CREATE TABLE document_chunks (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INT  NOT NULL,
    content     TEXT NOT NULL,
    page_number INT,
    embedding   VECTOR(1536)
);
CREATE INDEX idx_chunks_embedding
    ON document_chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE ai_tasks (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_id   UUID REFERENCES documents(id) ON DELETE SET NULL,
    task_type     VARCHAR(20) NOT NULL,
    status        VARCHAR(20) NOT NULL DEFAULT 'pending',
    params        JSONB,
    attempts      INT NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at   TIMESTAMPTZ
);
CREATE INDEX idx_tasks_user_status ON ai_tasks(user_id, status);
```

> Số chiều vector (`1536`) phụ thuộc mô hình embedding được chọn; cần đổi cho khớp.

---

## 3. API Specification

- **Base URL:** `/api/v1`
- **Định dạng:** JSON (trừ upload dùng `multipart/form-data`)
- **Xác thực:** header `Authorization: Bearer <access_token>`
- **Tài liệu tự động:** Swagger UI tại `/docs`, OpenAPI tại `/openapi.json`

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

| HTTP | Ý nghĩa |
|------|---------|
| 400/422 | Dữ liệu không hợp lệ |
| 401 | Chưa xác thực hoặc token hết hạn |
| 403 | Không đủ quyền |
| 404 | Không tìm thấy tài nguyên |
| 409 | Xung đột (ví dụ email đã tồn tại) |
| 413 | Tệp quá lớn |
| 429 | Vượt giới hạn tần suất hoặc hạn mức |

### 3.2 Auth

| Method | Endpoint | Mô tả | Auth |
|--------|----------|-------|------|
| POST | `/auth/register` | Đăng ký | Không |
| POST | `/auth/login` | Đăng nhập, nhận token | Không |
| POST | `/auth/refresh` | Làm mới access token | Refresh token |
| POST | `/auth/logout` | Thu hồi refresh token | Có |
| POST | `/auth/forgot-password` | Gửi email đặt lại mật khẩu | Không |
| POST | `/auth/reset-password` | Đặt lại mật khẩu | Token đặt lại |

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
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### 3.3 Users

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/users/me` | Xem hồ sơ |
| PATCH | `/users/me` | Cập nhật hồ sơ |
| POST | `/users/me/change-password` | Đổi mật khẩu |
| DELETE | `/users/me` | Xóa tài khoản và dữ liệu |

### 3.4 Documents

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| POST | `/documents` | Upload tệp (`multipart/form-data`, trường `file`) |
| GET | `/documents` | Danh sách; query `type`, `q`, `page`, `page_size` |
| GET | `/documents/{id}` | Chi tiết |
| GET | `/documents/{id}/download` | Tải tệp gốc |
| DELETE | `/documents/{id}` | Xóa |

```json
// Response 201 - POST /documents
{
  "id": "c2a9...",
  "file_name": "giao-trinh-ml.pdf",
  "file_type": "pdf",
  "size_bytes": 2480123,
  "status": "uploaded",
  "created_at": "2026-12-02T09:30:00Z"
}
```

### 3.5 Công cụ AI (tạo tác vụ)

Tất cả endpoint tạo tác vụ trả `202 Accepted` kèm `task_id`.

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| POST | `/ai/summarize` | Tóm tắt tài liệu PDF |
| POST | `/ai/transcribe` | Chuyển âm thanh thành văn bản |
| POST | `/ai/ocr` | Nhận diện nội dung hình ảnh |
| POST | `/ai/quiz` | Tạo câu hỏi trắc nghiệm |

```json
// POST /ai/summarize
{ "document_id": "c2a9...", "length": "medium", "language": "vi" }

// POST /ai/transcribe
{ "document_id": "d41e...", "language": "vi" }

// POST /ai/ocr
{ "document_id": "e77b..." }

// POST /ai/quiz  (dùng document_id hoặc text)
{ "document_id": "c2a9...", "num_questions": 10, "difficulty": "medium" }
{ "text": "Nội dung bài học...", "num_questions": 5 }

// Response 202
{ "task_id": "9f3c...", "status": "pending" }
```

### 3.6 Tasks

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/tasks` | Danh sách tác vụ của tôi |
| GET | `/tasks/{id}` | Trạng thái và kết quả |
| DELETE | `/tasks/{id}` | Hủy tác vụ đang chờ / xóa lịch sử |

```json
// Response 200 - GET /tasks/{id}
{
  "id": "9f3c...",
  "task_type": "summarize",
  "status": "succeeded",
  "result": { "content": "Tài liệu trình bày...", "metadata": { "pages": 42 } },
  "created_at": "2026-12-02T09:31:00Z",
  "finished_at": "2026-12-02T09:31:40Z"
}
```

### 3.7 Quizzes

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/quizzes` | Danh sách bộ câu hỏi |
| GET | `/quizzes/{id}` | Chi tiết câu hỏi |
| DELETE | `/quizzes/{id}` | Xóa |

### 3.8 Chat với tài liệu

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| POST | `/chat/sessions` | Tạo phiên chat cho một tài liệu |
| GET | `/chat/sessions` | Danh sách phiên |
| GET | `/chat/sessions/{id}/messages` | Lịch sử tin nhắn |
| POST | `/chat/sessions/{id}/messages` | Gửi câu hỏi, nhận câu trả lời |
| DELETE | `/chat/sessions/{id}` | Xóa phiên |

```json
// POST /chat/sessions/{id}/messages
{ "content": "Gradient descent là gì?" }

// Response 200
{
  "id": "m_01",
  "role": "assistant",
  "content": "Gradient descent là thuật toán tối ưu...",
  "citations": [ { "chunk_id": "k_12", "page": 7, "snippet": "..." } ]
}
```

> Nếu tài liệu chưa lập chỉ mục (`status != indexed`), API trả `409` và gợi ý gọi bước lập chỉ mục trước.

### 3.9 Notes

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| POST | `/notes` | Tạo ghi chú (có thể kèm `document_id`, `task_id`) |
| GET | `/notes` | Danh sách; query `q` để tìm kiếm |
| GET | `/notes/{id}` | Chi tiết |
| PATCH | `/notes/{id}` | Sửa |
| DELETE | `/notes/{id}` | Xóa |
| GET | `/notes/{id}/export?format=md` | Xuất `md` hoặc `pdf` |

### 3.10 Admin (yêu cầu role `admin`)

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/admin/users` | Danh sách người dùng |
| PATCH | `/admin/users/{id}` | Khóa/mở khóa, đổi hạn mức |
| GET | `/admin/stats` | Thống kê sử dụng |

---

## 4. Authentication & Authorization Design

### 4.1 Mô hình token

| Token | Thời hạn | Nơi lưu (client) | Ghi chú |
|-------|----------|------------------|---------|
| Access token (JWT) | 15–30 phút | Bộ nhớ ứng dụng | Gửi qua header `Authorization` |
| Refresh token (JWT) | 7 ngày | Cookie `HttpOnly`, `Secure`, `SameSite=Strict` | Lưu **bản băm** trong bảng `refresh_tokens`, xoay vòng mỗi lần dùng |

**Payload access token:**

```json
{
  "sub": "7b1f...",
  "role": "user",
  "type": "access",
  "iat": 1764667800,
  "exp": 1764669600,
  "jti": "a1b2..."
}
```

### 4.2 Quy tắc bảo mật

- Ký bằng `HS256` với khóa bí mật đủ dài (hoặc `RS256` nếu cần tách dịch vụ); khóa đặt trong biến môi trường.
- Mật khẩu băm bằng **argon2** hoặc **bcrypt**.
- **Xoay vòng refresh token:** mỗi lần refresh cấp token mới và thu hồi token cũ; nếu phát hiện token cũ bị dùng lại thì thu hồi toàn bộ phiên của người dùng.
- Khóa tạm 15 phút sau 5 lần đăng nhập sai (đếm trong Redis).
- Rate limit cho `/auth/*` và `/ai/*`.
- Cấu hình CORS chỉ cho phép domain frontend.
- Kiểm tra `is_active` mỗi khi xác thực.

### 4.3 Phân quyền

Mô hình **RBAC** kết hợp **kiểm tra quyền sở hữu (ownership)**.

| Tài nguyên / Hành động | Guest | User | Admin |
|------------------------|:-----:|:----:|:-----:|
| Đăng ký, đăng nhập | ✔ | ✔ | ✔ |
| Quản lý hồ sơ của mình | ✘ | ✔ | ✔ |
| CRUD tài liệu, ghi chú, chat của **chính mình** | ✘ | ✔ | ✔ |
| Gọi công cụ AI | ✘ | ✔ (theo hạn mức) | ✔ |
| Xem dữ liệu của người khác | ✘ | ✘ | ✘ (chỉ số liệu tổng hợp) |
| Quản lý người dùng, hạn mức | ✘ | ✘ | ✔ |

### 4.4 Cài đặt tham khảo (FastAPI)

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme), db=Depends(get_db)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "access":
            raise JWTError()
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token không hợp lệ")
    user = await users_repo.get(db, payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tài khoản không khả dụng")
    return user

def require_role(role: str):
    async def checker(user=Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Không đủ quyền")
        return user
    return checker

# Ownership: luôn lọc theo user_id
# doc = await documents_repo.get_by_id_and_user(db, doc_id, user.id)
```

---

## 5. Technology Stack

| Lớp | Công nghệ | Mục đích |
|-----|-----------|----------|
| Backend API | Python 3.12, **FastAPI**, Uvicorn | REST API, OpenAPI tự động |
| Validation | Pydantic v2 | Schema, kiểm tra dữ liệu |
| ORM / Migration | SQLAlchemy 2.0 (async), Alembic | Truy cập CSDL, quản lý schema |
| Cơ sở dữ liệu | **PostgreSQL 16** + `pgvector` | Dữ liệu quan hệ và tìm kiếm vector |
| Hàng đợi / Cache | Redis + Celery (hoặc ARQ) | Tác vụ nền, rate limit |
| Xác thực | **JWT** (`python-jose` hoặc `PyJWT`), `passlib[argon2]` | Token, băm mật khẩu |
| Lưu trữ tệp | Volume cục bộ hoặc MinIO / S3 | Tệp upload |
| Xử lý PDF | PyMuPDF hoặc pdfplumber | Trích xuất văn bản |
| Speech-to-Text | Whisper (tự triển khai) hoặc API ngoài | Chuyển âm thanh thành văn bản |
| OCR / Vision | Tesseract/PaddleOCR hoặc mô hình vision qua API | Nhận diện hình ảnh |
| LLM | API LLM hoặc mô hình tự chạy | Tóm tắt, tạo câu hỏi, chat |
| Embedding | Mô hình embedding (API hoặc local) | Lập chỉ mục tài liệu |
| Container | **Docker**, Docker Compose | Đóng gói, triển khai |
| Reverse proxy | Nginx | TLS, định tuyến |
| Kiểm thử | pytest, httpx, pytest-asyncio | Unit/integration test |
| Chất lượng mã | ruff, mypy, pre-commit | Lint, kiểm tra kiểu |
| CI/CD | GitHub Actions | Build, test, đẩy image |
| Giám sát | Prometheus + Grafana, Sentry (tuỳ chọn) | Metrics, theo dõi lỗi |

> Các lựa chọn LLM, STT, OCR có thể thay đổi tùy ngân sách và yêu cầu quyền riêng tư; adapter trong `app/ai/` giúp đổi nhà cung cấp dễ dàng.

---

## 6. Sequence Diagram

### 6.1 Đăng nhập

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant C as Client
    participant A as FastAPI
    participant D as PostgreSQL
    participant R as Redis

    U->>C: Nhập email, mật khẩu
    C->>A: POST /auth/login
    A->>R: Kiểm tra số lần đăng nhập sai
    A->>D: Tìm user theo email
    D-->>A: User
    A->>A: Xác minh mật khẩu (argon2)
    alt Sai thông tin
        A->>R: Tăng bộ đếm thất bại
        A-->>C: 401 Unauthorized
    else Đúng
        A->>D: Lưu hash refresh token
        A-->>C: 200 access_token + refresh_token
    end
```

### 6.2 Upload tài liệu và tóm tắt PDF

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant C as Client
    participant A as FastAPI
    participant S as File Storage
    participant D as PostgreSQL
    participant Q as Redis Queue
    participant W as Worker
    participant L as LLM Service

    U->>C: Chọn PDF
    C->>A: POST /documents (file)
    A->>A: Kiểm tra JWT, loại tệp, dung lượng
    A->>S: Lưu tệp
    A->>D: Tạo bản ghi documents
    A-->>C: 201 document_id

    C->>A: POST /ai/summarize {document_id}
    A->>D: Kiểm tra hạn mức, tạo ai_tasks (pending)
    A->>Q: Đưa job vào hàng đợi
    A-->>C: 202 task_id

    Q->>W: Nhận job
    W->>D: status = running
    W->>S: Đọc PDF
    W->>W: Trích xuất văn bản, chia đoạn
    W->>L: Yêu cầu tóm tắt
    L-->>W: Bản tóm tắt
    W->>D: Lưu ai_results, status = succeeded

    loop Polling
        C->>A: GET /tasks/{id}
        A->>D: Đọc trạng thái
        A-->>C: status (+ result khi xong)
    end
```

### 6.3 Chuyển âm thanh thành văn bản

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant C as Client
    participant A as FastAPI
    participant D as PostgreSQL
    participant Q as Queue
    participant W as Worker
    participant T as STT Service

    U->>C: Upload ghi âm bài giảng
    C->>A: POST /documents (audio)
    A-->>C: 201 document_id
    C->>A: POST /ai/transcribe {document_id}
    A->>D: Tạo task (pending)
    A->>Q: Enqueue
    A-->>C: 202 task_id
    Q->>W: Nhận job
    W->>W: Chuẩn hóa âm thanh, chia đoạn
    W->>T: Gửi từng đoạn để nhận dạng
    T-->>W: Văn bản
    W->>D: Lưu bản chép, status = succeeded
    C->>A: GET /tasks/{id}
    A-->>C: Bản chép văn bản
```

### 6.4 Chat với tài liệu (RAG)

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant C as Client
    participant A as FastAPI
    participant D as PostgreSQL + pgvector
    participant E as Embedding Model
    participant L as LLM Service

    Note over C,D: Giai đoạn lập chỉ mục (một lần, do worker thực hiện)
    A->>D: Lưu document_chunks + embedding

    U->>C: Đặt câu hỏi
    C->>A: POST /chat/sessions/{id}/messages
    A->>D: Kiểm tra quyền sở hữu phiên và tài liệu
    A->>E: Tạo embedding cho câu hỏi
    E-->>A: Vector
    A->>D: Tìm top-k đoạn gần nhất (cosine)
    D-->>A: Các đoạn liên quan
    A->>L: Câu hỏi + ngữ cảnh + lịch sử gần nhất
    L-->>A: Câu trả lời
    A->>D: Lưu chat_messages (kèm citations)
    A-->>C: Câu trả lời + trích dẫn
```

### 6.5 Tạo câu hỏi trắc nghiệm

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant C as Client
    participant A as FastAPI
    participant D as PostgreSQL
    participant W as Worker
    participant L as LLM Service

    U->>C: Nhập nội dung bài học, số câu
    C->>A: POST /ai/quiz
    A->>D: Kiểm tra hạn mức, tạo task
    A-->>C: 202 task_id
    W->>L: Prompt sinh câu hỏi (định dạng JSON)
    L-->>W: Danh sách câu hỏi
    W->>W: Kiểm tra định dạng, mỗi câu đúng một đáp án
    W->>D: Lưu quizzes, quiz_questions
    C->>A: GET /tasks/{id}
    A-->>C: Bộ câu hỏi, đáp án, giải thích
```

---

## Phụ lục: Biến môi trường chính

```env
# App
APP_ENV=production
SECRET_KEY=<chuỗi ngẫu nhiên dài>
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
CORS_ORIGINS=https://app.example.com

# Database
POSTGRES_DB=ai_platform
POSTGRES_USER=ai_user
POSTGRES_PASSWORD=<mật khẩu mạnh>
DATABASE_URL=postgresql+asyncpg://ai_user:...@db:5432/ai_platform

# Redis
REDIS_URL=redis://redis:6379/0

# Storage
STORAGE_PATH=/data/uploads
MAX_PDF_MB=50
MAX_IMAGE_MB=10
MAX_AUDIO_MB=200

# AI providers
LLM_API_KEY=...
STT_API_KEY=...
EMBEDDING_MODEL=...
```
