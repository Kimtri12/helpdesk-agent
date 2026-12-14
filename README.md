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

## Buổi 1 · Helpdesk Agent tối thiểu

```
Tin nhắn khách
   │
   ▼
[Tính năng 1] classify() ──► IntentClassification {intent, order_id, phone, reason}   (Pydantic, retry khi sai)
   │
   ▼
Vòng lặp Agent (tối đa N bước)
   01 Dựng ngữ cảnh ─► 02 Model chọn: gọi tool / trả lời cuối ─► 03 Harness kiểm tra + chạy tool
   ─► 04 Ghi observation ─► 05 Xét điều kiện dừng: xong · hết ngân sách · phát hiện lặp → chuyển người
```

| File | Nội dung |
|---|---|
| `helpdesk/schemas.py` | Schema Pydantic `IntentClassification`: `intent`, `order_id`, `phone`, `reason` |
| `helpdesk/classifier.py` | Phân loại tin nhắn ra JSON đúng schema, retry kèm lỗi theo field |
| `helpdesk/tools.py` | 2 Tool chỉ đọc: `lookup_order`, `check_inventory`; kiểm tra tên và tham số trước khi chạy |
| `data/*.json` | Dữ liệu giả: đơn hàng, tồn kho |
| `helpdesk/agent.py` | Vòng lặp Agent: ngân sách bước, ngân sách token, `LoopDetector` (3 tín hiệu lặp) |
| `main.py` | Chạy Agent cho một tin nhắn |
| `scripts/demo_stop_conditions.py` | So sánh chỉ có ngân sách và có thêm bộ phát hiện lặp (offline) |
| `tests/` | Test chạy offline bằng model giả |

### Điều kiện dừng (do harness kiểm tra, không hỏi model "xong chưa")

| stop_reason | Khi nào |
|---|---|
| `final_answer` | Model trả lời mà không gọi tool, câu trả lời không rỗng |
| `budget_exhausted` | Hết số bước cho phép (`--budget`, mặc định 6) |
| `token_budget_exhausted` | Tổng token vượt trần của một phiên (mặc định 40.000) |
| `loop_detected` | Cùng tool + args được đề xuất lần thứ 3 (bị chặn trước khi chạy, như `s1_04`), cùng một kết quả lặp 3 lần, hoặc 3 bước liền không có thông tin mới |
| `empty_answer` | Model trả về rỗng |

Mọi trường hợp dừng bất thường đều trả lời khách là đã chuyển nhân viên, và ghi lại kết quả dở dang.

## Cách chạy

Yêu cầu: Python 3.10 trở lên.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # rồi mở .env, dán API key FIT-AI vào FIT_API_KEY
```

```powershell
python main.py "Đơn SM10234 của mình giao tới đâu rồi?"
python main.py --budget 2 "Shop còn iPhone 15 màu đen không?"
python scripts/demo_stop_conditions.py     # offline, không cần key
python -m pytest                           # offline, không cần key
```

### Kết quả chạy Buổi 1

`python run_buoi1.py` chạy 3 câu hỏi mẫu với model thật và lưu toàn bộ trace vào [`runs/buoi1.txt`](runs/buoi1.txt):

| # | Câu hỏi | Intent | Tool đã gọi | Kết quả |
|---|---|---|---|---|
| 1 | Đơn SM10234 giao tới đâu rồi? | `order_status` | `lookup_order` | Trả lời đúng trạng thái, ngày giao dự kiến, 2 bước |
| 2 | Galaxy S24 256GB đen còn không, hết thì màu nào còn? | `product_availability` | `check_inventory` × 2 | Báo hết màu đen, ngày về hàng, gợi ý màu tím, 3 bước |
| 3 | Đơn gần nhất (tra theo sđt) đã thanh toán chưa + iPhone 15 xanh ở Thủ Đức | `order_status` | `lookup_order` + `check_inventory` | Gọi 2 tool trong cùng một bước, trả lời cả 2 ý, 2 bước |

Model mặc định `Qwen-27B` qua API FIT-AI (`https://api-fit.hcmus.edu.vn/v1`, chuẩn OpenAI).
SDK tự thử lại lỗi 429 với exponential backoff.
