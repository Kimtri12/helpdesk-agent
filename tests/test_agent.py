"""Kiểm tra vòng lặp Agent bằng model giả, không cần API key."""

from helpdesk.agent import LoopDetector, ModelTurn, ToolCall, run_agent
from helpdesk.schemas import IntentClassification


def fake_classify(message):
    return IntentClassification(intent="order_status", order_id=None, phone=None, reason="test")


def scripted(turns):
    """Model giả trả lần lượt các ModelTurn cho trước; ghi lại messages nó thấy."""
    it = iter(turns)
    seen = []

    def chat(messages, tools):
        seen.append(list(messages))
        return next(it)

    chat.seen = seen
    return chat


def run(chat, **kw):
    return run_agent("tin nhắn", chat=chat, classify_fn=fake_classify, log=lambda s: None, **kw)


def test_tool_then_final_answer():
    chat = scripted(
        [
            ModelTurn("", [ToolCall("c1", "lookup_order", '{"order_id": "SM10234"}')]),
            ModelTurn("Đơn SM10234 đang giao.", []),
        ]
    )
    r = run(chat)
    assert r.stop_reason == "final_answer" and r.steps == 2 and r.tool_calls == 1
    # Observation được nạp lại vào context, gắn với đúng tool_call_id.
    tool_msg = chat.seen[1][-1]
    assert tool_msg["role"] == "tool" and tool_msg["tool_call_id"] == "c1"
    assert "GHTK" in tool_msg["content"]


def test_budget_exhausted_without_detector():
    turns = [ModelTurn("", [ToolCall(f"c{i}", "lookup_order", '{"order_id": "SM99999"}')]) for i in range(10)]
    r = run(scripted(turns), budget=8, use_detector=False)
    assert r.stop_reason == "budget_exhausted" and r.tool_calls == 8 and r.needs_human


def test_detector_stops_on_third_repeat():
    turns = [ModelTurn("", [ToolCall(f"c{i}", "lookup_order", '{"order_id": "SM99999"}')]) for i in range(10)]
    r = run(scripted(turns), budget=8)
    # Lần đề xuất thứ 3 bị chặn trước khi thực thi (như s1_04): tool chỉ chạy 2 lần.
    assert r.stop_reason == "loop_detected" and r.steps == 3 and r.tool_calls == 2


def test_detector_catches_same_observation_with_different_args():
    # Gọi tool không tồn tại, mỗi lần args khác nhau, nhưng observation (lỗi) giống hệt.
    turns = [ModelTurn("", [ToolCall(f"c{i}", "refund_order", f'{{"x": {i}}}')]) for i in range(10)]
    r = run(scripted(turns), budget=8)
    assert r.stop_reason == "loop_detected" and r.tool_calls == 3


def test_no_progress_signal():
    d = LoopDetector(no_progress_steps=3)
    assert d.end_step([{"ok": True, "a": 1}]) is None
    assert d.end_step([{"ok": True, "a": 1}]) is None  # trùng, không mới: 1
    assert d.end_step([{"ok": False}]) is None           # 2
    assert "không tiến triển" in d.end_step([{"ok": False}])


def test_empty_answer_is_not_success():
    r = run(scripted([ModelTurn("  ", [])]))
    assert r.stop_reason == "empty_answer" and r.needs_human
