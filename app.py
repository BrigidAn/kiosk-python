import os
from flask import Flask, render_template, redirect, url_for, request, session, flash
from functools import wraps
import pyodbc
from werkzeug.utils import secure_filename
from math import ceil

# ---------------- CONFIG ----------------
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.secret_key = 'coffee-secret-key'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# ---------------- DB CONNECTION ----------------
CONNECTION_STRING = (
    "Driver={ODBC Driver 17 for SQL Server};"
    "Server=.;"
    "Database=SneakSnackDB;"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

def get_connection():
    return pyodbc.connect(CONNECTION_STRING)

# ---------------- HELPERS ----------------
def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get('user_level') != 'superUser':
            flash("Access denied")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def row_to_dict(row):
    """Convert pyodbc Row to lowercase dict for Jinja-safe access."""
    return {column[0].lower(): getattr(row, column[0]) for column in row.cursor_description}

# ---------------- PRODUCT FUNCTIONS ----------------
def get_products(page=1, per_page=5):
    conn = get_connection()
    cursor = conn.cursor()
    offset = (page - 1) * per_page
    cursor.execute(f"""
        SELECT Id, Name, Price, Description, Stock, ImageUrl 
        FROM Products
        ORDER BY Id DESC
        OFFSET {offset} ROWS
        FETCH NEXT {per_page} ROWS ONLY
    """)
    products = [row_to_dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT COUNT(*) FROM Products")
    total = cursor.fetchone()[0]
    conn.close()
    return products, total

def add_product(name, price, description, stock, image_url):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO Products (Name, Price, Description, Stock, ImageUrl) VALUES (?, ?, ?, ?, ?)",
        (name, price, description, stock, image_url)
    )
    conn.commit()
    conn.close()

def update_stock(product_id, qty_sold):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Products SET Stock = Stock - ? WHERE Id = ?", (qty_sold, product_id))
    conn.commit()
    conn.close()

def record_sale(product_id, qty, total_price):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO Sales (product_id, quantity, total_price) VALUES (?,?,?)",
        (product_id, qty, total_price)
    )
    conn.commit()
    conn.close()

def products_sold_report():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT P.Name, SUM(S.Quantity) as total_sold
        FROM Sales S
        JOIN Products P ON S.product_id = P.Id
        GROUP BY P.Name
    """)
    report = [{'name': row.Name, 'total_sold': row.total_sold} for row in cursor.fetchall()]
    conn.close()
    return report

def total_stock_report():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Name, Stock FROM Products")
    report = [{'name': row.Name, 'stock': row.Stock} for row in cursor.fetchall()]
    conn.close()
    return report

# ---------------- STATE ----------------
cart = {}

# ---------------- ROUTES ----------------
@app.route('/')
@app.route('/page/<int:page>')
def index(page=1):
    products, total = get_products(page)
    per_page = 5
    total_pages = ceil(total / per_page)
    total_items = sum(item['qty'] for item in cart.values())
    total_price = sum(item['qty'] * item['product']['price'] for item in cart.values())
    return render_template('index.html', products=products, cart=cart,
                           total_items=total_items, total_price=total_price,
                           page=page, total_pages=total_pages,
                           user_level=session.get('user_level', 'user'))

# ---------- CART ----------
@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Id, Name, Price, Description, Stock, ImageUrl FROM Products WHERE Id=?", product_id)
    row = cursor.fetchone()
    conn.close()
    if row:
        product = row_to_dict(row)
        if product_id in cart:
            cart[product_id]['qty'] += 1
        else:
            cart[product_id] = {'product': product, 'qty': 1}
    return redirect(url_for('index'))

@app.route('/cart')
def view_cart():
    total_items = sum(item['qty'] for item in cart.values())
    total_price = sum(item['qty'] * item['product']['price'] for item in cart.values())
    return render_template('cart.html', cart=cart, total_items=total_items, total_price=total_price)

@app.route('/increase/<int:product_id>')
def increase_qty(product_id):
    if product_id in cart:
        cart[product_id]['qty'] += 1
    return redirect(url_for('view_cart'))

@app.route('/decrease/<int:product_id>')
def decrease_qty(product_id):
    if product_id in cart:
        cart[product_id]['qty'] -= 1
        if cart[product_id]['qty'] <= 0:
            del cart[product_id]
    return redirect(url_for('view_cart'))

@app.route('/checkout')
def checkout():
    if not cart:
        flash("Your cart is empty")
        return redirect(url_for('index'))
    for item in cart.values():
        product = item['product']
        qty = item['qty']
        total_price = qty * product['price']
        record_sale(product['id'], qty, total_price)
        update_stock(product['id'], qty)
    cart.clear()
    flash("✅ Order placed successfully!")
    return redirect(url_for('index'))

# ---------------- ADMIN ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        pin = request.form['pin']
        if pin == '1234':  # replace with real DB check
            session['user_level'] = 'superUser'
            flash("Welcome Admin")
            return redirect(url_for('admin_panel'))
        else:
            flash("Invalid PIN")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session['user_level'] = 'user'
    return redirect(url_for('index'))

@app.route('/admin', methods=['GET','POST'])
@admin_required
def admin_panel():
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        description = request.form['description']
        stock = int(request.form['stock'])

        # Handle image upload
        file = request.files.get('image')
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            image_url = f"/{file_path.replace(os.sep, '/')}"
        else:
            image_url = '/static/default.png'  # default image

        add_product(name, price, description, stock, image_url)
        flash("Product added successfully")
        return redirect(url_for('admin_panel'))

    page = request.args.get('page', 1, type=int)
    products, total = get_products(page)
    per_page = 5
    total_pages = ceil(total / per_page)
    sold_report = products_sold_report()
    stock_report = total_stock_report()
    return render_template('admin.html', products=products,
                           sold_report=sold_report, stock_report=stock_report,
                           page=page, total_pages=total_pages)

@app.route('/admin/reports')
@admin_required
def admin_reports():
    sold_report = products_sold_report()
    stock_report_data = total_stock_report()
    return render_template('reports.html', monthly_sales=sold_report, stock=stock_report_data)

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)
