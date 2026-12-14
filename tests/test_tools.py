"""Kiểm tra 2 tool tra cứu trên dữ liệu giả, không cần API key."""

from helpdesk.tools import TOOL_SCHEMAS, check_inventory, execute_tool, lookup_order


def test_lookup_order_by_id():
    r = lookup_order(order_id="SM10234")
    assert r["ok"] and r["order"]["status"] == "shipping"
    assert "0912345678" not in str(r)  # số điện thoại bị che


def test_lookup_order_by_phone_returns_newest_first():
    r = lookup_order(phone="0909123456")
    assert r["ok"] and r["count"] == 2
    assert r["orders"][0]["order_id"] == "SM10242"


def test_lookup_order_not_found_has_hint():
    r = lookup_order(order_id="SM99999")
    assert not r["ok"] and "hint" in r


def test_lookup_order_phone_mismatch_hides_order():
    r = lookup_order(order_id="SM10234", phone="0909123456")
    assert not r["ok"] and "order" not in r


def test_check_inventory_filters_color_and_storage():
    r = check_inventory("iPhone 15", color="đen", storage="128GB")
    assert r["ok"] and [i["sku"] for i in r["items"]] == ["IP15-128-BLK"]
    assert r["items"][0]["in_stock"]


def test_check_inventory_out_of_stock_has_restock_date():
    r = check_inventory("galaxy s24", color="den")
    assert r["items"][0]["in_stock"] is False
    assert r["items"][0]["restock_date"] == "2026-12-18"


def test_check_inventory_unknown_product():
    r = check_inventory("Nokia 3310")
    assert not r["ok"] and "iPhone 15" in r["hint"]


def test_execute_tool_rejects_unknown_tool_and_bad_args():
    assert not execute_tool("refund_order", "{}")["ok"]
    assert not execute_tool("lookup_order", "{}")["ok"]                         # thiếu cả 2 tham số
    assert not execute_tool("lookup_order", '{"order_id": "DH1"}')["ok"]        # sai định dạng
    assert execute_tool("lookup_order", '{"order_id": "sm10231"}')["ok"]       # chuẩn hoá chữ thường


def test_tool_schemas_are_openai_format():
    names = {t["function"]["name"] for t in TOOL_SCHEMAS}
    assert names == {"lookup_order", "check_inventory"}
    assert all(t["type"] == "function" for t in TOOL_SCHEMAS)
