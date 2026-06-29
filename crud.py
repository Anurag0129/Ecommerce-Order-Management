from database import get_connection


def add_customer(name, email, phone):
    """
    Inserts a new customer into the customers table.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO customers (name, email, phone) VALUES (%s, %s, %s) RETURNING customer_id;",
            (name, email, phone)
        )
        customer_id = cur.fetchone()[0]
        conn.commit()
        print(f"Customer added with ID: {customer_id}")
        return customer_id
    except Exception as e:
        conn.rollback()
        print(f"Error adding customer: {e}")
        return None
    finally:
        cur.close()
        conn.close()


def add_product(product_name, price, stock_quantity):
    """
    Inserts a new product into the products table.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO products (product_name, price, stock_quantity) VALUES (%s, %s, %s) RETURNING product_id;",
            (product_name, price, stock_quantity)
        )
        product_id = cur.fetchone()[0]
        conn.commit()
        print(f"Product added with ID: {product_id}")
        return product_id
    except Exception as e:
        conn.rollback()
        print(f"Error adding product: {e}")
        return None
    finally:
        cur.close()
        conn.close()




def place_order(customer_id, items):
    """
    Places an order for a customer.
    items: list of tuples like [(product_id, quantity), (product_id, quantity), ...]

    Steps:
    1. Create the order (status = pending)
    2. For each item: check stock, insert order_item, deduct stock
    3. Commit only if everything succeeds; rollback if anything fails
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Step 1: Create the order
        cur.execute(
            "INSERT INTO orders (customer_id) VALUES (%s) RETURNING order_id;",
            (customer_id,)
        )
        order_id = cur.fetchone()[0]

        # Step 2: Process each item
        for product_id, quantity in items:
            # Lock the product row and check current stock
            cur.execute(
                "SELECT price, stock_quantity FROM products WHERE product_id = %s FOR UPDATE;",
                (product_id,)
            )
            result = cur.fetchone()

            if result is None:
                raise ValueError(f"Product ID {product_id} does not exist.")

            price, stock_quantity = result

            if stock_quantity < quantity:
                raise ValueError(
                    f"Insufficient stock for product ID {product_id}. "
                    f"Available: {stock_quantity}, Requested: {quantity}"
                )

            # Insert order_item, snapshotting current price
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price_at_order) "
                "VALUES (%s, %s, %s, %s);",
                (order_id, product_id, quantity, price)
            )

            # Deduct stock
            cur.execute(
                "UPDATE products SET stock_quantity = stock_quantity - %s WHERE product_id = %s;",
                (quantity, product_id)
            )

        # Step 3: Everything succeeded — commit the whole transaction
        conn.commit()
        print(f"Order placed successfully! Order ID: {order_id}")
        return order_id

    except Exception as e:
        conn.rollback()
        print(f"Order failed, rolled back: {e}")
        return None
    finally:
        cur.close()
        conn.close()


# Defines which status can move to which other statuses
VALID_TRANSITIONS = {
    "pending": ["shipped", "cancelled"],
    "shipped": ["delivered"],
    "delivered": [],
    "cancelled": []
}


def update_order_status(order_id, new_status):
    """
    Updates an order's status, but only if the transition is valid
    according to VALID_TRANSITIONS.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Step 1: Get current status
        cur.execute("SELECT order_status FROM orders WHERE order_id = %s;", (order_id,))
        result = cur.fetchone()

        if result is None:
            print(f"Order ID {order_id} does not exist.")
            return False

        current_status = result[0]

        # Step 2: Validate the transition
        if new_status not in VALID_TRANSITIONS.get(current_status, []):
            print(
                f"Invalid transition: '{current_status}' -> '{new_status}'. "
                f"Allowed from '{current_status}': {VALID_TRANSITIONS.get(current_status, [])}"
            )
            return False

        # Step 3: Apply the update
        cur.execute(
            "UPDATE orders SET order_status = %s WHERE order_id = %s;",
            (new_status, order_id)
        )
        conn.commit()
        print(f"Order {order_id} status updated: '{current_status}' -> '{new_status}'")
        return True

    except Exception as e:
        conn.rollback()
        print(f"Error updating order status: {e}")
        return False
    finally:
        cur.close()
        conn.close()