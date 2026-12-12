from app.guardrails.rails import check_input, check_output

def test_off_topic_blocked():
    assert check_input("Write my essay about politics")[0] is False

def test_safe_order_question_passes():
    assert check_input("Where is order ORD-1001?")[0] is True

def test_unverified_refund_claim_blocked():
    ok, _ = check_output("Your refund has been issued")
    assert not ok
