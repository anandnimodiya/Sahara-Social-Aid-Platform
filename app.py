import os
import sqlite3
import random
from flask import Flask, render_template, request, redirect, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "sahara_secret_key_for_session"
DB_NAME = "sahara.db"
UPLOAD_FOLDER = "static/uploads"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount INTEGER NOT NULL,
            message TEXT,
            payment_method TEXT DEFAULT 'UPI (Test)',
            txn_id TEXT DEFAULT 'TXN10001'
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS help_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            need_type TEXT NOT NULL,
            lat REAL DEFAULT 23.2599,
            lng REAL DEFAULT 77.4126
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS proof_gallery (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            image_filename TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS map_locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            status TEXT DEFAULT 'Help Needed'
        )
    ''')
    
    # Safely add new columns if upgrading from older database
    try:
        cursor.execute("ALTER TABLE donations ADD COLUMN payment_method TEXT DEFAULT 'UPI (Test)'")
        cursor.execute("ALTER TABLE donations ADD COLUMN txn_id TEXT DEFAULT 'TXN10001'")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE help_requests ADD COLUMN lat REAL DEFAULT 23.2599")
        cursor.execute("ALTER TABLE help_requests ADD COLUMN lng REAL DEFAULT 77.4126")
    except sqlite3.OperationalError:
        pass

    cursor.execute("SELECT COUNT(*) FROM donations")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO donations (name, amount, message, payment_method, txn_id) VALUES (?, ?, ?, ?, ?)", 
                       ("Rahul Sharma", 500, "For blanket distribution", "UPI", "PAY_982341"))
        cursor.execute("INSERT INTO donations (name, amount, message, payment_method, txn_id) VALUES (?, ?, ?, ?, ?)", 
                       ("Priya Verma", 200, "For food packets", "Card", "PAY_982342"))
        
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def home():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM donations ORDER BY id DESC")
    donations_list = cursor.fetchall()
    
    cursor.execute("SELECT SUM(amount) FROM donations")
    total_amount = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT * FROM help_requests ORDER BY id DESC")
    requests_rows = cursor.fetchall()
    requests_list = [dict(row) for row in requests_rows]

    cursor.execute("SELECT * FROM proof_gallery ORDER BY id DESC")
    proofs_list = cursor.fetchall()
    
    conn.close()
    return render_template('index.html', donations=donations_list, total=total_amount, requests=requests_list, proofs=proofs_list)

@app.route('/donate', methods=['POST'])
def donate():
    name = request.form.get('name')
    amount = request.form.get('amount')
    message = request.form.get('message')
    payment_method = request.form.get('payment_method', 'UPI')
    txn_id = f"PAY_{random.randint(100000, 999999)}"
    
    if name and amount:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO donations (name, amount, message, payment_method, txn_id) VALUES (?, ?, ?, ?, ?)", 
                       (name, int(amount), message, payment_method, txn_id))
        conn.commit()
        conn.close()
    return redirect('/')

@app.route('/report_need', methods=['POST'])
def report_need():
    location = request.form.get('location')
    need_type = request.form.get('need_type')
    lat = request.form.get('lat') or 23.2599
    lng = request.form.get('lng') or 77.4126
    
    if location and need_type:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO help_requests (location, need_type, lat, lng) VALUES (?, ?, ?, ?)", 
                       (location, need_type, float(lat), float(lng)))
        conn.commit()
        conn.close()
    return redirect('/')

@app.route('/add_location', methods=['POST'])
def add_location():
    title = request.form.get('title')
    lat = request.form.get('lat')
    lng = request.form.get('lng')
    status = request.form.get('status', 'Help Needed')
    if title and lat and lng:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO map_locations (title, lat, lng, status) VALUES (?, ?, ?, ?)",
                       (title, float(lat), float(lng), status))
        conn.commit()
        conn.close()
    return redirect('/')

@app.route('/api/locations')
def get_locations():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT title, lat, lng, status FROM map_locations")
    rows = cursor.fetchall()
    conn.close()
    return {"locations": [{"title": r[0], "lat": r[1], "lng": r[2], "status": r[3]} for r in rows]}

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    error = None
    if request.method == 'POST' and 'password' in request.form:
        if request.form['password'] == 'admin123':
            session['admin_logged_in'] = True
            return redirect('/admin')
        else:
            error = "Wrong Password! Try again."
            
    return render_template('admin.html', logged_in=session.get('admin_logged_in'), error=error)

@app.route('/upload_proof', methods=['POST'])
def upload_proof():
    if not session.get('admin_logged_in'):
        return redirect('/admin')
        
    title = request.form.get('title')
    description = request.form.get('description')
    photo = request.files.get('photo')
    
    if title and description and photo and photo.filename != '':
        filename = secure_filename(photo.filename)
        photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO proof_gallery (title, description, image_filename) VALUES (?, ?, ?)",
                       (title, description, filename))
        conn.commit()
        conn.close()
        
    return redirect('/')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)