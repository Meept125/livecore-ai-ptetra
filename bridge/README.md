# TikTok LIVE Bridge trên Render (miễn phí)

Bridge này lấy bình luận / quà / follow / share / like **thật** từ một phiên TikTok LIVE
(thư viện TikTokLive) rồi chuyển qua WebSocket cho LiveCore AI. Chạy trên Render để không
phải mở `run_bridge.bat` trên máy.

## Deploy lần đầu (khoảng 5 phút)
1. Vào https://render.com → **Sign up with GitHub** (dùng tài khoản GitHub có repo này).
2. Bấm **New +** → **Blueprint** → chọn repo `livecore-ai-ptetra` → **Apply**.
   Render đọc file `render.yaml` ở gốc repo và tạo dịch vụ `livecore-bridge` (gói Free).
3. Đợi build xong (trạng thái **Live**). Địa chỉ dịch vụ có dạng
   `https://livecore-bridge.onrender.com` (nếu tên đã có người dùng, Render thêm hậu tố — xem
   địa chỉ thật ở đầu trang dịch vụ).
4. Trong LiveCore AI → **Phòng live** → nguồn **Bình luận thật** → ô **Địa chỉ bridge** nhập
   `wss://<địa chỉ ở bước 3, bỏ https://>` (mặc định đã là `wss://livecore-bridge.onrender.com`).

## Lưu ý gói miễn phí
- Dịch vụ **ngủ sau 15 phút không có truy cập**. Lần đầu kết nối sau khi ngủ mất ~1 phút để
  thức dậy — app tự thử lại và báo "Máy chủ bridge đang khởi động". Trước giờ demo nên bấm kết
  nối trước vài phút.
- Kết nối có thể bị ngắt định kỳ; app tự nối lại và gửi lại lệnh kết nối TikTok.
- TikTok có thể hạn chế kết nối từ máy chủ đám mây. Nếu không kết nối được, chạy
  `run_bridge.bat` trên máy và đổi địa chỉ bridge thành `ws://localhost:8765`.
