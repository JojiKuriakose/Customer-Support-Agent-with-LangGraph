"""Order/refund business rules used by MCP tools and unit tests."""
from pathlib import Path
import json

DATA = Path("data/orders.json")

def _orders():
    return json.loads(DATA.read_text())

async def lookup_order(order_id: str, customer_id: str) -> dict:
    order = _orders().get(order_id)
    if not order or order["customer_id"] != customer_id:
        return {"found": False, "message": "Order not found for this customer."}
    return {
        "found": True, "order_id": order_id, "status": order["status"],
        "items": order["items"], "eligible_refund": order["eligible_refund"],
        "message": f"Order {order_id}: {order['status']}. Items: {', '.join(order['items'])}.",
    }

async def issue_refund(order_id: str, customer_id: str, amount: float) -> dict:
    orders = _orders()
    order = orders.get(order_id)
    if not order or order["customer_id"] != customer_id:
        return {"success": False, "message": "Order not found for this customer."}
    if order.get("refunded"):
        return {"success": False, "message": "This order has already been refunded."}
    if round(float(amount), 2) != round(float(order["eligible_refund"]), 2) or amount <= 0:
        return {"success": False, "message": "Refund amount failed server-side validation."}
    order["refunded"] = True
    DATA.write_text(json.dumps(orders, indent=2))
    return {"success": True, "message": f"Refund of ${amount:.2f} was issued for {order_id}."}
