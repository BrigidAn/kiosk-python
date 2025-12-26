import tkinter as tk
from tkinter import messagebox
import json
import os

PRODUCT_FILE = "products.json"
cart = {}

def load_products():
    if not os.path.exists(PRODUCT_FILE):
        return []
    with open(PRODUCT_FILE, "r") as f:
        return json.load(f)

products = load_products()

def add_to_cart(product):
    pid = product["id"]
    if pid in cart:
        cart[pid]["qty"] += 1
    else:
        cart[pid] = {
            "name": product["name"],
            "price": product["price"],
            "qty": 1
        }
    update_cart_display()


def update_cart_display():
    cart_list.delete(0, tk.END)
    total = 0

    for item in cart.values():
        line_total = item["price"] * item["qty"]
        total += line_total
        cart_list.insert(
            tk.END,
            f'{item["name"]} x{item["qty"]}  —  R{line_total:.2f}'
        )

    total_label.config(text=f"Total: R {total:.2f}")


def checkout():
    if not cart:
        messagebox.showinfo("Checkout", "Your cart is empty")
        return

    messagebox.showinfo("Checkout", "Payment successful!\nThank you 😊")
    cart.clear()
    update_cart_display()

# ================= UI =================
root = tk.Tk()
root.title("Self-Service Kiosk")
root.geometry("1000x650")
root.configure(bg="#f4f6f8")

# ---------- HEADER ----------
header = tk.Label(
    root,
    text="🛒 Self-Service Kiosk",
    font=("Segoe UI", 26, "bold"),
    bg="#2c3e50",
    fg="white",
    pady=20
)
header.pack(fill="x")

# ---------- MAIN LAYOUT ----------
main = tk.Frame(root, bg="#f4f6f8")
main.pack(fill="both", expand=True)

products_frame = tk.Frame(main, bg="#f4f6f8")
products_frame.pack(side="left", fill="both", expand=True, padx=10)

cart_frame = tk.Frame(main, bg="#ecf0f1", width=300)
cart_frame.pack(side="right", fill="y")

# ---------- PRODUCTS ----------
canvas = tk.Canvas(products_frame, bg="#f4f6f8", highlightthickness=0)
scrollbar = tk.Scrollbar(products_frame, orient="vertical", command=canvas.yview)
product_container = tk.Frame(canvas, bg="#f4f6f8")

product_container.bind(
    "<Configure>",
    lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
)

canvas.create_window((0, 0), window=product_container, anchor="nw")
canvas.configure(yscrollcommand=scrollbar.set)

canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

COLUMNS = 3  
row = 0
col = 0

for p in products:
    card = tk.Frame(
        product_container,
        bg="white",
        padx=15,
        pady=15,
        bd=1,
        relief="solid",
        width= 260,
        height = 180
    )
    card.grid(row=row, column=col, padx=15, pady=15, sticky="n")
    card.grid_propagate(False)

    tk.Label(
        card,
        text=p["name"],
        font=("Segoe UI", 16, "bold"),
        bg="white"
    ).pack(anchor="w")

    tk.Label(
        card,
        text=f'R {p["price"]:.2f}',
        font=("Segoe UI", 13),
        bg="white",
        fg="#2c3e50"
    ).pack(anchor="w", pady=(4,0))

    tk.Label(
        card,
        text=p["description"],
        font=("Segoe UI", 11),
        bg="white",
        fg="#555",
        wraplength=600,
        justify="left"
    ).pack(anchor="w", pady=8)

    tk.Button(
        card,
        text="Add to Cart",
        bg="#2980b9",
        fg="white",
        font=("Segoe UI", 12, "bold"),
        padx=15,
        pady=6,
        command=lambda prod=p: add_to_cart(prod)
    ).pack(anchor="e", pady=5)

    col += 1
    if col >= COLUMNS:
        col = 0
        row += 1

tk.Label(
    cart_frame,
    text="Your Cart",
    font=("Segoe UI", 18, "bold"),
    bg="#ecf0f1"
).pack(pady=15)

cart_list = tk.Listbox(cart_frame, font=("Segoe UI", 11), height=15)
cart_list.pack(fill="both", padx=15, pady=5)

total_label = tk.Label(
    cart_frame,
    text="Total: R 0.00",
    font=("Segoe UI", 14, "bold"),
    bg="#ecf0f1"
)
total_label.pack(pady=10)

tk.Button(
    cart_frame,
    text="Checkout",
    bg="#27ae60",
    fg="white",
    font=("Segoe UI", 14, "bold"),
    padx=20,
    pady=10,
    command=checkout
).pack(pady=15)

root.mainloop()
