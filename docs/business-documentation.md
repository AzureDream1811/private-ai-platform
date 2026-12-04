# Business Documentation — Private AI Platform (MVP)

> Phiên bản MVP cho 1 người làm trong 1 tuần: một tài khoản, đọc hiểu tài liệu PDF bằng AI (tóm tắt và tạo câu hỏi trắc nghiệm).
>
> Mã FR / NFR / BR / UC giữ theo tài liệu gốc (`business-documentation.md`) ở những mục còn dùng để dễ đối chiếu; mục thêm mới được đánh dấu **(mới)**. Các hạng mục đã cắt nằm ở mục 1.4 và là kế hoạch cho v2.

---

## 1. Business Requirements

### 1.1 Bối cảnh và vấn đề

Sinh viên, học sinh, người tự học và người nghiên cứu thường phải dùng nhiều công cụ rời rạc (tóm tắt PDF, tạo đề ôn tập...). Mỗi công cụ cần một tài khoản riêng, dữ liệu bị phân tán và khó tra cứu lại.

Bản MVP giải quyết phần cốt lõi nhất: với một tài liệu PDF, người dùng nhận được bản tóm tắt hoặc bộ câu hỏi trắc nghiệm ôn tập, và các tài liệu cùng kết quả được lưu tập trung dưới một tài khoản.

### 1.2 Mục tiêu kinh doanh

| Mã    | Mục tiêu                                                                                         |
| ----- | ------------------------------------------------------------------------------------------------ |
| BO-01 | Cung cấp một nền tảng duy nhất, một tài khoản truy cập được các công cụ AI phục vụ học tập.      |
| BO-02 | Giảm thời gian đọc và ôn tập tài liệu của người học.                                             |
| BO-03 | Lưu trữ tập trung tài liệu và kết quả AI để tra cứu lại.                                         |
| BO-04 | Dễ mở rộng: thêm công cụ AI mới mà không thay đổi cách người dùng đăng nhập hay quản lý dữ liệu. |
| BO-05 | Bảo vệ dữ liệu cá nhân: mỗi người dùng chỉ truy cập được dữ liệu của mình.                       |

### 1.3 Đối tượng người dùng (Stakeholders)

| Vai trò              | Mô tả                         | Nhu cầu chính trong MVP                            |
| -------------------- | ----------------------------- | -------------------------------------------------- |
| Học sinh / Sinh viên | Người dùng chính              | Tóm tắt giáo trình, tạo câu hỏi ôn tập từ tài liệu |
| Người tự học         | Học ngoài hệ thống trường lớp | Hiểu nhanh tài liệu, tự kiểm tra kiến thức         |
| Người nghiên cứu     | Đọc nhiều tài liệu dài        | Nắm ý chính của tài liệu trước khi đọc kỹ          |

Vai trò quản trị viên (Admin) chưa nằm trong MVP; trường `role` trong dữ liệu được giữ sẵn để mở rộng.

### 1.4 Phạm vi

**Trong phạm vi (In scope):**

- Đăng ký, đăng nhập, làm mới phiên (refresh) và đăng xuất.
- Quản lý tài liệu PDF: upload, xem danh sách, xem chi tiết, xóa.
- Hai công cụ AI: tóm tắt PDF và tạo câu hỏi trắc nghiệm, xử lý bất đồng bộ.
- Theo dõi trạng thái và xem kết quả của tác vụ AI.
  **Ngoài phạm vi (Out of scope) ở MVP, dời sang v2:**

| Hạng mục                                                               | Mã gốc                         |
| ---------------------------------------------------------------------- | ------------------------------ |
| Chuyển âm thanh thành văn bản (speech-to-text)                         | FR-21                          |
| Nhận diện nội dung hình ảnh (OCR)                                      | FR-22                          |
| Chat với tài liệu (RAG, tìm kiếm vector)                               | FR-24                          |
| Ghi chú và nghiên cứu                                                  | FR-30 đến FR-34                |
| Quản trị: quản lý người dùng, hạn mức, thống kê                        | FR-40 đến FR-42                |
| Hồ sơ cá nhân, đổi mật khẩu, quên mật khẩu, xóa tài khoản              | FR-04, FR-05, NFR-15           |
| Tag/thư mục, lịch sử kết quả riêng, tải tệp về                         | FR-13, FR-26, một phần FR-12   |
| Tài liệu dạng ảnh và âm thanh                                          | FR-10 (một phần)               |
| Rate limit, khóa đăng nhập sai, HTTPS/TLS, sao lưu, giám sát           | NFR-05, NFR-07, NFR-10, NFR-11 |
| Giao diện đa ngôn ngữ, tối ưu mobile                                   | NFR-12                         |
| Thanh toán, ứng dụng mobile native, cộng tác, huấn luyện mô hình riêng | (đã ngoài phạm vi từ bản gốc)  |

### 1.5 Tiêu chí thành công

- Người dùng hoàn thành luồng "upload PDF → nhận kết quả AI" trong dưới 3 thao tác chính.
- Cả hai công cụ AI hoạt động ổn định trên cùng một tài khoản.
- Tỷ lệ tác vụ AI thành công ≥ 95% (đã tính lần thử lại).
- Luồng đăng nhập → làm mới phiên → đăng xuất hoạt động đúng: token đã đăng xuất hoặc đã bị thu hồi không dùng lại được.
- Toàn bộ hệ thống chạy được bằng một lệnh `docker compose up`.

### 1.6 Giả định và ràng buộc

- Hệ thống gọi mô hình ngôn ngữ (LLM) qua dịch vụ ngoài thông qua một adapter duy nhất.
- Chỉ xử lý PDF có lớp văn bản; PDF dạng ảnh quét (không trích được văn bản) bị từ chối với thông báo rõ ràng.
- Backend dùng FastAPI; xác thực bằng JWT (access token) và refresh token lưu trong PostgreSQL; Redis làm hàng đợi cho Celery và danh sách chặn access token.
- Tác vụ AI có thể mất thời gian nên xử lý bất đồng bộ bằng Celery worker.
- Triển khai bằng Docker Compose cho môi trường local/demo; chưa có TLS.
- Một người phát triển trong một tuần.

---

## 2. Functional Requirements

### 2.1 Quản lý tài khoản và phiên

| Mã              | Yêu cầu                                                                                                                                    | Ưu tiên |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ------- |
| FR-01           | Người dùng đăng ký tài khoản bằng email và mật khẩu.                                                                                       | Cao     |
| FR-02           | Người dùng đăng nhập và nhận access token và refresh token.                                                                                | Cao     |
| FR-03           | Người dùng đăng xuất: thu hồi phiên (refresh token) và vô hiệu access token hiện tại.                                                      | Cao     |
| FR-06 **(mới)** | Người dùng làm mới phiên bằng refresh token để nhận cặp token mới mà không cần nhập lại mật khẩu; mỗi refresh token chỉ dùng được một lần. | Cao     |

### 2.2 Quản lý tài liệu

| Mã    | Yêu cầu                                                          | Ưu tiên |
| ----- | ---------------------------------------------------------------- | ------- |
| FR-10 | Upload tệp PDF.                                                  | Cao     |
| FR-11 | Xem danh sách tài liệu của mình có phân trang, tìm theo tên tệp. | Cao     |
| FR-12 | Xem chi tiết và xóa tài liệu.                                    | Cao     |

### 2.3 Công cụ AI

| Mã    | Công cụ                 | Mô tả                                                                                                      | Ưu tiên |
| ----- | ----------------------- | ---------------------------------------------------------------------------------------------------------- | ------- |
| FR-20 | Tóm tắt tài liệu        | Chọn tài liệu PDF → AI tạo bản tóm tắt; chọn độ dài (ngắn/vừa/chi tiết) và ngôn ngữ.                       | Cao     |
| FR-23 | Tạo câu hỏi trắc nghiệm | Chọn tài liệu PDF → AI sinh câu hỏi, các lựa chọn, đáp án đúng, giải thích.                                | Cao     |
| FR-25 | Theo dõi tác vụ         | Xem danh sách và trạng thái tác vụ AI (đang chờ, đang xử lý, hoàn thành, lỗi); xem kết quả khi hoàn thành. | Cao     |

---

## 3. Non-functional Requirements

| Mã     | Nhóm             | Yêu cầu                                                                                                            |
| ------ | ---------------- | ------------------------------------------------------------------------------------------------------------------ |
| NFR-01 | Hiệu năng        | API thông thường (không gọi AI) phản hồi trong ≤ 500 ms ở phân vị 95.                                              |
| NFR-02 | Hiệu năng        | Tác vụ AI chạy bất đồng bộ; người dùng nhận `task_id` ngay trong ≤ 2 giây.                                         |
| NFR-03 | Khả năng mở rộng | Thêm công cụ AI mới (module + Celery task) không làm thay đổi cấu trúc xác thực và lưu trữ; có thể tăng số worker. |
| NFR-04 | Bảo mật          | Mật khẩu băm bằng argon2 hoặc bcrypt; refresh token chỉ lưu bản băm; không lưu giá trị gốc.                        |
| NFR-06 | Bảo mật          | Mỗi người dùng chỉ truy cập dữ liệu của mình (kiểm soát quyền ở tầng dịch vụ).                                     |
| NFR-08 | Bảo mật          | Kiểm tra loại tệp (PDF) và kích thước khi upload.                                                                  |
| NFR-09 | Độ tin cậy       | Tác vụ AI lỗi được thử lại tối đa 3 lần; báo lỗi rõ ràng cho người dùng.                                           |
| NFR-13 | Khả năng bảo trì | Mã nguồn có test tự động; log có cấu trúc; API có tài liệu OpenAPI.                                                |
| NFR-14 | Triển khai       | Đóng gói bằng Docker; chạy toàn bộ bằng `docker compose`.                                                          |
| NFR-16 | Giới hạn tệp     | PDF ≤ 20 MB (có thể cấu hình).                                                                                     |

---

## 4. Use Case Diagram

### 4.1 Danh sách Actor

- **Người dùng (User):** sinh viên, học sinh, người tự học, người nghiên cứu.
- **Dịch vụ AI (AI Service):** hệ thống ngoài (LLM) được hệ thống gọi tới.

### 4.2 Sơ đồ

```mermaid
flowchart LR
    User([Người dùng])
    AI([Dịch vụ AI])

    subgraph SYS[Private AI Platform - MVP]
        UC1(Đăng ký / Đăng nhập)
        UC2(Làm mới phiên / Đăng xuất)
        UC3(Upload PDF)
        UC4(Quản lý tài liệu)
        UC5(Tóm tắt PDF)
        UC8(Tạo câu hỏi trắc nghiệm)
        UC10(Xem trạng thái tác vụ)
    end

    User --- UC1
    User --- UC2
    User --- UC3
    User --- UC4
    User --- UC5
    User --- UC8
    User --- UC10

    UC5 --- AI
    UC8 --- AI
```

### 4.3 Mô tả tóm tắt các Use Case chính

| Mã              | Use Case                  | Actor    | Tiền điều kiện                | Kết quả                                   |
| --------------- | ------------------------- | -------- | ----------------------------- | ----------------------------------------- |
| UC-01           | Đăng ký / Đăng nhập       | User     | Chưa/đã có tài khoản          | Nhận access token và refresh token        |
| UC-02 **(mới)** | Làm mới phiên / Đăng xuất | User     | Đang có phiên (refresh token) | Nhận cặp token mới, hoặc phiên bị thu hồi |
| UC-03           | Upload PDF                | User     | Đã đăng nhập                  | Tệp được lưu, có bản ghi tài liệu         |
| UC-04           | Quản lý tài liệu          | User     | Đã đăng nhập                  | Xem danh sách, chi tiết, xóa tài liệu     |
| UC-05           | Tóm tắt PDF               | User, AI | Có tài liệu PDF               | Bản tóm tắt được lưu                      |
| UC-08           | Tạo câu hỏi trắc nghiệm   | User, AI | Có tài liệu PDF               | Bộ câu hỏi, đáp án, giải thích            |
| UC-10           | Xem trạng thái tác vụ     | User     | Đã tạo tác vụ AI              | Trạng thái và kết quả của tác vụ          |

---

## 5. Activity Diagram

### 5.1 Đăng ký và đăng nhập

```mermaid
flowchart TD
    A([Bắt đầu]) --> B{Đã có tài khoản?}
    B -- Chưa --> C[Nhập email và mật khẩu]
    C --> D{Dữ liệu hợp lệ và email chưa tồn tại?}
    D -- Không --> C
    D -- Có --> E[Tạo tài khoản]
    E --> F[Đăng nhập]
    B -- Rồi --> F
    F --> G{Thông tin đúng và tài khoản đang hoạt động?}
    G -- Không --> H[Báo lỗi 401]
    H --> F
    G -- Có --> I[Cấp access token và refresh token]
    I --> J([Vào trang chính])
```

### 5.2 Duy trì phiên bằng refresh token

```mermaid
flowchart TD
    A([Access token hết hạn hoặc bị từ chối]) --> B[Gửi refresh token tới /auth/refresh]
    B --> C{Refresh token tồn tại và chưa hết hạn?}
    C -- Không --> L[Yêu cầu đăng nhập lại]
    C -- Có --> D{Token đã bị thu hồi hoặc đã dùng rồi?}
    D -- Có --> E[Thu hồi toàn bộ phiên] --> L
    D -- Không --> F{Tài khoản còn hoạt động?}
    F -- Không --> L
    F -- Có --> G[Thu hồi token cũ, cấp cặp token mới]
    G --> H([Tiếp tục sử dụng])
    L --> Z([Kết thúc])
```

### 5.3 Đăng xuất

```mermaid
flowchart TD
    A([Người dùng chọn đăng xuất]) --> B[Gửi refresh token tới /auth/logout]
    B --> C[Thu hồi phiên của refresh token]
    C --> D{Có access token hợp lệ?}
    D -- Có --> E[Đưa access token vào danh sách chặn]
    D -- Không --> F
    E --> F[Trả 204]
    F --> G([Kết thúc])
```

### 5.4 Luồng chung của một tác vụ AI

Luồng này dùng cho tóm tắt PDF và tạo câu hỏi trắc nghiệm.

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Chọn tài liệu PDF và công cụ AI]
    B --> C{Tài liệu thuộc người dùng và hợp lệ?}
    C -- Không --> D[Hiển thị lỗi] --> B
    C -- Có --> H[Tạo tác vụ, đưa vào hàng đợi, trả task_id]
    H --> I[Worker trích văn bản từ PDF]
    I --> J{Có văn bản?}
    J -- Không --> L[Đánh dấu failed, báo PDF không có văn bản] --> Z([Kết thúc])
    J -- Có --> K[Gọi LLM]
    K --> M{Thành công?}
    M -- Không --> N{Còn lượt thử lại?}
    N -- Có --> K
    N -- Không --> O[Đánh dấu failed, ghi lỗi] --> Z
    M -- Có --> P[Lưu kết quả, đánh dấu succeeded]
    P --> Q[Người dùng xem kết quả qua trạng thái tác vụ] --> Z
```

---

## 6. Business Rules

| Mã              | Nhóm        | Quy tắc                                                                                                                                                         |
| --------------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| BR-01           | Tài khoản   | Email là duy nhất; mỗi email chỉ có một tài khoản.                                                                                                              |
| BR-02           | Tài khoản   | Mật khẩu tối thiểu 8 ký tự, gồm chữ và số.                                                                                                                      |
| BR-04           | Tài khoản   | Tài khoản không hoạt động (`is_active = false`) không thể đăng nhập, làm mới phiên hoặc gọi API.                                                                |
| BR-05           | Dữ liệu     | Người dùng chỉ xem, xóa tài liệu và xem tác vụ, kết quả của chính mình.                                                                                         |
| BR-06           | Dữ liệu     | Xóa tài liệu sẽ xóa tệp gốc cùng các tác vụ và kết quả AI liên quan.                                                                                            |
| BR-08           | Upload      | Chỉ chấp nhận PDF; vượt giới hạn dung lượng (mặc định 20 MB) thì từ chối.                                                                                       |
| BR-11           | AI          | Mỗi tác vụ AI phải gắn với một người dùng và một tài liệu PDF của chính người đó.                                                                               |
| BR-14           | AI          | Kết quả AI chỉ mang tính hỗ trợ học tập; giao diện hiển thị lưu ý người dùng kiểm tra lại.                                                                      |
| BR-15           | Trắc nghiệm | Mỗi câu hỏi có đúng một đáp án đúng, tối thiểu 3 lựa chọn, kèm giải thích.                                                                                      |
| BR-16           | Trắc nghiệm | Số câu hỏi mỗi lần tạo từ 1 đến 30.                                                                                                                             |
| BR-19           | Bảo mật     | Access token hết hạn sau 15 phút; refresh token hết hạn sau 7 ngày.                                                                                             |
| BR-20 **(mới)** | Bảo mật     | Mỗi refresh token chỉ dùng được một lần: sau khi làm mới, token cũ bị thu hồi. Nếu một token đã thu hồi bị gửi lại, toàn bộ phiên đăng nhập chứa nó bị thu hồi. |
| BR-21 **(mới)** | Bảo mật     | Đăng xuất thu hồi phiên của refresh token gửi lên (các phiên ở thiết bị khác không bị ảnh hưởng) và vô hiệu access token hiện tại cho đến khi nó hết hạn.       |
| BR-22 **(mới)** | AI          | PDF không trích xuất được văn bản (ví dụ bản scan) khiến tác vụ chuyển sang `failed` với thông báo rõ ràng và không thử lại.                                    |
