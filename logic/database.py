import sqlite3
import os

DB_PATH = "database/hospital.db"

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  
DB_PATH = os.path.join(BASE_DIR, "database", "hospital.db")

def get_connection():
   conn= sqlite3.connect(DB_PATH)
   conn.row_factory =sqlite3.Row
   return conn


def create_table():
  os.makedirs(os.path.join(BASE_DIR, "database"), exist_ok=True)

  conn = sqlite3.connect(DB_PATH)
  cur = conn.cursor()

  cur.execute("""CREATE TABLE IF NOT EXISTS admin (id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT UNIQUE NOT NULL,
              password TEXT NOT NULL)
              """)
  
  cur.execute("""CREATE TABLE IF NOT EXISTS doctor(id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              specialization TEXT NOT NULL,
              password TEXT NOT NULL)""")
  
  cur.execute("""CREATE TABLE IF NOT EXISTS patient(id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              age INTEGER,
              gender TEXT,
              contact TEXT,
              password TEXT NOT NULL)""")
  
  cur.execute("""CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY AUTOINCREMENT,
              patient_id INTEGER,
              doctor_id INTEGER,
              date TEXT,
              time TEXT,
              status TEXT DEFAULT 'Pending',
              FOREIGN KEY(patient_id) REFERENCES patient(id),
              FOREIGN KEY(doctor_id) REFERENCES doctor(id)
              )""")
  
  cur.execute("""CREATE TABLE IF NOT EXISTS treatment(id INTEGER PRIMARY KEY AUTOINCREMENT,
              appointment_id INTEGER,
              diagnosis TEXT,
              prescription TEXT,
              known_case TEXT,
              under_medication TEXT,
              past_history TEXT,
              FOREIGN KEY(appointment_id) REFERENCES appointments(id)
              )""")
  
  cur.execute("SELECT * FROM admin")
  if cur.fetchone() is None:
     cur.execute("INSERT INTO admin(username, password) VALUES (?, ?)",
                  ("Santhosh", "Santhosh@iitm"))
  conn.commit()
  conn.close()











if __name__=="__main__":
    create_table()
    print("Database and tables created successfully")