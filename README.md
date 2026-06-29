# E-Commerce Order Management System

A command-line order management system built with Python and PostgreSQL, modeling a real-world e-commerce backend: customers, products, orders, and order line items with proper relational integrity.

## Features

- **Customer & Product Management** — add and view customers and products
- **Order Placement** — place multi-item orders with real-time stock validation, all wrapped in a database transaction (an order either fully succeeds or fully rolls back)
- **Stock Deduction & Restoration** — stock is deducted on order placement and automatically restored if an order is cancelled
- **Order Status Workflow** — enforced as a state machine: `pending → shipped → delivered`, with `cancelled` only allowed from `pending`
- **Reporting** — top-selling products, total revenue (delivered orders only), customers with the most orders

## Tech Stack

- Python 3
- PostgreSQL
- `psycopg2` (raw SQL, no ORM)
- `python-dotenv` for environment-based configuration

## Database Schema

customers ──< orders ──< order_items >── products

- `customers` → `orders`: one customer, many orders
- `orders` → `order_items`: one order, many line items
- `products` → `order_items`: one product, many line item references

`order_items` snapshots `price_at_order` so historical orders remain accurate even if product prices change later.

## Setup

1. Clone the repo and create a virtual environment:

python -m venv venv

.\venv\Scripts\Activate

pip install -r requirements.txt

2. Create a PostgreSQL database:
```sql
   CREATE DATABASE ecommerce_db;
```

3. Copy `.env.example` to `.env` and fill in your PostgreSQL credentials.

4. Run the schema:

psql -U postgres -d ecommerce_db -f schema.sql

5. Run the app:

python main.py

## Project Structure

├── main.py          # CLI menu, entry point

├── crud.py          # All business logic (orders, stock, reporting)

├── database.py      # Connection handling

├── db_config.py      # Loads environment variables

├── schema.sql       # Table definitions

├── .env.example     # Template for required environment variables

└── requirements.txt # Python dependencies

## Key Design Decisions

- **Transactions for order placement and cancellation** — prevents partial orders or stock corruption if something fails mid-operation
- **`FOR UPDATE` row locking** — prevents two simultaneous orders from overselling the same stock
- **Price snapshotting** — `order_items.price_at_order` preserves the price at time of purchase
- **State machine for order status** — transitions are validated against an explicit allowed-transitions map, not scattered `if` checks