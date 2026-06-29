import psycopg2
from database import get_connection

def add_customer(name, email, phone):
    """
    Inserts a new customer into the customers table.
    Rejects duplicate emails gracefully.
    """
    if not name or not email:
        print("Name and email are required.")
        return None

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
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        print(f"A customer with email '{email}' already exists.")
        return None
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
    Validates price and stock are non-negative before hitting the DB.
    """
    if not product_name:
        print("Product name is required.")
        return None
    if price < 0:
        print("Price cannot be negative.")
        return None
    if stock_quantity < 0:
        print("Stock quantity cannot be negative.")
        return None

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
        # Step 2: Process each item
        for product_id, quantity in items:
            if quantity <= 0:
                raise ValueError(f"Quantity must be positive for product ID {product_id}.")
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
    according to VALID_TRANSITIONS. If cancelling, restocks all items.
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

        # Step 3: If cancelling, restock all items in this order first
        if new_status == "cancelled":
            cur.execute(
                "SELECT product_id, quantity FROM order_items WHERE order_id = %s;",
                (order_id,)
            )
            items = cur.fetchall()

            for product_id, quantity in items:
                cur.execute(
                    "UPDATE products SET stock_quantity = stock_quantity + %s WHERE product_id = %s;",
                    (quantity, product_id)
                )

        # Step 4: Apply the status update
        cur.execute(
            "UPDATE orders SET order_status = %s WHERE order_id = %s;",
            (new_status, order_id)
        )
        conn.commit()

        if new_status == "cancelled":
            print(f"Order {order_id} cancelled and stock restored.")
        else:
            print(f"Order {order_id} status updated: '{current_status}' -> '{new_status}'")
        return True

    except Exception as e:
        conn.rollback()
        print(f"Error updating order status: {e}")
        return False
    finally:
        cur.close()
        conn.close()

# ********* funtions for CLI menue ************


def view_all_products():
    """
    Fetches and displays all products with their stock levels.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT product_id, product_name, price, stock_quantity FROM products ORDER BY product_id;")
        products = cur.fetchall()

        if not products:
            print("No products found.")
            return

        print(f"\n{'ID':<5}{'Name':<25}{'Price':<10}{'Stock':<10}")
        print("-" * 50)
        for product_id, name, price, stock in products:
            print(f"{product_id:<5}{name:<25}{price:<10}{stock:<10}")

    except Exception as e:
        print(f"Error fetching products: {e}")
    finally:
        cur.close()
        conn.close()


def view_order_details(order_id):
    """
    Displays an order's status along with all its line items.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Get order info
        cur.execute(
            "SELECT order_id, customer_id, order_status, order_date FROM orders WHERE order_id = %s;",
            (order_id,)
        )
        order = cur.fetchone()

        if order is None:
            print(f"Order ID {order_id} not found.")
            return

        order_id, customer_id, status, order_date = order
        print(f"\nOrder ID: {order_id} | Customer ID: {customer_id} | Status: {status} | Date: {order_date}")

        # Get order items, joined with product names
        cur.execute(
            """
            SELECT p.product_name, oi.quantity, oi.price_at_order
            FROM order_items oi
            JOIN products p ON oi.product_id = p.product_id
            WHERE oi.order_id = %s;
            """,
            (order_id,)
        )
        items = cur.fetchall()

        print(f"\n{'Product':<25}{'Qty':<8}{'Price':<10}{'Subtotal':<10}")
        print("-" * 53)
        total = 0
        for name, qty, price in items:
            subtotal = qty * price
            total += subtotal
            print(f"{name:<25}{qty:<8}{price:<10}{subtotal:<10}")
        print("-" * 53)
        print(f"{'Total:':<43}{total}")

    except Exception as e:
        print(f"Error fetching order details: {e}")
    finally:
        cur.close()
        conn.close()

    
def view_all_customers():
    """
    Fetches and displays all customers with their IDs.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT customer_id, name, email, phone FROM customers ORDER BY customer_id;")
        customers = cur.fetchall()

        if not customers:
            print("No customers found.")
            return

        print(f"\n{'ID':<5}{'Name':<25}{'Email':<30}{'Phone':<15}")
        print("-" * 75)
        for customer_id, name, email, phone in customers:
            print(f"{customer_id:<5}{name:<25}{email:<30}{phone:<15}")

    except Exception as e:
        print(f"Error fetching customers: {e}")
    finally:
        cur.close()
        conn.close()


def view_customer_orders(customer_id):
    """
    Displays all orders placed by a specific customer, with their status.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT name FROM customers WHERE customer_id = %s;",
            (customer_id,)
        )
        customer = cur.fetchone()

        if customer is None:
            print(f"Customer ID {customer_id} not found.")
            return

        print(f"\nOrders for {customer[0]} (Customer ID: {customer_id}):")

        cur.execute(
            """
            SELECT order_id, order_status, order_date
            FROM orders
            WHERE customer_id = %s
            ORDER BY order_date DESC;
            """,
            (customer_id,)
        )
        orders = cur.fetchall()

        if not orders:
            print("No orders found for this customer.")
            return

        print(f"\n{'Order ID':<10}{'Status':<15}{'Date':<25}")
        print("-" * 50)
        for order_id, status, order_date in orders:
            print(f"{order_id:<10}{status:<15}{str(order_date):<25}")

    except Exception as e:
        print(f"Error fetching customer orders: {e}")
    finally:
        cur.close()
        conn.close()
        

# ******** FOR REPORITING QUERIES ***********

def top_selling_products(limit=5):
    """
    Returns the top N products by total quantity sold across all orders.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT p.product_name, SUM(oi.quantity) AS total_sold
            FROM order_items oi
            JOIN products p ON oi.product_id = p.product_id
            GROUP BY p.product_name
            ORDER BY total_sold DESC
            LIMIT %s;
            """,
            (limit,)
        )
        results = cur.fetchall()

        if not results:
            print("No sales data found.")
            return

        print(f"\nTop {limit} Best-Selling Products:")
        print(f"{'Product':<25}{'Total Sold':<12}")
        print("-" * 37)
        for name, total_sold in results:
            print(f"{name:<25}{total_sold:<12}")

    except Exception as e:
        print(f"Error fetching top selling products: {e}")
    finally:
        cur.close()
        conn.close()


def total_revenue():
    """
    Calculates total revenue from delivered orders only.
    (Pending/shipped orders aren't 'earned' revenue yet; cancelled orders earn nothing.)
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT COALESCE(SUM(oi.quantity * oi.price_at_order), 0) AS revenue
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.order_status = 'delivered';
            """
        )
        revenue = cur.fetchone()[0]
        print(f"\nTotal Revenue (delivered orders only): {revenue}")
        return revenue

    except Exception as e:
        print(f"Error calculating revenue: {e}")
        return None
    finally:
        cur.close()
        conn.close()


def customers_with_most_orders(limit=5):
    """
    Returns the customers who have placed the most orders.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT c.name, COUNT(o.order_id) AS order_count
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.name
            ORDER BY order_count DESC
            LIMIT %s;
            """,
            (limit,)
        )
        results = cur.fetchall()

        if not results:
            print("No order data found.")
            return

        print(f"\nTop {limit} Customers by Order Count:")
        print(f"{'Customer':<25}{'Orders':<10}")
        print("-" * 35)
        for name, count in results:
            print(f"{name:<25}{count:<10}")

    except Exception as e:
        print(f"Error fetching customer order counts: {e}")
    finally:
        cur.close()
        conn.close()