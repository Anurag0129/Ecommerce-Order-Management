from crud import update_order_status, view_all_products

print("Stock before cancellation:")
view_all_products()

# Cancel order 4 (the one we just placed, still pending)
update_order_status(order_id=4, new_status="cancelled")

print("\nStock after cancellation (USB-C Cable should be back to 100):")
view_all_products()