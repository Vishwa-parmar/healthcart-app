# create_db.py

import sqlite3

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# USERS table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
''')

# ORDERS table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        delivery_mode TEXT NOT NULL,
        address TEXT,
        prescription_filename TEXT,
        status TEXT DEFAULT 'Order Placed',
        date TEXT DEFAULT (DATE('now')),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
''')

# Appointments table (fixed)
cursor.execute('''
    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        doctor_name TEXT NOT NULL,
        hospital_name TEXT NOT NULL,
        date TEXT NOT NULL,
        time TEXT NOT NULL,
        report_filename TEXT,
        status TEXT DEFAULT 'Pending',
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
''')



# ⛑️ Try adding date column (in case DB was created before this line existed)
try:
    cursor.execute("ALTER TABLE orders ADD COLUMN date TEXT DEFAULT (DATE('now'))")
    print("ℹ️ 'date' column added to existing 'orders' table.")
except sqlite3.OperationalError:
    print("✅ 'date' column already exists — no need to add.")

conn.commit()
conn.close()

print("✅ Database setup complete.")
