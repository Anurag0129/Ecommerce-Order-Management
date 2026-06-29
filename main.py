from crud import add_customer, add_product, place_order

# Should fail gracefully - duplicate email
add_customer("Test User", "anu@example.com", "1234567890")

# Should fail gracefully - negative price
add_product("Broken Product", -10, 5)

# Should fail gracefully - negative quantity
place_order(customer_id=1, items=[(1, -2)])