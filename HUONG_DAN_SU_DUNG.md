# Tìm sách từ ảnh bìa: hướng dẫn sử dụng

Ứng dụng nhận diện chữ trên ảnh bìa sách tiếng Việt, rút ra từ khóa rồi tìm thông tin cuốn sách trên Google.

## A. Dành cho người dùng (bản chạy online, không cần cài gì)

1. Mở đường link do nhóm cung cấp: `https://......` (điền link vào đây).
2. Nếu được hỏi, nhập mật khẩu truy cập.
3. Bấm **Browse files** và chọn ảnh bìa sách (png, jpg, jpeg, webp, bmp).
4. Bấm **Phân tích ảnh**. Lần mở đầu có thể chậm vài chục giây do hệ thống đang khởi động.
5. Xem kết quả:
   - Ảnh có khung chữ: **xanh** là chữ được giữ lại, **đỏ** là chữ bị loại vì độ tin cậy thấp.
   - Bảng chữ nhận diện được kèm độ tin cậy, và từ khóa TF-IDF.
6. Chỉnh lại truy vấn nếu cần (ví dụ xóa từ bị đọc sai), rồi bấm **Tìm trên Google**.

**Lưu ý**
- Mỗi người có số lượt tìm Google giới hạn trong một phiên, và cả hệ thống có giới hạn mỗi ngày. Khi hết lượt, ứng dụng sẽ báo và bạn quay lại sau.
- Ảnh rõ nét, chụp thẳng, chữ không bị lóa sẽ cho kết quả tốt hơn.
- Có thể kéo thanh **Ngưỡng tin cậy OCR** lên 0.9 ở thanh bên để loại bớt chữ đọc sai.

## B. Dành cho người triển khai

### B1. Chạy trên máy cá nhân (Windows)

1. Cài **Python 3.10 – 3.12** (tick "Add Python to PATH").
2. Tải mã nguồn (**Code → Download ZIP**) hoặc `git clone`, giải nén vào đường dẫn ngắn, không dấu (ví dụ `D:\OCR`).
3. Bấm đúp **`chay_app.bat`**. Lần đầu nó tự tạo môi trường, cài thư viện (10 – 20 phút, cần mạng) và hỏi API key Serper (lấy tại https://serper.dev, có thể để trống nếu chỉ cần OCR). Các lần sau chạy ngay.
4. Đóng cửa sổ đen để tắt ứng dụng. Cần cài lại từ đầu thì xóa thư mục `venv` rồi chạy lại.

### B2. Cho nhiều người dùng chung (key Serper của chủ dự án)

Người dùng chỉ mở link, key nằm trên máy chủ nên không bị lộ. Đặt các biến môi trường (trong `.env` hoặc mục **Secrets** của nơi host):

| Biến | Ý nghĩa |
|---|---|
| `SERPER_API_KEY` | API key Serper của chủ dự án |
| `PUBLIC_MODE=1` | Bật giới hạn lượt tìm, ẩn nút thêm vào corpus |
| `APP_PASSWORD` | Mật khẩu truy cập (không đặt thì ai có link cũng vào được) |
| `MAX_SEARCHES_PER_DAY` | Tổng lượt tìm Google mỗi ngày (mặc định 100) |
| `MAX_SEARCHES_PER_SESSION` | Lượt tìm mỗi người dùng (mặc định 15) |

**Cách 1: chạy trên máy của bạn và mở link công khai (miễn phí, hợp để demo)**
1. Cài `cloudflared` của Cloudflare.
2. Đặt các biến ở trên vào `.env`, bật app bằng `chay_app.bat`.
3. Chạy `cloudflared tunnel --url http://localhost:8501` để nhận link dạng `https://xxxx.trycloudflare.com`.
4. Máy phải bật và app đang chạy thì mới truy cập được, link đổi mỗi lần chạy lại.

**Cách 2: máy chủ chạy Docker (Hugging Face Spaces loại Docker, VPS...)**
- Dùng `Dockerfile` và `.dockerignore` có sẵn (cổng 7860, bật sẵn `PUBLIC_MODE`).
- Khai báo `SERPER_API_KEY` và `APP_PASSWORD` trong phần Secrets, không ghi vào file.
- Cần tối thiểu khoảng 4 GB RAM. Với Hugging Face Space, README của Space cần có `sdk: docker` và `app_port: 7860`; nên dùng một repo riêng chỉ chứa code của app.
- Lần đầu mở OCR sẽ chậm vì phải tải mô hình.

### B3. Quản lý corpus và dữ liệu

- `download_covers.py` tải ảnh bìa qua Serper, `batch_corpus.py` OCR hàng loạt để thêm vào corpus TF-IDF (xem `QUA_TRINH_LAM_VIEC.md`).
- Nên xem lại ảnh và xóa ảnh không phải bìa sách trước khi thêm vào corpus.
- Ảnh bìa có bản quyền: chỉ dùng cho mục đích học tập, không đưa bộ ảnh lên GitHub.

## C. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Cài thư viện lỗi giữa chừng | Kiểm tra mạng rồi chạy lại `chay_app.bat` |
| Báo thiếu Python | Cài Python 3.10 – 3.12 và tick "Add Python to PATH" |
| Báo thiếu `SERPER_API_KEY` | Điền key vào file `.env` (một dòng `SERPER_API_KEY=...`, không có dấu ngoặc kép) |
| Hết lượt tìm Google | Chờ sang ngày hôm sau hoặc tăng `MAX_SEARCHES_PER_DAY` |
| OCR đọc sai nhiều | Thử bật hoặc tắt tiền xử lý ảnh ở thanh bên, hoặc chụp ảnh rõ hơn |

## D. Bảo mật

- **Không** đưa file `.env` lên GitHub. Lỡ đưa lên thì phải tạo lại API key mới trên serper.dev.
- Không chia sẻ key Serper trực tiếp, hãy để người dùng đi qua ứng dụng đã đặt giới hạn lượt tìm.
