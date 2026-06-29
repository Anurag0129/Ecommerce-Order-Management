from crud import (
    add_customer,
    add_product,
    view_all_products,
    view_all_customers,
    place_order,
    view_order_details,
    view_customer_orders,
    update_order_status
)


def get_order_items_input():
    """
    Collects product_id and quantity pairs from the user for a new order.
    """
    items = []
    print("\nEnter order items (type 'done' when finished):")
    while True:
        product_id_input = input("Product ID (or 'done'): ").strip()
        if product_id_input.lower() == "done":
            break
        try:
            product_id = int(product_id_input)
            quantity = int(input("Quantity: ").strip())
            items.append((product_id, quantity))
        except ValueError:
            print("Invalid input. Please enter numeric values.")
    return items


def main():
    while True:
        print("\n===== E-Commerce Order Management =====")
        print("1. Add Customer")
        print("2. Add Product")
        print("3. View All Products")
        print("4. View All Customers")
        print("5. Place Order")
        print("6. View Order Details")
        print("7. View Customer's Orders")
        print("8. Update Order Status")
        print("9. Exit")

        choice = input("Enter your choice (1-9): ").strip()

        if choice == "1":
            name = input("Customer name: ").strip()
            email = input("Customer email: ").strip()
            phone = input("Customer phone: ").strip()
            add_customer(name, email, phone)

        elif choice == "2":
            name = input("Product name: ").strip()
            try:
                price = float(input("Price: ").strip())
                stock = int(input("Stock quantity: ").strip())
                add_product(name, price, stock)
            except ValueError:
                print("Invalid price or stock value.")

        elif choice == "3":
            view_all_products()

        elif choice == "4":
            view_all_customers()

        elif choice == "5":
            try:
                customer_id = int(input("Customer ID: ").strip())
                items = get_order_items_input()
                if items:
                    place_order(customer_id, items)
                else:
                    print("No items entered. Order cancelled.")
            except ValueError:
                print("Invalid customer ID.")

        elif choice == "6":
            try:
                order_id = int(input("Order ID: ").strip())
                view_order_details(order_id)
            except ValueError:
                print("Invalid order ID.")

        elif choice == "7":
            try:
                customer_id = int(input("Customer ID: ").strip())
                view_customer_orders(customer_id)
            except ValueError:
                print("Invalid customer ID.")

        elif choice == "8":
            try:
                order_id = int(input("Order ID: ").strip())
                new_status = input("New status (shipped/delivered/cancelled): ").strip().lower()
                update_order_status(order_id, new_status)
            except ValueError:
                print("Invalid order ID.")

        elif choice == "9":
            print("Goodbye!")
            break

        else:
            print("Invalid choice. Please enter a number between 1 and 9.")


if __name__ == "__main__":
    main()