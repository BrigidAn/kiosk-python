from nicegui import ui
import json
import os

PRODUCT_FILE = 'products.json'
ADMIN_PIN = '1234'

is_admin = False
cart = {}
products = []

# ------------------ DATA ------------------
def load_products():
    if not os.path.exists(PRODUCT_FILE):
        default_products = [
            {'id': 1, 'name': 'Burger', 'price': 45.00, 'description': 'Beef burger with cheese'},
            {'id': 2, 'name': 'Fries', 'price': 25.00, 'description': 'Crispy golden fries'},
            {'id': 3, 'name': 'Cola', 'price': 18.00, 'description': '500ml cold drink'},
        ]
        with open(PRODUCT_FILE, 'w') as f:
            json.dump(default_products, f, indent=2)
        return default_products
    with open(PRODUCT_FILE, 'r') as f:
        return json.load(f)

def save_products():
    with open(PRODUCT_FILE, 'w') as f:
        json.dump(products, f, indent=2)

products = load_products()

# ------------------ CART ------------------
def add_to_cart(product):
    pid = product['id']
    cart.setdefault(pid, {**product, 'qty': 0})
    cart[pid]['qty'] += 1
    update_cart()

def increase_qty(pid):
    cart[pid]['qty'] += 1
    update_cart()

def decrease_qty(pid):
    cart[pid]['qty'] -= 1
    if cart[pid]['qty'] <= 0:
        del cart[pid]
    update_cart()

def update_cart():
    cart_list.clear()
    total = 0
    total_items = 0
    for item in cart.values():
        subtotal = item['price'] * item['qty']
        total += subtotal
        total_items += item['qty']
        with cart_list:
            with ui.row().classes('items-center justify-between w-full'):
                ui.label(f"{item['name']} (R {item['price']:.2f})").classes('text-gray-800')
                with ui.row().classes('items-center gap-1'):
                    ui.button('−', on_click=lambda pid=item['id']: decrease_qty(pid)).props('dense round color=red')
                    ui.label(str(item['qty'])).classes('font-semibold')
                    ui.button('+', on_click=lambda pid=item['id']: increase_qty(pid)).props('dense round color=green')
    total_label.set_text(f"Total: R {total:.2f}")
    cart_total_label.set_text(f"R {total:.2f}")
    cart_badge.set_text(str(total_items) if total_items > 0 else '')

# ------------------ ADMIN MODE ------------------
def admin_toggle(e):
    if e.value == 'Admin':
        pin_input.value = ''
        pin_error.set_text('')
        pin_dialog.open()
    else:
        disable_admin()

def enable_admin():
    global is_admin
    is_admin = True
    admin_panel.visible = True
    mode_label.set_text('Admin Mode')
    render_products()

def disable_admin():
    global is_admin
    is_admin = False
    admin_panel.visible = False
    admin_toggle_switch.value = 'User'
    mode_label.set_text('User Mode')
    render_products()

def check_pin():
    if pin_input.value == ADMIN_PIN:
        pin_dialog.close()
        enable_admin()
    else:
        pin_error.set_text('❌ Incorrect PIN')
        admin_toggle_switch.value = 'User'

# ------------------ ADMIN ACTIONS ------------------
def add_product():
    if not name_input.value or not price_input.value:
        ui.notify('Please fill in name and price', color='red')
        return
    products.append({
        'id': max([p['id'] for p in products], default=0) + 1,
        'name': name_input.value,
        'price': float(price_input.value),
        'description': desc_input.value,
    })
    save_products()
    name_input.value = ''
    price_input.value = ''
    desc_input.value = ''
    render_products()

def delete_product(pid):
    global products
    products = [p for p in products if p['id'] != pid]
    save_products()
    render_products()

# ------------------ CHECKOUT ------------------
def complete_checkout():
    cart.clear()
    update_cart()
    cart_dialog.close()
    ui.notify('✅ Order placed successfully', color='green')

# ------------------ UI ------------------
ui.page_title('Sneak Snack Kiosk')

# ---------- HEADER ----------
with ui.header().classes('bg-blue-900 text-white py-4 px-6 flex justify-between items-center shadow-lg'):
    ui.label('🛒 Sneak Snack Kiosk').classes('text-2xl font-bold tracking-wide')
    with ui.row().classes('items-center gap-4'):
        mode_label = ui.label('User Mode').classes('text-lg font-semibold')
        admin_toggle_switch = ui.toggle(
            options=['User','Admin'], value='User', on_change=admin_toggle
        ).props('color=green size=lg')
        # Cart icon with badge
        with ui.row().classes('relative'):
            cart_icon_btn = ui.button(icon='shopping_cart', on_click=lambda: cart_dialog.open()).props('flat color=white text-2xl')
            cart_badge = ui.label('').classes('bg-red-600 text-white rounded-full w-5 h-5 text-center text-xs absolute -top-1 -right-1')

# ---------- MAIN LAYOUT ----------
with ui.row().classes('w-full gap-6 p-6'):
    product_grid = ui.row().classes('w-3/4 gap-6')

    with ui.column().classes('w-1/4 bg-gray-50 p-4 rounded-xl shadow-lg'):
        ui.label('🛍 Cart').classes('text-xl font-bold mb-4')
        cart_list = ui.column().classes('gap-2')
        cart_total_label = ui.label('R 0.00').classes('text-lg font-bold mt-2')

# ---------- ADMIN PANEL ----------
admin_panel = ui.card().classes('w-full p-6 my-4 rounded-xl shadow-lg')
admin_panel.visible = False
with admin_panel:
    ui.label('⚙ Admin Panel').classes('text-xl font-bold mb-3')
    name_input = ui.input('Product Name').props('placeholder=Product name')
    price_input = ui.input('Price').props('type=number placeholder=Price')
    desc_input = ui.input('Description').props('placeholder=Description')
    ui.button('Add Product', on_click=add_product).props('color=green class=mt-3')

# ---------- PRODUCTS ----------
def render_products():
    product_grid.clear()
    for p in products:
        with product_grid:
            with ui.card().classes('w-64 p-4 rounded-xl shadow hover:shadow-lg transition-all duration-200'):
                ui.label(p['name']).classes('text-lg font-bold text-gray-800')
                ui.label(f"R {p['price']:.2f}").classes('text-gray-700 font-semibold mt-1')
                ui.label(p['description']).classes('text-gray-600 text-sm mt-2 mb-2')
                with ui.row().classes('justify-between'):
                    if is_admin:
                        ui.button('Delete', on_click=lambda pid=p['id']: delete_product(pid)).props('color=red')
                    else:
                        ui.button('Add to Cart', on_click=lambda prod=p: add_to_cart(prod)).props('color=primary')

# ---------- PIN DIALOG ----------
with ui.dialog() as pin_dialog, ui.card().classes('p-4 rounded-xl'):
    ui.label('🔐 Enter Admin PIN').classes('text-xl font-bold mb-2')
    pin_input = ui.input('PIN', password=True)
    pin_error = ui.label('').classes('text-red')
    with ui.row().classes('justify-end gap-2 mt-2'):
        ui.button('Cancel', on_click=lambda: (pin_dialog.close(), disable_admin())).props('flat')
        ui.button('Confirm', on_click=check_pin).props('color=green')

# ---------- CART DIALOG ----------
with ui.dialog() as cart_dialog, ui.card().classes('p-4 rounded-xl w-96'):
    ui.label('🛍 Your Cart').classes('text-xl font-bold mb-2')
    total_label = ui.label('Total: R 0.00').classes('text-lg font-bold mb-2')
    cart_list = ui.column().classes('gap-2 mb-4')
    with ui.row().classes('justify-end gap-2'):
        ui.button('Close', on_click=cart_dialog.close).props('flat')
        ui.button('Checkout', on_click=complete_checkout).props('color=green')

# ---------- START ----------
render_products()
update_cart()  # Initialize badge
ui.run()
