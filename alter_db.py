import sqlite3

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# Step 1: Add the column (no default)
try:
    cursor.execute("ALTER TABLE orders ADD COLUMN date TEXT")
    print("✅ 'date' column added successfully.")
except sqlite3.OperationalError as e:
    print("⚠️", e)

# Step 2: Update existing rows with current date (optional)
cursor.execute("UPDATE orders SET date = DATE('now') WHERE date IS NULL")
print("🛠️ Existing rows updated with current date.")

conn.commit()
conn.close()

