"""Tính năng 1: schema Pydantic cho kết quả phân loại ý định.

Model chỉ được trả dữ liệu theo đúng schema này. Pydantic kiểm tra cấu trúc
(thiếu field, sai kiểu, sai enum) và chuẩn hoá mã đơn, số điện thoại để code
phía sau dùng được ngay. Schema KHÔNG kiểm tra nội dung có đúng hay không.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# 5 loại yêu cầu trong README.md, cộng "other" cho tin nhắn ngoài phạm vi.
Intent = Literal[
    "order_status",          # 1. Tra cứu tình trạng đơn hàng
    "product_availability",  # 2. Hỏi còn hàng và giá sản phẩm
    "return_refund",         # 3. Đổi trả, hoàn tiền
    "warranty_support",      # 4. Bảo hành, hỗ trợ kỹ thuật
    "policy_question",       # 5. Hỏi chính sách mua hàng
    "other",                 # Ngoài 5 loại trên
]

ORDER_ID_PATTERN = re.compile(r"^SM\d{5}$")
PHONE_PATTERN = re.compile(r"^0[35789]\d{8}$")


class IntentClassification(BaseModel):
    """Kết quả phân loại một tin nhắn của khách."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent = Field(description="Loại yêu cầu của khách")
    order_id: str | None = Field(
        default=None,
        description="Mã đơn hàng dạng SM + 5 chữ số (vd SM10234); null nếu khách không nêu",
    )
    phone: str | None = Field(
        default=None,
        description="Số điện thoại di động Việt Nam 10 số, bắt đầu bằng 0; null nếu khách không nêu",
    )
    reason: str = Field(description="Lý do ngắn gọn cho intent đã chọn, dựa trên tin nhắn")

    @field_validator("order_id", mode="before")
    @classmethod
    def normalize_order_id(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        if not isinstance(value, str):
            raise ValueError("order_id phải là chuỗi")
        normalized = re.sub(r"[\s\-#]", "", value).upper()
        if not ORDER_ID_PATTERN.fullmatch(normalized):
            raise ValueError(f"order_id '{value}' sai định dạng, cần SM + 5 chữ số, vd SM10234")
        return normalized

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        if not isinstance(value, (str, int)):
            raise ValueError("phone phải là chuỗi")
        digits = re.sub(r"\D", "", str(value))
        if digits.startswith("84") and len(digits) == 11:  # +84 909 123 456 -> 0909123456
            digits = "0" + digits[2:]
        if not PHONE_PATTERN.fullmatch(digits):
            raise ValueError(
                f"phone '{value}' không phải số di động Việt Nam hợp lệ (10 số, bắt đầu 03/05/07/08/09)"
            )
        return digits
