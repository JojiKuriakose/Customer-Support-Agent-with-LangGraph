from mcp_server.tools import lookup_order, issue_refund

def test_customer_isolation():
    assert lookup_order("ORD-1001", "CUST-1002")["found"] is False

def test_order_lookup():
    result=lookup_order("ORD-1001", "CUST-1001")
    assert result["found"] is True
