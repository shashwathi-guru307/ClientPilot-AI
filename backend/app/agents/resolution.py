def recommend(classification: dict, investigation: dict, policies: list) -> dict:
    cat = classification["category"]; order = investigation.get("order") or {}
    tracking = investigation.get("tracking") or {}
    sensitive = cat in ("refund_request", "payment_issue")  # financial actions always need human approval
    if cat == "order_delay" and tracking:
        text = (f"Your order {order.get('order_id')} is {tracking['status'].replace('_',' ')}. "
                f"Revised delivery date: {tracking['expected_delivery']}. We are sorry for the delay.")
        action = "notify_customer"
    elif cat == "payment_issue":
        text = "We verified the payment status on your order. If money was debited without confirmation, it auto-reverses in 3-5 business days per policy. A refund request has been prepared for human approval."
        action = "prepare_refund"
    elif cat == "refund_request":
        text = "Your refund request is recorded. Refunds go to the original payment method in 5-7 business days after human approval, per policy."
        action = "prepare_refund"
    elif cat == "product_damage":
        text = "We are sorry the product arrived damaged. A free replacement pickup can be scheduled within 2 business days per policy."
        action = "schedule_replacement"
    elif cat == "account_access":
        text = "Please reset your password from the registered email. We will never ask for your password or OTP."
        action = "notify_customer"
    else:
        text = "Thanks for reaching out. A support specialist will review your issue and update you shortly."
        action = "notify_customer"
    confidence = round(min(0.95, classification["confidence"] + (0.1 if policies else 0)), 2)
    return {"resolution": text, "recommended_action": action, "confidence": confidence,
            "requires_approval": bool(sensitive), "escalate": confidence < 0.6 or not investigation["customer_found"],
            "policy_sources": [p["source"] for p in policies],
            "reason": f"Category={cat}; order_status={order.get('delivery_status','unknown')}; policies matched={len(policies)}"}
