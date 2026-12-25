import sqlite3
from flask import Flask, render_template, request, redirect

app = Flask(__name__)
DB_NAME = "sahara.db"

# Function to create database tables automatically
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Table for storing donations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            amount INTEGER NOT NULL,
            message TEXT
        )
    ''')
    
    # Table for storing help location requests
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS help_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            need_type TEXT NOT NULL
        )
    ''')
    
    # Insert initial sample records only if the table is completely empty
    cursor.execute("SELECT COUNT(*) FROM donations")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO donations (name, amount, message) VALUES (?, ?, ?)", 
                       ("Rahul Sharma", 500, "For blanket distribution"))
        cursor.execute("INSERT INTO donations (name, amount, message) VALUES (?, ?, ?)", 
                       ("Priya Verma", 200, "For food packets"))
        
    conn.commit()
    conn.close()

# Initialize the database when the app starts
init_db()

@app.route('/')
def home():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Fetch all donations (latest first)
    cursor.execute("SELECT * FROM donations ORDER BY id DESC")
    donations_list = cursor.fetchall()
    
    # Calculate total funds raised directly from database
    cursor.execute("SELECT SUM(amount) FROM donations")
    total_amount = cursor.fetchone()[0] or 0
    
    # Fetch all help requests (latest first)
    cursor.execute("SELECT * FROM help_requests ORDER BY id DESC")
    requests_list = cursor.fetchall()
    
    conn.close()
    return render_template('index.html', donations=donations_list, total=total_amount, requests=requests_list)

@app.route('/donate', methods=['POST'])
def donate():
    name = request.form.get('name')
    amount = request.form.get('amount')
    message = request.form.get('message')
    
    if name and amount:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO donations (name, amount, message) VALUES (?, ?, ?)", 
                       (name, int(amount), message))
        conn.commit()
        conn.close()
        
    return redirect('/')

@app.route('/report_need', methods=['POST'])
def report_need():
    location = request.form.get('location')
    need_type = request.form.get('need_type')
    
    if location and need_type:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO help_requests (location, need_type) VALUES (?, ?)", 
                       (location, need_type))
        conn.commit()
        conn.close()
        
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)