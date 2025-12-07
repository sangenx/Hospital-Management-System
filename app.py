from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
import os
from flask import flash, get_flashed_messages


app = Flask(__name__)

app.secret_key = "Santhosh@iitm"


DB_PATH = "database/hospital.db"

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def get_connection():
  try:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row 
    return conn
  except Exception as e:
    print("Database connection failed:", e)
    return None

@app.after_request
def add_header(response):
    response.headers["Cache-Control"] = "no-store"
    return response

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/admin/doctors")
def admin_doctors():
  conn = get_connection()
  cur = conn.cursor()
  cur.execute("SELECT * FROM doctor")
  doctors = cur.fetchall()
  conn.close()
  return render_template("admin/doctors.html", doctors = doctors)

@app.route("/admin/patients")
def admin_patients():
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patient")
    patients = cur.fetchall()
    conn.close()

    return render_template("admin/patients.html", patients=patients)

@app.route("/admin/appointments")
def admin_appointments():
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT a.id,
               a.date,
               a.time,
               a.status,
               p.name  AS patient_name,
               d.name  AS doctor_name
        FROM appointments a
        JOIN patient p ON a.patient_id = p.id
        JOIN doctor  d ON a.doctor_id  = d.id
        ORDER BY a.date, a.time
    """)
    appointments = cur.fetchall()
    conn.close()

    return render_template("admin/appointments.html", appointments=appointments)




@app.route("/admin/doctor/add", methods=["GET", "POST"])
def add_doctor():
    if request.method == "POST":
        name = request.form["name"]
        specialization = request.form["specialization"]
        password = request.form["password"]


        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO doctor (name, specialization, password) VALUES (?, ?, ?)", (name, specialization, password))
        conn.commit()
        conn.close()

        return redirect(url_for("admin_doctors"))

    return render_template("admin/add_doctor.html")


@app.route("/patient/login", methods=["GET", "POST"])
def patient_login():
    if request.method == "POST":
        name = request.form["name"]
        contact = request.form["contact"]
        password = request.form["password"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM patient WHERE name=? AND contact=? AND password=?",
            (name, contact, password)
        )
        patient = cur.fetchone()
        conn.close()

        if patient:
            session["patient_id"] = patient["id"]
            return redirect(url_for("patient_dashboard"))
        else:
            return "Invalid contact or password"

    return render_template("patient/patient_login.html")



@app.route("/patient/register", methods=["GET", "POST"])
def register_patient():
    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        gender = request.form["gender"]
        contact = request.form["contact"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "password does not match"
        
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO patient (name, age, gender, contact, password)
            VALUES (?, ?, ?, ?, ?)
        """, (name, age, gender, contact, password))
        conn.commit()
        conn.close()

        return redirect(url_for("patient_login"))

    return render_template("patient/register_patient.html")


@app.route("/patient/dashboard")
def patient_dashboard():
    if "patient_id" not in session:
        return redirect(url_for("patient_login"))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patient WHERE id=?", (session["patient_id"],))
    patient = cur.fetchone()
    
    cur.execute("""
    SELECT a.id, a.date, a.time, a.status, d.name AS doctor_name
    FROM appointments a
    JOIN doctor d ON a.doctor_id = d.id
    WHERE a.patient_id=?
    ORDER BY a.date DESC, a.time DESC
    """, (session["patient_id"],))
    appointments = cur.fetchall()


    conn.close()

    return render_template("patient/patient_dashboard.html", patient=patient, appointments = appointments)

@app.route("/patient/cancel/<int:appointment_id>")
def cancel_appointment(appointment_id):
    if "patient_id" not in session:
        return redirect(url_for("patient_login"))

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE appointments SET status='Cancelled'
        WHERE id=? AND patient_id=?
    """, (appointment_id, session["patient_id"]))

    conn.commit()
    conn.close()

    flash("Appointment cancelled.", "warning")
    return redirect(url_for("patient_dashboard"))


@app.route("/patient/book", methods=["GET", "POST"])
def book_appointment():
    if "patient_id" not in session:
        return redirect(url_for("patient_login"))

    conn = get_connection()
    cur = conn.cursor()

    # load all doctors for form
    cur.execute("SELECT * FROM doctor")
    doctors = cur.fetchall()

    if request.method == "POST":
        doctor_id = request.form["doctor_id"]
        date = request.form["date"]
        time = request.form["time"]

        cur.execute("""
            INSERT INTO appointments (patient_id, doctor_id, date, time)
            VALUES (?, ?, ?, ?)
        """, (session["patient_id"], doctor_id, date, time))

        conn.commit()
        conn.close()
        flash('Appointment Booked Successfully!', 'success')
        return redirect(url_for("patient_dashboard"))

    conn.close()
    return render_template("patient/book_appointment.html", doctors=doctors)


@app.route("/patient/history")
def view_patient_history():
    if "patient_id" not in session:
        return redirect(url_for("patient_login"))

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT t.appointment_id, t.diagnosis, t.prescription,
               a.date, d.name as doctor_name
        FROM treatment t
        JOIN appointments a ON t.appointment_id = a.id
        JOIN doctor d ON a.doctor_id = d.id
        WHERE a.patient_id=?
    """, (session["patient_id"],))

    history = cur.fetchall()
    conn.close()

    return render_template("patient/view_history.html", history=history)

@app.route("/admin/patient/<int:patient_id>/history")
def admin_view_history(patient_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT 
            a.id AS appointment_id,
            a.date,
            d.name AS doctor_name,
            t.diagnosis,
            t.prescription
        FROM appointments a
        LEFT JOIN doctor d ON a.doctor_id = d.id
        LEFT JOIN treatment t ON t.appointment_id = a.id
        WHERE a.patient_id = ?
        ORDER BY a.date DESC
    """, (patient_id,))

    history = cur.fetchall()
    conn.close()

    return render_template("admin/patient_history.html", history=history)


@app.route("/doctor/login", methods=["GET", "POST"])
def doctor_login():
    if request.method == "POST":
        name = request.form["name"]
        password = request.form["password"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM doctor WHERE name=? AND password=?",
            (name, password)
        )
        doctor = cur.fetchone()
        conn.close()

        if doctor:
            session["doctor_id"] = doctor["id"]
            return redirect(url_for("doctor_dashboard"))
        else:
            return "Invalid name or password"

    return render_template("doctor/doctor_login.html")

@app.route("/doctor/logout")
def doctor_logout():
    session.pop("doctor_id", None)
    return redirect(url_for("doctor_login"))

@app.route("/doctor/dashboard")
def doctor_dashboard():
    if "doctor_id" not in session:
        return redirect(url_for("doctor_login"))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM doctor WHERE id=?", (session["doctor_id"],))
    doctor = cur.fetchone()
    conn.close()


    return render_template("doctor/doctor_dashboard.html", doctor=doctor)


@app.route("/doctor/appointments")
def view_doctor_appointments():
    if "doctor_id" not in session:
        return redirect(url_for("doctor_login"))

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT a.*, p.name AS patient_name
        FROM appointments a
        JOIN patient p ON a.patient_id = p.id
        WHERE a.doctor_id=?
    """, (session["doctor_id"],))

    appointments = cur.fetchall()
    conn.close()

    return render_template("doctor/view_appointments.html", appointments=appointments)

@app.route("/doctor/appointments")
def doctor_appointments():
    if "doctor_id" not in session:
        return redirect(url_for("doctor_login"))

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT a.id, a.date, a.time, a.status, p.name AS patient_name
        FROM appointments a
        JOIN patient p ON a.patient_id = p.id
        WHERE a.doctor_id=?
        ORDER BY a.date, a.time
    """, (session["doctor_id"],))

    appointments = cur.fetchall()
    conn.close()

    return render_template("doctor/appointments.html",
                           appointments=appointments)


@app.route("/doctor/mark_completed/<int:appointment_id>")
def mark_completed(appointment_id):
    if "doctor_id" not in session:
        return redirect(url_for("doctor_login"))

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE appointments SET status='Completed'
        WHERE id=? AND doctor_id=?
    """, (appointment_id, session["doctor_id"]))

    conn.commit()
    conn.close()

    flash("Appointment marked as completed.", "success")
    return redirect(url_for("doctor_appointments"))


@app.route("/doctor/appointment/<int:appointment_id>", methods=["GET", "POST"])
def update_appointment(appointment_id):
    if "doctor_id" not in session:
        return redirect(url_for("doctor_login"))

    conn = get_connection()
    cur = conn.cursor()

    if request.method == "POST":
        diagnosis = request.form["diagnosis"]
        prescription = request.form["prescription"]
        known_case = request.form["known_case"]
        under_medication = request.form["under_medication"]
        past_history = request.form["past_history"]

        cur.execute("""
            INSERT INTO treatment (appointment_id, diagnosis, prescription, known_case, under_medication, past_history)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (appointment_id, diagnosis, prescription, known_case, under_medication, past_history))

        conn.commit()
        conn.close()
        return redirect(url_for("view_doctor_appointments"))

    # load appointment
    cur.execute("SELECT * FROM appointments WHERE id=?", (appointment_id,))
    appointment = cur.fetchone()
    conn.close()

    return render_template("doctor/update_appointment.html", appointment=appointment)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM admin WHERE username=? AND password=?",
            (username, password)
        )
        admin = cur.fetchone()
        conn.close()

        if admin:
            session["admin_id"] = admin["id"]
            return redirect(url_for("admin_dashboard"))
        else:
            return "Invalid username or password"

    return render_template("admin/admin_login.html")



@app.route("/admin/dashboard")
def admin_dashboard():
    if "admin_id" not in session:
        return redirect(url_for("admin_login"))
    
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM doctor")
    total_doctors = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM patient")
    total_patients = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM appointments")
    total_appointments = cur.fetchone()[0]

    conn.close()

    return render_template("admin/dashboard.html", total_doctors = total_doctors, 
                           total_patients =total_patients, total_appointments=total_appointments)


@app.route("/admin/doctor/edit/<int:id>", methods=["GET", "POST"])
def edit_doctor(id):
    conn = get_connection()
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        specialization = request.form["specialization"]

        cur.execute("UPDATE doctor SET name=?, specialization=? WHERE id=?", 
                    (name, specialization, id))
        conn.commit()
        conn.close()
        return redirect(url_for("admin_doctors"))

    cur.execute("SELECT * FROM doctor WHERE id=?", (id,))
    doctor = cur.fetchone()
    conn.close()

    return render_template("admin/edit_doctor.html", doctor=doctor)


@app.route("/admin/doctor/delete/<int:id>")
def delete_doctor(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM doctor WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin_doctors"))


@app.route("/patient/logout")
def patient_logout():
    session.clear()
    return redirect(url_for("patient_login"))







if __name__ == "__main__":
  app.run(debug=True)