"""Minh hoạ điều kiện dừng giống Demo 1.4 (s1_04), chạy offline bằng model giả.

Model giả "cứng đầu": luôn gọi lookup_order với cùng một mã đơn không tồn tại.

    python scripts/demo_stop_conditions.py

Cấu hình 1: chỉ có ngân sách 8 bước  -> gọi tool 8 lần, dừng vì hết ngân sách.
Cấu hình 2: thêm bộ phát hiện lặp    -> lần đề xuất thứ 3 bị chặn trước khi chạy, chuyển cho người.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from helpdesk.agent import ModelTurn, ToolCall, run_agent  # noqa: E402
from helpdesk.schemas import IntentClassification  # noqa: E402

MESSAGE = "Đơn SM99999 của mình đâu rồi?"


def stubborn_model(messages, tools):
    n = sum(1 for m in messages if m["role"] == "assistant") + 1
    return ModelTurn("", [ToolCall(f"call_{n}", "lookup_order", '{"order_id": "SM99999"}')])


def fake_classify(message):
    return IntentClassification(intent="order_status", order_id="SM99999", reason="Khách hỏi đơn hàng")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for title, use_detector in [("CHỈ CÓ NGÂN SÁCH 8 BƯỚC", False), ("THÊM BỘ PHÁT HIỆN LẶP", True)]:
        print(f"\n===== {title} =====")
        r = run_agent(
            MESSAGE, budget=8, use_detector=use_detector, chat=stubborn_model, classify_fn=fake_classify
        )
        print(f"=> stop_reason={r.stop_reason}, tool_calls={r.tool_calls}")
