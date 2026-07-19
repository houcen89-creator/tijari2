from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime, timedelta

app = Flask(__name__)

# ================== إعداد قاعدة البيانات ==================
def init_db():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    # جدول البضائع (مع سعر الشراء وسعر البيع)
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  name TEXT NOT NULL, 
                  purchase_price REAL NOT NULL,
                  sale_price REAL NOT NULL)''')
    # جدول الحركات
    c.execute('''CREATE TABLE IF NOT EXISTS transactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  product_id INTEGER NOT NULL,
                  type TEXT NOT NULL,  -- 'purchase' أو 'sale'
                  quantity INTEGER NOT NULL,
                  unit_price REAL NOT NULL, -- سعر الوحدة وقت الحركة
                  total_price REAL NOT NULL,
                  date TEXT NOT NULL,
                  FOREIGN KEY (product_id) REFERENCES products (id))''')
    conn.commit()
    conn.close()

init_db()

# ================== الصفحة الرئيسية ==================
@app.route('/')
def index():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    
    products = c.execute('SELECT id, name, purchase_price, sale_price FROM products').fetchall()
    stock = []
    for p in products:
        purchased = c.execute('SELECT SUM(quantity) FROM transactions WHERE product_id=? AND type="purchase"', (p[0],)).fetchone()[0] or 0
        sold = c.execute('SELECT SUM(quantity) FROM transactions WHERE product_id=? AND type="sale"', (p[0],)).fetchone()[0] or 0
        stock.append({'id': p[0], 'name': p[1], 'purchase_price': p[2], 'sale_price': p[3], 'available': purchased - sold})
    
    recent = c.execute('''SELECT t.id, p.name, t.type, t.quantity, t.unit_price, t.total_price, t.date 
                          FROM transactions t JOIN products p ON t.product_id = p.id 
                          ORDER BY t.id DESC LIMIT 10''').fetchall()
    conn.close()
    return render_template('index.html', products=stock, recent=recent)

# ================== إضافة بضاعة جديدة ==================
@app.route('/add_product', methods=['POST'])
def add_product():
    name = request.form['name']
    purchase_price = float(request.form['purchase_price'])
    sale_price = float(request.form['sale_price'])
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    c.execute('INSERT INTO products (name, purchase_price, sale_price) VALUES (?, ?, ?)', 
              (name, purchase_price, sale_price))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

# ================== تسجيل حركة (شراء أو بيع) ==================
@app.route('/add_transaction', methods=['POST'])
def add_transaction():
    product_id = int(request.form['product_id'])
    type = request.form['type']
    quantity = int(request.form['quantity'])
    
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    
    # جلب سعر الشراء وسعر البيع من جدول المنتجات
    product = c.execute('SELECT purchase_price, sale_price FROM products WHERE id=?', (product_id,)).fetchone()
    
    if type == 'purchase':
        unit_price = product[0]  # سعر الشراء
    else:  # نوع البيع
        unit_price = product[1]  # سعر البيع
    
    total = unit_price * quantity
    date_now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    c.execute('INSERT INTO transactions (product_id, type, quantity, unit_price, total_price, date) VALUES (?, ?, ?, ?, ?, ?)',
              (product_id, type, quantity, unit_price, total, date_now))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

# ================== صفحة التقارير ==================
@app.route('/report', methods=['GET', 'POST'])
def report():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    
    # تحديد الفلتر (افتراضي: اليوم)
    filter_type = request.form.get('filter_type', 'day')
    
    if filter_type == 'day':
        start_date = datetime.now().strftime('%Y-%m-%d 00:00:00')
        end_date = datetime.now().strftime('%Y-%m-%d 23:59:59')
        label = "اليوم"
    elif filter_type == 'month':
        start_date = datetime.now().replace(day=1).strftime('%Y-%m-%d 00:00:00')
        end_date = datetime.now().strftime('%Y-%m-%d 23:59:59')
        label = "هذا الشهر"
    else:  # الكل
        start_date = '1970-01-01 00:00:00'
        end_date = '2999-12-31 23:59:59'
        label = "كل الوقت"
    
    # إجمالي المشتريات
    total_purchases = c.execute('''SELECT SUM(total_price) FROM transactions 
                                   WHERE type="purchase" AND date BETWEEN ? AND ?''', 
                                (start_date, end_date)).fetchone()[0] or 0
    
    # إجمالي المبيعات
    total_sales = c.execute('''SELECT SUM(total_price) FROM transactions 
                               WHERE type="sale" AND date BETWEEN ? AND ?''', 
                            (start_date, end_date)).fetchone()[0] or 0
    
    # صافي الربح (المبيعات - المشتريات) - تقريب رياضي بسيط
    profit = total_sales - total_purchases
    
    # تفاصيل الحركات في الفترة
    transactions = c.execute('''SELECT t.id, p.name, t.type, t.quantity, t.unit_price, t.total_price, t.date 
                                FROM transactions t JOIN products p ON t.product_id = p.id 
                                WHERE t.date BETWEEN ? AND ? 
                                ORDER BY t.id DESC''', (start_date, end_date)).fetchall()
    
    conn.close()
    return render_template('report.html', 
                           total_purchases=total_purchases, 
                           total_sales=total_sales, 
                           profit=profit, 
                           transactions=transactions,
                           filter_type=filter_type,
                           label=label)

# ================== تشغيل السيرفر ==================
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)