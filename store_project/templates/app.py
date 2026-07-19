from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

# ================== إعداد قاعدة البيانات ==================
def init_db():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    # جدول البضائع (المنتجات)
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  name TEXT NOT NULL, 
                  unit_price REAL NOT NULL)''')
    # جدول الحركات (المشتريات والمبيعات)
    c.execute('''CREATE TABLE IF NOT EXISTS transactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  product_id INTEGER NOT NULL,
                  type TEXT NOT NULL,  -- 'purchase' أو 'sale'
                  quantity INTEGER NOT NULL,
                  total_price REAL NOT NULL,
                  date TEXT NOT NULL,
                  FOREIGN KEY (product_id) REFERENCES products (id))''')
    conn.commit()
    conn.close()

init_db()

# ================== الصفحة الرئيسية (لوحة التحكم) ==================
@app.route('/')
def index():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    
    # جلب كل المنتجات مع حساب الكمية المتوفرة (المشتريات - المبيعات)
    products = c.execute('SELECT id, name, unit_price FROM products').fetchall()
    stock = []
    for p in products:
        purchased = c.execute('SELECT SUM(quantity) FROM transactions WHERE product_id=? AND type="purchase"', (p[0],)).fetchone()[0] or 0
        sold = c.execute('SELECT SUM(quantity) FROM transactions WHERE product_id=? AND type="sale"', (p[0],)).fetchone()[0] or 0
        stock.append({'id': p[0], 'name': p[1], 'price': p[2], 'available': purchased - sold})
    
    # جلب آخر 5 حركات للعرض
    recent = c.execute('''SELECT t.id, p.name, t.type, t.quantity, t.total_price, t.date 
                          FROM transactions t JOIN products p ON t.product_id = p.id 
                          ORDER BY t.id DESC LIMIT 5''').fetchall()
    conn.close()
    return render_template('index.html', products=stock, recent=recent)

# ================== إضافة بضاعة جديدة ==================
@app.route('/add_product', methods=['POST'])
def add_product():
    name = request.form['name']
    price = float(request.form['price'])
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    c.execute('INSERT INTO products (name, unit_price) VALUES (?, ?)', (name, price))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

# ================== تسجيل عملية (شراء أو بيع) ==================
@app.route('/add_transaction', methods=['POST'])
def add_transaction():
    product_id = int(request.form['product_id'])
    type = request.form['type']
    quantity = int(request.form['quantity'])
    
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    
    # جلب سعر الشراء/البيع (نأخذ سعر الوحدة المسجل في جدول المنتجات)
    unit_price = c.execute('SELECT unit_price FROM products WHERE id=?', (product_id,)).fetchone()[0]
    total = unit_price * quantity
    
    date_now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.execute('INSERT INTO transactions (product_id, type, quantity, total_price, date) VALUES (?, ?, ?, ?, ?)',
              (product_id, type, quantity, total, date_now))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

# ================== تشغيل السيرفر ==================
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)