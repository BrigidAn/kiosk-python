from data.db import get_connection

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
        SELECT P.name, SUM(S.quantity) as total_sold
        FROM Sales S
        JOIN Products P ON S.product_id = P.id
        GROUP BY P.name
    """)
    report = cursor.fetchall()
    conn.close()
    return report

def total_stock_report():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name, stock FROM Products")
    report = cursor.fetchall()
    conn.close()
    return report
