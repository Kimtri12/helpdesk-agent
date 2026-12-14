"""Yêu cầu 5 của Lab Buổi 1: chạy 3 câu hỏi mẫu, lưu toàn bộ trace vào runs/buoi1.txt.

    python run_buoi1.py
"""

import sys
from datetime import datetime
from pathlib import Path

from helpdesk.agent import run_agent
from helpdesk.llm import BASE_URL, MODEL

QUESTIONS = [
    # 1. Tra đơn hàng (tool lookup_order)
    "Chào shop, đơn hàng SM10234 của mình giao tới đâu rồi, khi nào nhận được vậy?",
    # 2. Tra tồn kho (tool check_inventory), có màu hết hàng
    "Shop còn Galaxy S24 256GB màu đen không? Nếu hết thì màu nào còn, giá bao nhiêu?",
    # 3. Cần cả 2 tool: tra đơn theo số điện thoại rồi tra tồn kho sản phẩm khác
    "Mình là An, sđt 0909 123 456. Đơn gần nhất của mình đã thanh toán chưa? "
    "Tiện cho hỏi iPhone 15 128GB màu xanh còn hàng ở cửa hàng Thủ Đức không?",
]

OUT = Path(__file__).resolve().parent / "runs" / "buoi1.txt"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    lines: list[str] = []

    def log(s: str = "") -> None:
        print(s)
        lines.append(s)

    log("Helpdesk Agent · Sao Mai Mobile · Lab Buổi 1")
    log(f"Thời điểm chạy: {datetime.now():%Y-%m-%d %H:%M:%S}")
    log(f"Model: {MODEL} · Endpoint: {BASE_URL} · Ngân sách: 6 bước, phát hiện lặp bật")

    summary = []
    for i, q in enumerate(QUESTIONS, 1):
        log("")
        log("=" * 80)
        log(f"CÂU HỎI {i}: {q}")
        log("=" * 80)
        r = run_agent(q, budget=6, log=log)
        summary.append(
            f"Câu {i}: intent={r.classification.intent if r.classification else '?'} · "
            f"stop_reason={r.stop_reason} · {r.steps} bước · {r.tool_calls} tool call · "
            f"token {r.input_tokens}+{r.output_tokens}"
        )

    log("")
    log("=" * 80)
    log("TỔNG KẾT")
    for s in summary:
        log(s)

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nĐã lưu {OUT}")


if __name__ == "__main__":
    main()
