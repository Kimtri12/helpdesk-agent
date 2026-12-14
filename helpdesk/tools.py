"""Tính năng 2: hai Tool CHỈ ĐỌC trên dữ liệu giả JSON.

- lookup_order: tra đơn hàng theo mã đơn và/hoặc số điện thoại.
- check_inventory: tra tồn kho và giá theo tên sản phẩm, màu, dung lượng.

Nguyên tắc (theo slide Buổi 1):
- Model chỉ ĐỀ XUẤT lời gọi; harness kiểm tra tên Tool có trong danh sách cho phép,
  kiểm tra tham số bằng Pydantic rồi mới thực thi (execute_tool).
- Observation gọn: JSON chỉ gồm các field cần để trả lời khách.
- Lỗi luôn kèm "hint" nói rõ phải làm gì khác, để model không gọi lặp lại vô ích.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .schemas import IntentClassification

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(name: str) -> list[dict]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _fold(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt: 'Xanh Dương' -> 'xanh duong'."""
    text = unicodedata.normalize("NFD", text.lower()).replace("đ", "d")
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def _error(message: str, hint: str) -> dict:
    return {"ok": False, "error": message, "hint": hint}


# ---------------------------------------------------------------- lookup_order

STATUS_VI = {
    "pending": "Chờ thanh toán / xác nhận",
    "confirmed": "Đã xác nhận, đang đóng gói",
    "shipping": "Đang giao",
    "delivered": "Đã giao",
    "cancelled": "Đã huỷ",
}


class LookupOrderArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str | None = Field(default=None, description="Mã đơn dạng SM + 5 chữ số, vd SM10234")
    phone: str | None = Field(default=None, description="Số điện thoại đặt hàng, 10 số bắt đầu bằng 0")

    @model_validator(mode="after")
    def _need_one(self) -> "LookupOrderArgs":
        if not self.order_id and not self.phone:
            raise ValueError("cần ít nhất order_id hoặc phone")
        # Dùng lại bộ chuẩn hoá của schema tính năng 1 để định dạng thống nhất.
        norm = IntentClassification(intent="order_status", order_id=self.order_id, phone=self.phone, reason="-")
        self.order_id, self.phone = norm.order_id, norm.phone
        return self


def _mask_phone(phone: str) -> str:
    return phone[:3] + "****" + phone[-3:]


def _order_view(order: dict) -> dict:
    """Chỉ đưa các field cần cho câu trả lời; che bớt số điện thoại."""
    ship = order["shipping"]
    return {
        "order_id": order["order_id"],
        "created_at": order["created_at"],
        "status": order["status"],
        "status_text": STATUS_VI[order["status"]],
        "items": [f'{i["qty"]} x {i["name"]}' for i in order["items"]],
        "total_vnd": order["total"],
        "payment": order["payment"],
        "carrier": ship.get("carrier"),
        "tracking_code": ship.get("tracking_code"),
        "eta": ship.get("eta"),
        "delivered_at": ship.get("delivered_at"),
        "last_update": ship.get("last_update"),
        "phone_masked": _mask_phone(order["phone"]),
    }


def lookup_order(order_id: str | None = None, phone: str | None = None) -> dict:
    """Tra đơn hàng. Có mã đơn: trả 1 đơn. Chỉ có số điện thoại: trả các đơn của số đó."""
    orders = _load("orders.json")

    if order_id:
        order = next((o for o in orders if o["order_id"] == order_id), None)
        if order is None:
            return _error(
                f"Không tìm thấy đơn {order_id}.",
                "Đừng gọi lại với cùng mã. Hỏi khách kiểm tra lại mã đơn trong SMS/email xác nhận, "
                "hoặc tra bằng số điện thoại đặt hàng.",
            )
        if phone and order["phone"] != phone:
            return _error(
                "Số điện thoại không khớp với đơn hàng.",
                "Không tiết lộ thông tin đơn. Đề nghị khách cung cấp đúng số điện thoại đã dùng khi đặt hàng.",
            )
        return {"ok": True, "order": _order_view(order)}

    matches = [o for o in orders if o["phone"] == phone]
    if not matches:
        return _error(
            f"Không có đơn nào đặt bằng số {_mask_phone(phone)}.",
            "Đừng gọi lại với cùng số. Hỏi khách mã đơn hàng (dạng SM + 5 chữ số) hoặc số điện thoại khác đã dùng.",
        )
    matches.sort(key=lambda o: o["created_at"], reverse=True)
    return {"ok": True, "count": len(matches), "orders": [_order_view(o) for o in matches]}


# ------------------------------------------------------------- check_inventory


class CheckInventoryArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product: str = Field(min_length=2, description="Tên sản phẩm, vd 'iPhone 15', 'Galaxy S24', 'sạc 25W'")
    color: str | None = Field(default=None, description="Màu khách hỏi, vd 'đen', 'xanh'")
    storage: str | None = Field(default=None, description="Dung lượng, vd '128GB', '256GB'")


def _tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", _fold(text)) if t]


def check_inventory(product: str, color: str | None = None, storage: str | None = None) -> dict:
    """Tra tồn kho theo tên sản phẩm; lọc thêm theo màu và dung lượng nếu có."""
    items = _load("inventory.json")
    wanted = [t for t in _tokens(product) if t not in {"dien", "thoai", "may"}]

    def name_matches(item: dict) -> bool:
        haystack = set(_tokens(f'{item["name"]} {item["brand"]} {item["sku"]}'))
        return all(t in haystack for t in wanted)

    candidates = [i for i in items if name_matches(i)]
    if not candidates:
        lines = sorted({i["name"] for i in items})
        return _error(
            f"Shop không bán sản phẩm khớp '{product}'.",
            "Đừng gọi lại với cùng tên. Báo khách shop chưa kinh doanh mẫu này và gợi ý các dòng đang bán: "
            + ", ".join(lines),
        )

    filtered = candidates
    notes = []
    if storage:
        want = _fold(storage).replace(" ", "")
        filtered = [i for i in filtered if i["storage"] and _fold(i["storage"]) == want]
        if not filtered:
            notes.append(f"Không có bản {storage}; các bản đang bán được liệt kê bên dưới.")
    if color and filtered:
        by_color = [i for i in filtered if _fold(color) in _fold(i["color"])]
        if by_color:
            filtered = by_color
        else:
            notes.append(f"Không có màu '{color}'; các màu đang bán được liệt kê bên dưới.")
    if not filtered:
        filtered = candidates

    result = []
    for i in filtered[:6]:
        total = sum(i["stock"].values())
        row = {
            "sku": i["sku"],
            "name": " ".join(x for x in (i["name"], i["storage"], i["color"]) if x),
            "price_vnd": i["price"],
            "in_stock": total > 0,
            "stock_by_location": {k: v for k, v in i["stock"].items() if v > 0},
        }
        if total == 0 and i.get("restock_date"):
            row["restock_date"] = i["restock_date"]
        result.append(row)
    out: dict[str, Any] = {"ok": True, "items": result}
    if notes:
        out["note"] = " ".join(notes)
    return out


# ------------------------------------------------------- registry + execution

TOOLS: dict[str, tuple[Callable[..., dict], type[BaseModel], str]] = {
    "lookup_order": (
        lookup_order,
        LookupOrderArgs,
        "Tra cứu đơn hàng của Sao Mai Mobile theo mã đơn (SM + 5 chữ số) và/hoặc số điện thoại đặt hàng. "
        "Trả về trạng thái, sản phẩm, đơn vị vận chuyển, ngày giao dự kiến. Chỉ đọc.",
    ),
    "check_inventory": (
        check_inventory,
        CheckInventoryArgs,
        "Tra tồn kho và giá một sản phẩm (điện thoại hoặc phụ kiện) theo tên, có thể lọc theo màu và dung lượng. "
        "Trả về số lượng còn ở từng cửa hàng và ngày về hàng nếu hết. Chỉ đọc.",
    ),
}


def _clean_schema(model: type[BaseModel]) -> dict:
    schema = model.model_json_schema()
    schema.pop("title", None)
    for prop in schema.get("properties", {}).values():
        prop.pop("title", None)
    return schema


# Định dạng tool theo chuẩn OpenAI function calling.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {"name": name, "description": desc, "parameters": _clean_schema(args_model)},
    }
    for name, (_, args_model, desc) in TOOLS.items()
]


def execute_tool(name: str, raw_args: str | dict | None) -> dict:
    """Harness thực thi một tool call. Không bao giờ raise: lỗi được trả về như observation."""
    if name not in TOOLS:  # Ảo giác tool: gọi tool không tồn tại
        return _error(f"Tool '{name}' không tồn tại.", f"Chỉ được dùng: {', '.join(TOOLS)}.")
    fn, args_model, _ = TOOLS[name]
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
        validated = args_model.model_validate(args)
    except (json.JSONDecodeError, ValidationError, ValueError) as err:
        return _error(
            f"Tham số không hợp lệ cho {name}: {err}",
            "Sửa tham số theo đúng schema của tool; nếu thiếu thông tin thì hỏi lại khách thay vì đoán.",
        )
    return fn(**validated.model_dump())
