# Tìm sách từ ảnh bìa: hướng dẫn cài đặt và sử dụng

Ứng dụng nhận diện chữ trên ảnh bìa sách tiếng Việt, rút ra từ khóa rồi tìm thông tin cuốn sách trên Google. Ứng dụng chạy ngay trên máy của bạn (Windows).

## 1. Yêu cầu

- Windows 10 hoặc 11, có kết nối mạng (lần cài đầu cần tải khoảng vài GB thư viện và mô hình).
- Khoảng 5 GB trống ổ đĩa và nên có RAM từ 8 GB.
- **Python 3.10 – 3.12**, tải tại https://www.python.org/downloads/. Khi cài nhớ **tick "Add Python to PATH"**.
- **API key Serper** (dùng để tìm trên Google), lấy miễn phí tại https://serper.dev sau khi đăng ký tài khoản. Có thể bỏ qua nếu chỉ cần nhận diện chữ, nhưng khi đó sẽ không tìm được trên Google.

## 2. Cài đặt (chỉ làm một lần)

1. Tải mã nguồn từ GitHub: bấm **Code → Download ZIP**, rồi giải nén.
   Nên giải nén vào thư mục có đường dẫn **ngắn và không có dấu** (ví dụ `D:\OCR`).
2. Bấm đúp file **`chay_app.bat`** trong thư mục vừa giải nén.
3. Chờ trong lần chạy đầu tiên (khoảng 10 – 20 phút), chương trình tự động:
   - tạo môi trường Python riêng cho dự án,
   - cài tất cả thư viện cần thiết,
   - hỏi bạn dán **API key Serper** (nhấn Enter để bỏ qua nếu chưa có).
4. Khi cài xong, trình duyệt tự mở giao diện ứng dụng.

## 3. Sử dụng hằng ngày

1. Bấm đúp **`chay_app.bat`**, trình duyệt tự mở ứng dụng (lần mở OCR đầu tiên sẽ chậm vì phải tải mô hình về máy).
2. Bấm **Browse files** và chọn ảnh bìa sách (png, jpg, jpeg, webp, bmp).
3. Bấm **Phân tích ảnh** và xem kết quả:
   - Ảnh có khung chữ: **xanh** là chữ được giữ lại, **đỏ** là chữ bị loại vì độ tin cậy thấp.
   - Bảng chữ nhận diện được kèm độ tin cậy, và từ khóa TF-IDF.
4. Chỉnh lại truy vấn nếu cần (ví dụ xóa từ bị đọc sai), rồi bấm **Tìm trên Google**.
5. Dùng xong thì đóng cửa sổ đen để tắt ứng dụng.

**Mẹo để kết quả tốt hơn**
- Dùng ảnh rõ nét, chụp thẳng, chữ không bị lóa.
- Kéo **Ngưỡng tin cậy OCR** lên khoảng 0.9 ở thanh bên để loại bớt chữ đọc sai.
- Thử bật hoặc tắt **Tiền xử lý ảnh** và so sánh kết quả.

## 4. Đổi hoặc thêm API key Serper

Mở file `.env` trong thư mục dự án bằng Notepad (nếu chưa có thì tạo mới) và ghi đúng một dòng, không dấu ngoặc kép:

```
SERPER_API_KEY=key_của_bạn
```

Lưu lại rồi chạy lại ứng dụng. Mỗi người dùng nên dùng key riêng của mình.

## 5. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Báo chưa cài Python | Cài Python 3.10 – 3.12 và tick "Add Python to PATH", rồi chạy lại `chay_app.bat` |
| Cài thư viện lỗi giữa chừng | Kiểm tra mạng rồi chạy lại `chay_app.bat` |
| Cần cài lại từ đầu | Xóa thư mục `venv`, rồi chạy lại `chay_app.bat` |
| Báo thiếu `SERPER_API_KEY` | Điền key vào file `.env` như mục 4 |
| Trình duyệt không tự mở | Mở thủ công địa chỉ `http://localhost:8501` |
| OCR đọc sai nhiều | Xem mục "Mẹo" ở trên hoặc chụp ảnh rõ hơn |

## 6. Dành cho người phát triển

- Cập nhật mã nguồn: `git pull`. Nếu có thêm thư viện mới thì xóa file `venv\.da_cai` rồi chạy lại `chay_app.bat` để nó cài bổ sung.
- Chạy bằng dòng lệnh: `python ocr_search.py anh.png --preprocess --google`.
- Mở rộng corpus TF-IDF:
  ```
  python download_covers.py "bìa sách tiểu thuyết tiếng Việt" -n 100 -o anh_bia
  python batch_corpus.py anh_bia --preprocess
  ```
  Nên xem lại ảnh và xóa ảnh không phải bìa sách trước khi thêm vào corpus.
- Chi tiết quá trình xây dựng: xem `QUA_TRINH_LAM_VIEC.md`.

## 7. Lưu ý bảo mật và bản quyền

- **Không** đưa file `.env` lên GitHub (đã nằm trong `.gitignore`). Lỡ đưa lên thì phải tạo lại API key mới trên serper.dev.
- Ảnh bìa sách có bản quyền: chỉ dùng cho mục đích học tập và không đưa bộ ảnh lên GitHub.
