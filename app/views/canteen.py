"""Canteen pre-order: skip the lunch queue."""
import streamlit as st

from core import canteen, ui

ui.setup()
ui.hero("Campus Dining · Pre-order", "Order ahead from the central cafeteria, pick a pickup slot and skip the lunch queue.", eyebrow="Student services")

cart = st.session_state.setdefault("cart", {})


def add(item_id):
    cart[item_id] = cart.get(item_id, 0) + 1


def remove(item_id):
    cart[item_id] = cart.get(item_id, 0) - 1
    if cart[item_id] <= 0:
        cart.pop(item_id)


order_tab, track_tab = st.tabs(["🛒 Order food", "📦 Track my order"])

with order_tab:
    menu_col, cart_col = st.columns([2.4, 1.2], gap="large")

    with menu_col:
        category = st.pills("Category", ["All", "Meals", "Snacks", "Drinks"], default="All",
                            label_visibility="collapsed")
        items = [m for m in canteen.MENU if category in (None, "All") or m["cat"] == category]
        for start in range(0, len(items), 3):
            cols = st.columns(3)
            for col, m in zip(cols, items[start:start + 3]):
                with col.container(border=True):
                    veg = '<span class="veg v"></span>Veg' if m["veg"] else '<span class="veg n"></span>Non-veg'
                    st.markdown(
                        f'<div class="food">{m["emoji"]}</div><b>{ui.esc(m["name"])}</b><br>'
                        f'<span class="muted">{veg} · {ui.esc(m["desc"])}</span><br>'
                        f'<span class="price">₹{m["price"]}</span>',
                        unsafe_allow_html=True)
                    qty = cart.get(m["id"], 0)
                    label = f"Add more ({qty} in cart)" if qty else "Add to cart"
                    st.button(label, key=f"add_{m['id']}", on_click=add, args=(m["id"],),
                              use_container_width=True)

    with cart_col:
        with st.container(border=True):
            st.markdown("#### 🧾 Your order")
            if not cart:
                st.caption("Your cart is empty. Add something tasty from the menu.")
            for item_id, qty in list(cart.items()):
                m = canteen.MENU_BY_ID[item_id]
                a, b, c, d = st.columns([3, 1, 1, 1.3], vertical_alignment="center")
                a.markdown(f"{m['emoji']} {m['name']}")
                b.button("−", key=f"dec_{item_id}", on_click=remove, args=(item_id,))
                c.button("+", key=f"inc_{item_id}", on_click=add, args=(item_id,))
                d.markdown(f"**₹{m['price'] * qty}**<br><span class='muted'>×{qty}</span>",
                           unsafe_allow_html=True)
            if cart:
                st.divider()
                st.markdown(f"**Total: ₹{canteen.cart_total(cart)}**")
                with st.form("checkout", border=False):
                    name = st.text_input("Your name")
                    roll = st.text_input("Roll number (optional)")
                    slot = st.selectbox("Pickup time", canteen.PICKUP_SLOTS)
                    place = st.form_submit_button("Place order · pay at counter", type="primary",
                                                  use_container_width=True)
                if place:
                    if not name.strip():
                        st.warning("Please enter your name so the counter can call you.")
                    else:
                        oid = canteen.place_order(name, roll, cart, slot)
                        st.session_state["last_order"] = oid
                        st.session_state["cart"] = {}
                        st.toast(f"Order #{oid} placed!", icon="✅")
                        st.rerun()

        if st.session_state.get("last_order"):
            with st.container(border=True):
                st.markdown("Your last order")
                st.markdown(f'<div class="order-id">#{st.session_state["last_order"]}</div>',
                            unsafe_allow_html=True)
                st.caption("Show this number at the counter. Track it in the next tab.")

with track_tab:
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        oid = st.number_input("Order number", min_value=1, step=1,
                              value=int(st.session_state.get("last_order") or 1))
        if st.button("Check status", type="primary", use_container_width=True) or st.session_state.get("last_order"):
            order = canteen.get_order(int(oid))
            if not order:
                st.info("No order with that number yet.")
            else:
                with st.container(border=True):
                    st.markdown(f"**Order #{order['id']}** for {ui.esc(order['student'])} · "
                                f"pickup {order['pickup_slot']}")
                    ui.status_steps(order["status"], canteen.STATUSES)
                    st.caption(", ".join(f"{i['qty']}× {i['name']}" for i in order["items"])
                               + f" · ₹{order['total']}")
                    if order["status"] == "Ready":
                        st.success("Your food is ready, head to the counter! 🎉")
                st.button("🔄 Refresh status")

ui.footer()
