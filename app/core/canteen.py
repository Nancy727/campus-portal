"""Canteen menu and pre-orders."""
import json

from . import db, metrics

MENU = [
    {"id": 1, "name": "Masala Dosa", "emoji": "🥞", "price": 50, "veg": True, "cat": "Meals",
     "desc": "Crispy dosa, potato masala, sambar & chutney"},
    {"id": 2, "name": "Veg Thali", "emoji": "🍛", "price": 80, "veg": True, "cat": "Meals",
     "desc": "Rice, 2 roti, dal, sabzi, salad"},
    {"id": 3, "name": "Chicken Biryani", "emoji": "🍗", "price": 120, "veg": False, "cat": "Meals",
     "desc": "Dum biryani with raita"},
    {"id": 4, "name": "Chole Bhature", "emoji": "🫓", "price": 70, "veg": True, "cat": "Meals",
     "desc": "Two bhature with spicy chole"},
    {"id": 5, "name": "Samosa (2 pcs)", "emoji": "🥟", "price": 20, "veg": True, "cat": "Snacks",
     "desc": "With green & tamarind chutney"},
    {"id": 6, "name": "Veg Sandwich", "emoji": "🥪", "price": 40, "veg": True, "cat": "Snacks",
     "desc": "Grilled, with cheese"},
    {"id": 7, "name": "Maggi", "emoji": "🍜", "price": 35, "veg": True, "cat": "Snacks",
     "desc": "Classic masala Maggi"},
    {"id": 8, "name": "Masala Chai", "emoji": "☕", "price": 15, "veg": True, "cat": "Drinks",
     "desc": "Kadak chai, freshly brewed"},
    {"id": 9, "name": "Cold Coffee", "emoji": "🧋", "price": 50, "veg": True, "cat": "Drinks",
     "desc": "Thick, with ice cream"},
    {"id": 10, "name": "Fresh Lime Soda", "emoji": "🍋", "price": 30, "veg": True, "cat": "Drinks",
     "desc": "Sweet, salted or mixed"},
]
MENU_BY_ID = {m["id"]: m for m in MENU}
STATUSES = ["Placed", "Preparing", "Ready", "Picked up"]
PICKUP_SLOTS = ["12:30 PM", "12:45 PM", "1:00 PM", "1:15 PM", "1:30 PM", "1:45 PM", "4:00 PM"]


def cart_total(cart):
    return sum(MENU_BY_ID[i]["price"] * q for i, q in cart.items())


def place_order(student, roll_no, cart, slot):
    items = [{"id": i, "name": MENU_BY_ID[i]["name"], "qty": q, "price": MENU_BY_ID[i]["price"]}
             for i, q in cart.items() if q > 0]
    total = cart_total(cart)
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO orders(student, roll_no, items, total, pickup_slot) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (student.strip(), roll_no.strip(), json.dumps(items), total, slot))
        order_id = cur.fetchone()["id"]
    metrics.ORDERS.inc()
    metrics.ORDER_VALUE.inc(total)
    return order_id


def get_order(order_id):
    with db.cursor() as cur:
        cur.execute("SELECT * FROM orders WHERE id=%s", (order_id,))
        return cur.fetchone()


def list_orders(statuses=None, limit=100):
    with db.cursor() as cur:
        if statuses:
            cur.execute("SELECT * FROM orders WHERE status = ANY(%s) ORDER BY id DESC LIMIT %s",
                        (list(statuses), limit))
        else:
            cur.execute("SELECT * FROM orders ORDER BY id DESC LIMIT %s", (limit,))
        return cur.fetchall()


def update_status(order_id, status):
    with db.cursor() as cur:
        cur.execute("UPDATE orders SET status=%s, updated_at=now() WHERE id=%s", (status, order_id))
    metrics.ADMIN_ACTIONS.labels("order_status").inc()


def today_summary():
    with db.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) AS orders,
                   COALESCE(SUM(total), 0) AS revenue,
                   COUNT(*) FILTER (WHERE status IN ('Placed', 'Preparing')) AS pending
            FROM orders WHERE created_at::date = now()::date""")
        return cur.fetchone()
