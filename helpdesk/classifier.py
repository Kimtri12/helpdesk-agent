"""Tính năng 1: phân loại ý định, trích mã đơn và số điện thoại ra JSON có schema.

Cách làm giống Demo 1.1 (s1_01_structured_output):
  1. Gửi tin nhắn + JSON Schema sinh từ Pydantic cho model.
  2. Pydantic kiểm tra output.
  3. Sai thì gửi lại model kèm thông báo lỗi theo từng field, cho sửa (có giới hạn lần thử).
"""

from __future__ import annotations

import json
import re
from typing import Callable

from pydantic import ValidationError

from .schemas import IntentClassification

# complete(messages) -> nội dung text của model. Tách ra để test được không cần API.
CompleteFn = Callable[[list[dict]], str]

SYSTEM_PROMPT = f"""Bạn là bộ phân loại tin nhắn khách hàng của Sao Mai Mobile, shop online bán điện thoại và phụ kiện.

Nhiệm vụ: đọc MỘT tin nhắn của khách và trả về DUY NHẤT một object JSON đúng schema sau, không thêm chữ nào khác, không bọc trong ```:
{json.dumps(IntentClassification.model_json_schema(), ensure_ascii=False)}

Ý nghĩa intent:
- order_status: hỏi tình trạng, vị trí, thời gian giao của đơn hàng đã đặt.
- product_availability: hỏi sản phẩm còn hàng không, giá, màu, dung lượng.
- return_refund: muốn đổi máy, trả hàng, hoàn tiền.
- warranty_support: bảo hành, sửa chữa, máy bị lỗi sau thời gian dùng, hỏi kỹ thuật.
- policy_question: hỏi chính sách chung (giao hàng, thanh toán, trả góp, điều kiện đổi trả) không gắn với đơn cụ thể.
- other: chào hỏi, chuyện ngoài lề, không thuộc các loại trên.

Quy tắc:
- order_id: chỉ điền nếu khách ghi mã đơn dạng SM + 5 chữ số, viết hoa, bỏ khoảng trắng. Không tự bịa.
- phone: chỉ điền nếu khách ghi số điện thoại; chuẩn hoá về 10 số bắt đầu bằng 0.
- Nếu tin nhắn có nhiều ý, chọn intent của việc chính khách cần làm.
- reason: một câu tiếng Việt ngắn.

Ví dụ:
Tin nhắn: "đơn sm 10234 của mình tới đâu rồi"
JSON: {{"intent": "order_status", "order_id": "SM10234", "phone": null, "reason": "Khách hỏi tình trạng giao của đơn SM10234"}}
Tin nhắn: "Galaxy S24 còn màu tím không shop, sđt mình 0912 345 678"
JSON: {{"intent": "product_availability", "order_id": null, "phone": "0912345678", "reason": "Khách hỏi còn hàng Galaxy S24 màu tím"}}
"""


def _extract_json(text: str) -> str:
    """Model hay bọc JSON trong ``` hoặc thêm chữ: lấy đoạn {...} đầu tiên."""
    text = re.sub(r"```(?:json)?", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def _format_errors(err: ValidationError) -> str:
    lines = []
    for e in err.errors():
        field = ".".join(str(p) for p in e["loc"]) or "(toàn bộ JSON)"
        lines.append(f"- {field}: {e['msg']}")
    return "\n".join(lines)


_RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {"name": "intent_classification", "schema": IntentClassification.model_json_schema()},
}
_constrained_ok = True  # tắt nếu endpoint không nhận response_format


def _default_complete(messages: list[dict]) -> str:
    """Gọi model với constrained output (JSON Schema) như common/llm.py của demo.

    Ràng buộc schema ở API mạnh hơn chỉ dặn "trả JSON" trong prompt (slide 32), nhưng vẫn
    giữ Pydantic validation + retry phía sau vì schema không đảm bảo nội dung đúng.
    Endpoint không hỗ trợ response_format thì tự quay về prompt-only.
    """
    global _constrained_ok
    from openai import BadRequestError

    from .llm import MODEL, get_client

    kw = dict(model=MODEL, messages=messages, temperature=0, max_tokens=300)
    if _constrained_ok:
        try:
            resp = get_client().chat.completions.create(**kw, response_format=_RESPONSE_FORMAT)
            return resp.choices[0].message.content or ""
        except BadRequestError:
            _constrained_ok = False
    resp = get_client().chat.completions.create(**kw)
    return resp.choices[0].message.content or ""


class ClassificationError(RuntimeError):
    """Hết số lần thử mà model vẫn không trả JSON hợp lệ."""


def classify(
    message: str,
    complete: CompleteFn | None = None,
    max_attempts: int = 3,
) -> IntentClassification:
    """Phân loại một tin nhắn; trả về object đã được Pydantic kiểm tra."""
    complete = complete or _default_complete
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Tin nhắn: {message!r}"},
    ]
    last_error = ""
    for _ in range(max_attempts):
        raw = complete(messages)
        try:
            return IntentClassification.model_validate_json(_extract_json(raw))
        except ValidationError as err:
            last_error = _format_errors(err)
            # Retry kèm thông báo lỗi theo tên field, để model sửa đúng chỗ.
            messages.append({"role": "assistant", "content": raw})
            messages.append(
                {
                    "role": "user",
                    "content": "JSON chưa hợp lệ theo schema:\n"
                    f"{last_error}\nHãy trả lại DUY NHẤT object JSON đã sửa.",
                }
            )
    raise ClassificationError(f"Model không trả JSON hợp lệ sau {max_attempts} lần:\n{last_error}")
