import sqlite3

DB_PATH = "database/hospital.db"   # same as in app.py

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

cur.execute("SELECT * FROM admin")
rows = cur.fetchall()

print("Admins in DB:")
for row in rows:
    print(dict(row))

conn.close()
