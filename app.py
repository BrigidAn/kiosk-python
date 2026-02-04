import os
from flask import Flask, render_template, redirect, url_for, request, session, flash
from functools import wraps
import pyodbc
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from math import ceil
import cloudinary
import cloudinary.uploader
import cloudinary.api
import sys

#for PyInstaller resource path handling

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

app = Flask(
    __name__,
    template_folder=resource_path('templates'),
    static_folder=resource_path('static')
)

# ---------------- CONFIG ----------------
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.secret_key = 'coffee-secret-key'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Cloudinary configuration
cloudinary.config(
    cloud_name="dbo3ss6fc",
    api_key="753553744881121",
    api_secret = "demo",
    secure=True
)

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
        if session.get('user_level') != 'admin':
            flash("Access denied")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def row_to_dict(row):
    return {
        'id': row.Id,
        'name': row.Name,
        'price': float(row.Price),  # <--- numeric price
        'description': row.Description,
        'stock': row.Stock,
        'image_url': row.ImageUrl,
        'price_display': f"{row.Price:.2f}"  # optional for template
    }


# ---------------- PRODUCT FUNCTIONS ----------------
def get_products(page=1, per_page=6):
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

    products = []
    for row in cursor.fetchall():
        product = {
            'id': row.Id,
            'name': row.Name,
            'price': float(row.Price),
            'price_display': f"{float(row.Price):.2f}",
            'description': row.Description,
            'stock': row.Stock,
            'image_url': row.ImageUrl
        }
        products.append(product)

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

cart = {}

# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'user')  # default role is 'user'

        # Hash the password
        password_hash = generate_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor()
        # Check if email already exists
        cursor.execute("SELECT Id FROM Users WHERE Email=?", email)
        if cursor.fetchone():
            flash("Email already registered!")
            conn.close()
            return redirect(url_for('register'))

        # Insert new user
        cursor.execute(
            "INSERT INTO Users (Email, PasswordHash, Role) VALUES (?, ?, ?)",
            (email, password_hash, role)
        )
        conn.commit()
        conn.close()
        flash("✅ Registration successful! Please login.")
        return redirect(url_for('login'))

    return render_template('register.html')

# ---------------- LOGIN FIRST ----------------

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT Id, Email, PasswordHash, Role FROM Users WHERE Email=?", email)
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user.PasswordHash, password):
            session['user_id'] = user.Id
            session['user_email'] = user.Email
            session['user_level'] = user.Role
            flash(f"Welcome {user.Role}!")
            if user.Role == 'admin':
                return redirect(url_for('admin_panel'))
            return redirect(url_for('index'))
        flash("Invalid credentials")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ---------------- INDEX / SHOP ----------------
@app.route('/')
@app.route('/page/<int:page>')
def index(page=1):
    products, total = get_products(page)
    per_page = 6
    total_pages = ceil(total / per_page)
    total_items = sum(item['qty'] for item in cart.values())
    total_price = sum(item['qty'] * item['product']['price'] for item in cart.values())
    return render_template('index.html', products=products, cart=cart,
                           total_items=total_items, total_price=total_price,
                           page=page, total_pages=total_pages,
                           user_level=session.get('user_level', 'user'))

# ---------------- CART ----------------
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
    return redirect(request.referrer or url_for('cart'))


@app.route('/decrease/<int:product_id>')
def decrease_qty(product_id):
    if product_id in cart:
        cart[product_id]['qty'] -= 1
        if cart[product_id]['qty'] <= 0:
            del cart[product_id]
    return redirect(request.referrer or url_for('cart'))

@app.route('/checkout')
def checkout():
    if not cart:
        flash("Your cart is empty")
        return redirect(url_for('index'))

    user_id = session.get('user_id')
    if not user_id:
        flash("Please login to checkout")
        return redirect(url_for('login'))

    total_price = sum(
        item['qty'] * item['product']['price']
        for item in cart.values()
    )

    conn = get_connection()
    cursor = conn.cursor()

    # Create order
    cursor.execute(
        "INSERT INTO Orders (UserId, TotalAmount) OUTPUT INSERTED.Id VALUES (?, ?)",
        (user_id, total_price)
    )
    order_id = cursor.fetchone()[0]

    # Save order items
    for item in cart.values():
        product = item['product']
        cursor.execute("""
            INSERT INTO OrderItems (OrderId, ProductName, Quantity, Price)
            VALUES (?, ?, ?, ?)
        """, (
            order_id,
            product['name'],          
            item['qty'],
            product['price']          
        ))

        update_stock(product['id'], item['qty'])

    conn.commit()
    conn.close()

    cart.clear()
    flash("✅ Order placed successfully!", "success")
    return redirect(url_for('orders'))

@app.route('/orders')
def orders():
    user_id = session.get('user_id')
    if not user_id:
        flash("Please login to view your orders", "warning")
        return redirect(url_for('login'))

    order_list = []

    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Fetch orders for the logged-in user
        cursor.execute("""
            SELECT Id, TotalAmount, OrderDate
            FROM Orders
            WHERE UserId = ?
            ORDER BY OrderDate DESC
        """, (user_id,))
        orders = cursor.fetchall()

        if not orders:
            flash("You have no past orders.", "info")

        # Loop through each order and fetch its items
        for order in orders:
            cursor.execute("""
                SELECT ProductName, Quantity, Price
                FROM OrderItems
                WHERE OrderId = ?
            """, (order.Id,))
            order_items = cursor.fetchall()  # safe variable name

            # Convert to a list of dicts for Jinja
            items_list = []
            for item in order_items:
                items_list.append({
                    'ProductName': item.ProductName,
                    'Quantity': item.Quantity,
                    'Price': float(item.Price)  # ensures math works in template
                })

            order_list.append({
                'id': order.Id,
                'total': float(order.TotalAmount),
                'date': order.OrderDate,
                'order_items': items_list
            })

    except pyodbc.ProgrammingError as e:
        print("DB ERROR:", e)
        flash("⚠️ Unable to load order history at the moment.", "error")
    except Exception as e:
        print("Unexpected error:", e)
        flash("⚠️ Something went wrong while fetching your orders.", "error")
    finally:
        if conn:
            conn.close()

    return render_template('orders.html', orders=order_list)


# ---------------- ADMIN ----------------
@app.route('/admin', methods=['GET','POST'])
@admin_required
def admin_panel():
    page = request.args.get('page', 1, type=int)
    products, total = get_products(page)
    per_page = 5
    total_pages = ceil(total / per_page)
    sold_report = products_sold_report()
    stock_report = total_stock_report()
    return render_template('admin.html', products=products,
                           sold_report=sold_report, stock_report=stock_report,
                           page=page, total_pages=total_pages)

@app.route('/admin/add', methods=['GET','POST'])
@admin_required
def admin_add_product():
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        stock = int(request.form['stock'])
        description = request.form['description']
        file = request.files.get('image')
        if file and allowed_file(file.filename):
            result = cloudinary.uploader.upload(file)
            image_url = result['secure_url']
        else:
            image_url = ""

        add_product(name, price, description, stock, image_url)
        flash("✅ Product added successfully!")
        return redirect(url_for('admin_panel'))
    return render_template('add_product.html')

@app.route('/admin/edit/<int:product_id>', methods=['GET','POST'])
@admin_required
def edit_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        stock = int(request.form['stock'])
        description = request.form['description']
        file = request.files.get('image')
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            image_url = f"/{file_path.replace(os.sep,'/')}"
            cursor.execute("""UPDATE Products SET Name=?, Price=?, Description=?, Stock=?, ImageUrl=? WHERE Id=?""",
                           (name, price, description, stock, image_url, product_id))
        else:
            cursor.execute("""UPDATE Products SET Name=?, Price=?, Description=?, Stock=? WHERE Id=?""",
                           (name, price, description, stock, product_id))
        conn.commit()
        conn.close()
        flash("✅ Product updated successfully")
        return redirect(url_for('admin_panel'))
    cursor.execute("SELECT Id, Name, Price, Description, Stock, ImageUrl FROM Products WHERE Id=?", product_id)
    row = cursor.fetchone()
    conn.close()
    if not row:
        flash("Product not found")
        return redirect(url_for('admin_panel'))
    return render_template('edit_product.html', product=row_to_dict(row))

@app.route('/admin/delete/<int:product_id>')
@admin_required
def delete_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Products WHERE Id=?", product_id)
    conn.commit()
    conn.close()
    flash("✅ Product deleted successfully")
    return redirect(url_for('admin_panel'))


@app.route('/admin/reports')
@admin_required
def admin_reports():
    conn = get_connection()
    cursor = conn.cursor()

    # ---------------- DAILY SALES ----------------
    cursor.execute("""
        SELECT CAST(O.OrderDate AS DATE) AS sale_date, 
               SUM(OI.Quantity) AS total_sold,
               SUM(OI.Quantity * OI.Price) AS revenue
        FROM Orders O
        JOIN OrderItems OI ON O.Id = OI.OrderId
        GROUP BY CAST(O.OrderDate AS DATE)
        ORDER BY sale_date
    """)
    daily_sales = [
        {
            'date': row.sale_date.strftime('%Y-%m-%d'),
            'total_sold': row.total_sold or 0,
            'revenue': float(row.revenue or 0)
        }
        for row in cursor.fetchall()
    ]

    # ---------------- MONTHLY SALES ----------------
    cursor.execute("""
        SELECT P.Name,
               SUM(S.Quantity) AS total_sold,
               SUM(S.Quantity * P.Price) AS revenue
        FROM Sales S
        JOIN Products P ON S.product_id = P.Id
        GROUP BY P.Name
        ORDER BY P.Name
    """)
    monthly_sales = [
        {
            'name': row.Name,
            'total_sold': row.total_sold or 0,
            'revenue': float(row.revenue or 0)
        }
        for row in cursor.fetchall()
    ]

    # ---------------- CURRENT STOCK ----------------
    cursor.execute("SELECT Name, Stock FROM Products")
    stock = [{'name': row.Name, 'stock': row.Stock} for row in cursor.fetchall()]

    conn.close()

    return render_template(
        'admin_reports.html',
        daily_sales=daily_sales,
        monthly_sales=monthly_sales,
        stock=stock
    )


# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)
