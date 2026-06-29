from crud import update_order_status

# Valid: pending -> shipped
update_order_status(order_id=1, new_status="shipped")

# Invalid: shipped -> pending (should be rejected)
update_order_status(order_id=1, new_status="pending")

# Valid: shipped -> delivered
update_order_status(order_id=1, new_status="delivered")

# Invalid: delivered -> shipped (should be rejected, delivered is final)
update_order_status(order_id=1, new_status="shipped")