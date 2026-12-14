# Helpdesk Agent · Sao Mai Mobile

Project Helpdesk Agent của môn **Agentic Engineering** (Mini-course Agentic AI 2026, Khoa CNTT, ĐH KHTN).
Mỗi buổi học, repo này được xây thêm một phần của Agent.

## Doanh nghiệp hư cấu: Sao Mai Mobile

**Sao Mai Mobile** là một shop online (có 2 cửa hàng ở TP.HCM) bán **điện thoại và phụ kiện**:
iPhone, Samsung Galaxy, Xiaomi, cùng tai nghe, sạc, ốp lưng.

- Kênh bán: website, fanpage và 2 cửa hàng (Quận 1, Thủ Đức).
- Giao hàng toàn quốc, thanh toán khi nhận hàng (COD) hoặc chuyển khoản, có trả góp 0%.
- Mã đơn hàng có dạng `SM` + 5 chữ số, ví dụ `SM10234`.
- Khách được nhận diện bằng số điện thoại di động Việt Nam (10 số, bắt đầu bằng `0`).

Helpdesk Agent trả lời tin nhắn của khách thay cho nhân viên chăm sóc khách hàng, trong phạm vi quyền được giao.

## 5 loại yêu cầu khách hay gửi

| # | Loại yêu cầu | Mã intent | Ví dụ tin nhắn của khách | Agent cần gì để xử lý |
|---|---|---|---|---|
| 1 | **Tra cứu tình trạng đơn hàng** | `order_status` | "Đơn SM10234 của mình giao tới đâu rồi shop?" | Mã đơn hoặc số điện thoại đặt hàng → tra đơn hàng |
| 2 | **Hỏi còn hàng và giá sản phẩm** | `product_availability` | "iPhone 15 128GB màu đen còn hàng không, giá bao nhiêu?" | Tên sản phẩm, dung lượng, màu → tra tồn kho |
| 3 | **Đổi trả, hoàn tiền** | `return_refund` | "Máy mới mua bị lỗi loa, mình muốn đổi máy khác" | Mã đơn, lý do, ngày nhận hàng → kiểm tra điều kiện đổi trả |
| 4 | **Bảo hành, hỗ trợ kỹ thuật** | `warranty_support` | "Điện thoại mua ở shop 8 tháng giờ sạc không vào" | Mã đơn hoặc số điện thoại, mô tả lỗi → tạo ticket bảo hành |
| 5 | **Hỏi chính sách mua hàng** | `policy_question` | "Shop có trả góp 0% không? Giao ra Đà Nẵng mất mấy ngày?" | Tra chính sách (giao hàng, thanh toán, trả góp, đổi trả) |

Tin nhắn không thuộc 5 loại trên (chào hỏi, hỏi chuyện ngoài lề, yêu cầu ngoài phạm vi shop)
được xếp vào intent `other`: Agent trả lời lịch sự và không gọi Tool.

### Ngoài thẩm quyền của Agent

Agent **chỉ đọc** dữ liệu ở Buổi 1. Các hành động sau phải chuyển cho nhân viên (sẽ làm ở các buổi sau):
hoàn tiền, duyệt đổi trả, hủy đơn đã giao cho đơn vị vận chuyển, thay đổi giá.
