from data.db import get_connection
from state import ProductItem

def get_products() -> list[ProductItem]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Id, Name, Price, Description, Stock, ImageUrl FROM Products")
    products = [
        ProductItem(
            id=row.Id,
            name=row.Name,
            price=float(row.Price),
            description=row.Description,
            stock=row.Stock,
            image_url=row.ImageUrl
        )
        for row in cursor.fetchall()
    ]
    conn.close()
    return products

def add_product(name, price, description, stock, image_url):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO Products (Name, Price, Description, Stock, ImageUrl) VALUES (?, ?, ?, ?, ?)",
        (name, price, description, stock, image_url)
    )
    conn.commit()
    conn.close()

def update_product(product_id, name, price, description, stock, image_url):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE Products SET Name=?, Price=?, Description=?, Stock=?, ImageUrl=? WHERE Id=?",
        (name, price, description, stock, image_url, pid)
    )
    conn.commit()
    conn.close()

def delete_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Products WHERE Id=?", (pid,))
    conn.commit()
    conn.close()

def sell_product(product_id, qty):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO Sales (ProductId, Quantity) VALUES (?, ?)", (pid, qty))
    cursor.execute("UPDATE Products SET Stock = Stock - ? WHERE Id = ?", (qty, pid))
    conn.commit()
    conn.close()

def products_sold_per_month():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT P.Name, SUM(S.Quantity) AS TotalSold, MONTH(S.SaleDate) AS SaleMonth
        FROM Sales S
        JOIN Products P ON S.ProductId = P.Id
        GROUP BY P.Name, MONTH(S.SaleDate)
        ORDER BY SaleMonth
    """)
    data = cursor.fetchall()
    conn.close()
    return data

def stock_report():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Name, Stock FROM Products")
    data = cursor.fetchall()
    conn.close()
    return data

def update_stock(product_id, qty_sold):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE products
            SET stock = stock - ?
            WHERE id = ?
        """, qty_sold, product_id)
        conn.commit()