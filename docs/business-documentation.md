# Business Documentation — Private AI Platform

> Nền tảng AI cá nhân hỗ trợ học tập: một tài khoản, nhiều công cụ AI cho đọc tài liệu, xử lý hình ảnh, âm thanh, ghi chú và nghiên cứu.

---

## 1. Business Requirements

### 1.1 Bối cảnh và vấn đề

Sinh viên, học sinh, người tự học và người nghiên cứu thường phải dùng nhiều công cụ rời rạc (tóm tắt PDF, chuyển giọng nói thành văn bản, OCR, tạo đề ôn tập...). Mỗi công cụ cần một tài khoản riêng, dữ liệu bị phân tán và khó tra cứu lại.

### 1.2 Mục tiêu kinh doanh

| Mã | Mục tiêu |
|----|----------|
| BO-01 | Cung cấp một nền tảng duy nhất, một tài khoản truy cập được nhiều công cụ AI phục vụ học tập. |
| BO-02 | Giảm thời gian đọc, ghi chép và ôn tập của người học. |
| BO-03 | Lưu trữ tập trung tài liệu, kết quả AI và ghi chú để tra cứu lại. |
| BO-04 | Dễ mở rộng: thêm công cụ AI mới mà không thay đổi cách người dùng đăng nhập hay quản lý dữ liệu. |
| BO-05 | Bảo vệ dữ liệu cá nhân: mỗi người dùng chỉ truy cập được dữ liệu của mình. |

### 1.3 Đối tượng người dùng (Stakeholders)

| Vai trò | Mô tả | Nhu cầu chính |
|---------|-------|---------------|
| Học sinh / Sinh viên | Người dùng chính | Tóm tắt bài, chép bài giảng, giải đáp từ tài liệu, ôn tập |
| Người tự học | Học ngoài hệ thống trường lớp | Hiểu nhanh tài liệu, tự kiểm tra kiến thức |
| Người nghiên cứu | Đọc nhiều bài báo, tài liệu dài | Tóm tắt, hỏi đáp theo tài liệu, quản lý ghi chú |
| Quản trị viên (Admin) | Vận hành hệ thống | Quản lý người dùng, giám sát tác vụ AI, cấu hình hạn mức |

### 1.4 Phạm vi

**Trong phạm vi (In scope):**
- Quản lý tài khoản và xác thực.
- Quản lý tài liệu (PDF, ảnh, âm thanh).
- Các công cụ AI: tóm tắt PDF, chuyển giọng nói thành văn bản, nhận diện nội dung hình ảnh (OCR), tạo câu hỏi trắc nghiệm, chat với tài liệu.
- Ghi chú và lưu lịch sử kết quả.
- Quản trị cơ bản (người dùng, hạn mức).

**Ngoài phạm vi (Out of scope) ở phiên bản đầu:**
- Thanh toán, gói đăng ký trả phí.
- Ứng dụng mobile native.
- Cộng tác nhiều người trên cùng một tài liệu.
- Huấn luyện mô hình AI riêng.

### 1.5 Tiêu chí thành công

- Người dùng hoàn thành luồng "upload → nhận kết quả AI" trong dưới 3 thao tác chính.
- Ít nhất 5 công cụ AI hoạt động ổn định trên cùng một tài khoản.
- Tỷ lệ tác vụ AI thành công ≥ 95%.

### 1.6 Giả định và ràng buộc

- Hệ thống dùng mô hình AI (LLM, speech-to-text, OCR) qua dịch vụ ngoài hoặc mô hình tự triển khai.
- Hệ thống triển khai bằng Docker.
- Backend dùng FastAPI, xác thực bằng JWT, cơ sở dữ liệu PostgreSQL.
- Tác vụ AI có thể mất thời gian nên cần xử lý bất đồng bộ.

---

## 2. Functional Requirements

### 2.1 Quản lý tài khoản

| Mã | Yêu cầu | Ưu tiên |
|----|---------|---------|
| FR-01 | Người dùng đăng ký tài khoản bằng email và mật khẩu. | Cao |
| FR-02 | Người dùng đăng nhập và nhận access token, refresh token. | Cao |
| FR-03 | Người dùng đăng xuất (vô hiệu hóa refresh token). | Cao |
| FR-04 | Người dùng xem và cập nhật hồ sơ cá nhân. | Trung bình |
| FR-05 | Người dùng đổi mật khẩu; hỗ trợ quên mật khẩu qua email. | Trung bình |

### 2.2 Quản lý tài liệu

| Mã | Yêu cầu | Ưu tiên |
|----|---------|---------|
| FR-10 | Upload tệp PDF, ảnh (JPG, PNG), âm thanh (MP3, WAV, M4A). | Cao |
| FR-11 | Xem danh sách, tìm kiếm, lọc tài liệu theo loại và ngày. | Cao |
| FR-12 | Xem chi tiết, tải về và xóa tài liệu. | Cao |
| FR-13 | Gắn thẻ (tag) hoặc đưa tài liệu vào thư mục/bộ sưu tập. | Thấp |

### 2.3 Công cụ AI

| Mã | Công cụ | Mô tả | Ưu tiên |
|----|---------|-------|---------|
| FR-20 | Tóm tắt tài liệu | Upload PDF → AI tạo bản tóm tắt; chọn độ dài (ngắn/vừa/chi tiết). | Cao |
| FR-21 | Chuyển âm thanh thành văn bản | Upload ghi âm bài giảng → văn bản có thể chỉnh sửa, xuất ra file. | Cao |
| FR-22 | Nhận diện nội dung hình ảnh | Upload ảnh bài tập → AI trích xuất văn bản/nội dung. | Cao |
| FR-23 | Tạo câu hỏi trắc nghiệm | Nhập nội dung hoặc chọn tài liệu → AI sinh câu hỏi, đáp án, giải thích. | Cao |
| FR-24 | Chat với tài liệu | Đưa tài liệu vào → hỏi đáp bằng ngôn ngữ tự nhiên, câu trả lời kèm trích dẫn nguồn. | Cao |
| FR-25 | Theo dõi tác vụ | Xem trạng thái tác vụ AI (đang chờ, đang xử lý, hoàn thành, lỗi). | Cao |
| FR-26 | Lưu và xem lại lịch sử kết quả AI. | Trung bình |

### 2.4 Ghi chú và nghiên cứu

| Mã | Yêu cầu | Ưu tiên |
|----|---------|---------|
| FR-30 | Tạo, sửa, xóa ghi chú. | Cao |
| FR-31 | Lưu kết quả AI (tóm tắt, bản chép, câu hỏi) thành ghi chú. | Trung bình |
| FR-32 | Liên kết ghi chú với tài liệu nguồn. | Trung bình |
| FR-33 | Tìm kiếm toàn văn trong ghi chú. | Trung bình |
| FR-34 | Xuất ghi chú/kết quả ra Markdown hoặc PDF. | Thấp |

### 2.5 Quản trị

| Mã | Yêu cầu | Ưu tiên |
|----|---------|---------|
| FR-40 | Admin xem, khóa/mở khóa tài khoản người dùng. | Trung bình |
| FR-41 | Admin cấu hình hạn mức sử dụng (số tác vụ/ngày, dung lượng lưu trữ). | Trung bình |
| FR-42 | Admin xem thống kê sử dụng và nhật ký lỗi. | Thấp |

---

## 3. Non-functional Requirements

| Mã | Nhóm | Yêu cầu |
|----|------|---------|
| NFR-01 | Hiệu năng | API thông thường (không gọi AI) phản hồi trong ≤ 500 ms ở phân vị 95. |
| NFR-02 | Hiệu năng | Tác vụ AI chạy bất đồng bộ; người dùng nhận `task_id` ngay trong ≤ 2 giây. |
| NFR-03 | Khả năng mở rộng | Thêm công cụ AI mới không làm thay đổi cấu trúc xác thực và lưu trữ; worker xử lý mở rộng theo chiều ngang. |
| NFR-04 | Bảo mật | Mật khẩu băm bằng bcrypt hoặc argon2; không lưu mật khẩu dạng rõ. |
| NFR-05 | Bảo mật | Toàn bộ truyền tải qua HTTPS (TLS 1.2 trở lên). |
| NFR-06 | Bảo mật | Mỗi người dùng chỉ truy cập dữ liệu của mình (kiểm soát quyền ở tầng dịch vụ). |
| NFR-07 | Bảo mật | Giới hạn tần suất (rate limit) đối với đăng nhập và các API AI. |
| NFR-08 | Bảo mật | Kiểm tra loại tệp, kích thước và quét tệp upload. |
| NFR-09 | Độ tin cậy | Tác vụ AI lỗi được thử lại tối đa 3 lần; báo lỗi rõ ràng cho người dùng. |
| NFR-10 | Sẵn sàng | Mục tiêu uptime ≥ 99% (không tính bảo trì có thông báo). |
| NFR-11 | Sao lưu | Sao lưu PostgreSQL hằng ngày; giữ tối thiểu 7 bản. |
| NFR-12 | Khả năng dùng | Giao diện tiếng Việt và tiếng Anh; dùng được trên trình duyệt desktop và mobile. |
| NFR-13 | Khả năng bảo trì | Mã nguồn có test tự động; log có cấu trúc; API có tài liệu OpenAPI. |
| NFR-14 | Triển khai | Đóng gói bằng Docker, chạy được toàn bộ bằng `docker compose`. |
| NFR-15 | Quyền riêng tư | Người dùng có thể xóa tài khoản và toàn bộ dữ liệu liên quan. |
| NFR-16 | Giới hạn tệp | PDF ≤ 50 MB, ảnh ≤ 10 MB, âm thanh ≤ 200 MB (có thể cấu hình). |

---

## 4. Use Case Diagram

### 4.1 Danh sách Actor

- **Người dùng (User):** sinh viên, học sinh, người tự học, người nghiên cứu.
- **Quản trị viên (Admin):** kế thừa mọi quyền của User, thêm quyền quản trị.
- **Dịch vụ AI (AI Service):** hệ thống ngoài (LLM, STT, OCR) được hệ thống gọi tới.

### 4.2 Sơ đồ

```mermaid
flowchart LR
    User([Người dùng])
    Admin([Quản trị viên])
    AI([Dịch vụ AI])

    subgraph SYS[Private AI Platform]
        UC1(Đăng ký / Đăng nhập)
        UC2(Quản lý hồ sơ)
        UC3(Upload tài liệu)
        UC4(Quản lý tài liệu)
        UC5(Tóm tắt PDF)
        UC6(Chuyển âm thanh thành văn bản)
        UC7(Nhận diện nội dung hình ảnh)
        UC8(Tạo câu hỏi trắc nghiệm)
        UC9(Chat với tài liệu)
        UC10(Xem trạng thái tác vụ)
        UC11(Quản lý ghi chú)
        UC12(Quản lý người dùng)
        UC13(Cấu hình hạn mức)
    end

    User --- UC1
    User --- UC2
    User --- UC3
    User --- UC4
    User --- UC5
    User --- UC6
    User --- UC7
    User --- UC8
    User --- UC9
    User --- UC10
    User --- UC11
    Admin --- UC12
    Admin --- UC13
    Admin -. kế thừa quyền .-> User

    UC5 --- AI
    UC6 --- AI
    UC7 --- AI
    UC8 --- AI
    UC9 --- AI
```

### 4.3 Mô tả tóm tắt các Use Case chính

| Mã | Use Case | Actor | Tiền điều kiện | Kết quả |
|----|----------|-------|----------------|---------|
| UC-01 | Đăng ký / Đăng nhập | User | Chưa/đã có tài khoản | Nhận token, vào hệ thống |
| UC-03 | Upload tài liệu | User | Đã đăng nhập | Tệp được lưu, có bản ghi tài liệu |
| UC-05 | Tóm tắt PDF | User, AI | Có tài liệu PDF | Bản tóm tắt được lưu |
| UC-06 | Chuyển âm thanh thành văn bản | User, AI | Có tệp âm thanh | Bản chép văn bản |
| UC-07 | Nhận diện nội dung hình ảnh | User, AI | Có tệp ảnh | Văn bản/nội dung trích xuất |
| UC-08 | Tạo câu hỏi trắc nghiệm | User, AI | Có nội dung hoặc tài liệu | Bộ câu hỏi, đáp án, giải thích |
| UC-09 | Chat với tài liệu | User, AI | Tài liệu đã được lập chỉ mục | Câu trả lời kèm trích dẫn |
| UC-11 | Quản lý ghi chú | User | Đã đăng nhập | Ghi chú được tạo/sửa/xóa |
| UC-12 | Quản lý người dùng | Admin | Có quyền admin | Tài khoản được khóa/mở khóa |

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
    F --> G{Thông tin đúng?}
    G -- Không --> H[Báo lỗi, ghi nhận lần thất bại]
    H --> F
    G -- Có --> I[Cấp access token và refresh token]
    I --> J([Vào trang chính])
```

### 5.2 Luồng chung của một tác vụ AI

Luồng này dùng cho tóm tắt PDF, chuyển âm thanh, nhận diện ảnh và tạo câu hỏi.

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Chọn công cụ AI]
    B --> C[Upload tệp hoặc nhập nội dung]
    C --> D{Tệp hợp lệ về loại và dung lượng?}
    D -- Không --> E[Hiển thị lỗi] --> C
    D -- Có --> F{Còn hạn mức sử dụng?}
    F -- Không --> G[Thông báo hết hạn mức] --> Z([Kết thúc])
    F -- Có --> H[Lưu tệp, tạo tác vụ, trả task_id]
    H --> I[Worker xử lý bằng dịch vụ AI]
    I --> J{Thành công?}
    J -- Không --> K{Còn lượt thử lại?}
    K -- Có --> I
    K -- Không --> L[Đánh dấu lỗi, thông báo người dùng] --> Z
    J -- Có --> M[Lưu kết quả]
    M --> N[Người dùng xem kết quả]
    N --> O{Lưu thành ghi chú?}
    O -- Có --> P[Tạo ghi chú từ kết quả] --> Z
    O -- Không --> Z
```

### 5.3 Chat với tài liệu

```mermaid
flowchart TD
    A([Bắt đầu]) --> B[Chọn tài liệu]
    B --> C{Tài liệu đã được lập chỉ mục?}
    C -- Chưa --> D[Trích xuất văn bản, chia đoạn, tạo embedding]
    D --> E[Lưu chỉ mục]
    C -- Rồi --> F
    E --> F[Người dùng đặt câu hỏi]
    F --> G[Tìm các đoạn liên quan nhất]
    G --> H[Gửi câu hỏi và ngữ cảnh tới LLM]
    H --> I[Trả lời kèm trích dẫn nguồn]
    I --> J{Hỏi tiếp?}
    J -- Có --> F
    J -- Không --> K([Kết thúc])
```

---

## 6. Business Rules

| Mã | Nhóm | Quy tắc |
|----|------|---------|
| BR-01 | Tài khoản | Email là duy nhất; mỗi email chỉ có một tài khoản. |
| BR-02 | Tài khoản | Mật khẩu tối thiểu 8 ký tự, gồm chữ và số. |
| BR-03 | Tài khoản | Đăng nhập sai 5 lần liên tiếp thì khóa tạm 15 phút. |
| BR-04 | Tài khoản | Tài khoản bị khóa không thể đăng nhập hoặc gọi API. |
| BR-05 | Dữ liệu | Người dùng chỉ xem, sửa, xóa tài liệu, ghi chú, kết quả của chính mình. |
| BR-06 | Dữ liệu | Xóa tài liệu sẽ xóa tệp gốc, chỉ mục và kết quả AI liên quan (hoặc đánh dấu để dọn nền). |
| BR-07 | Dữ liệu | Xóa tài khoản sẽ xóa toàn bộ dữ liệu của người dùng. |
| BR-08 | Upload | Chỉ chấp nhận PDF, JPG, PNG, MP3, WAV, M4A; vượt giới hạn dung lượng thì từ chối. |
| BR-09 | Upload | Mỗi người dùng có hạn mức lưu trữ (mặc định 1 GB). |
| BR-10 | AI | Mỗi người dùng có hạn mức tác vụ AI mỗi ngày (mặc định 20); hết hạn mức thì chặn đến ngày hôm sau. |
| BR-11 | AI | Mỗi tác vụ AI phải gắn với một người dùng và một tài liệu hoặc nội dung đầu vào. |
| BR-12 | AI | Tác vụ lỗi không bị trừ hạn mức. |
| BR-13 | AI | Câu trả lời của chat với tài liệu phải dựa trên nội dung tài liệu và kèm trích dẫn đoạn nguồn; không có thông tin thì nói rõ không tìm thấy. |
| BR-14 | AI | Kết quả AI chỉ mang tính hỗ trợ học tập; giao diện hiển thị lưu ý người dùng kiểm tra lại. |
| BR-15 | Trắc nghiệm | Mỗi câu hỏi có đúng một đáp án đúng, tối thiểu 3 lựa chọn, kèm giải thích. |
| BR-16 | Trắc nghiệm | Số câu hỏi mỗi lần tạo từ 1 đến 30. |
| BR-17 | Ghi chú | Ghi chú thuộc về một người dùng; có thể liên kết 0 hoặc 1 tài liệu nguồn. |
| BR-18 | Phân quyền | Admin không được xem nội dung tài liệu riêng của người dùng, chỉ xem số liệu và trạng thái. |
| BR-19 | Bảo mật | Access token hết hạn sau 15–30 phút; refresh token hết hạn sau 7 ngày và bị thu hồi khi đăng xuất. |
