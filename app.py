# app.py

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
import sqlite3
import os
from werkzeug.utils import secure_filename  
import random
from datetime import datetime
from flask_mail import Mail, Message
from email_notifications import (
    send_welcome_email,
    send_order_confirmation,
    send_delivery_confirmation,
    send_appointment_confirmation,
    send_appointment_cancellation
)

app = Flask(__name__)
app.secret_key = 'healthcart_secret_key'  # used for session

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn
    
# ---- ADMIN ROUTES ----
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"
    
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['is_admin'] = True
            flash("Welcome Admin!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid credentials", "danger")

    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))

    conn = get_db_connection()
    users = conn.execute("SELECT * FROM users").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    appointments = conn.execute("SELECT * FROM appointments ORDER BY id DESC").fetchall()
    conn.close()

    return render_template('admin_dashboard.html',
                           users=users,
                           orders=orders,
                           appointments=appointments)

@app.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    flash("Logged out successfully", "info")
    return redirect(url_for('admin_login'))

@app.route('/admin/update-order-status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))
    
    new_status = request.form['status']
    
    conn = get_db_connection()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()

    # Add delivery confirmation email when status is 'Delivered'
    if new_status.lower() == 'delivered':
        order = conn.execute("SELECT user_id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order:
            user = conn.execute("SELECT name, email FROM users WHERE id = ?", (order['user_id'],)).fetchone()
            if user:
                send_delivery_confirmation(mail, user['email'], user['name'], order_id)

    conn.close()
    flash("Order status updated!", "success")
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/update-appointment-status/<int:appointment_id>', methods=['POST'])
def update_appointment_status(appointment_id):
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))

    new_status = request.form['status'].lower()
    reason = request.form.get('reason', '')  # optional cancellation reason

    conn = get_db_connection()
    conn.execute("UPDATE appointments SET status = ? WHERE id = ?", (new_status, appointment_id))
    conn.commit()

    # Fetch appointment and user info for sending emails
    appointment = conn.execute(
        "SELECT user_id, doctor_name, date, time FROM appointments WHERE id = ?", (appointment_id,)
    ).fetchone()
    user = None
    if appointment:
        user = conn.execute("SELECT name, email FROM users WHERE id = ?", (appointment['user_id'],)).fetchone()

    if user and appointment:
        if new_status == 'cancelled':
            send_appointment_cancellation(
                mail,
                user['email'],
                user['name'],
                appointment['doctor_name'],
                appointment['date'],
                appointment['time'],
            )
        elif new_status == 'confirmed':
            send_appointment_confirmation(
                mail,
                user['email'],
                user['name'],
                appointment['doctor_name'],
                appointment['date'],
                appointment['time']
            )

    conn.close()
    flash("Appointment status updated!", "success")
    return redirect(url_for('admin_dashboard'))


# ---------- USER ROUTES ---------- #
@app.route('/')
def welcome():
    return render_template('index.html') 
    
@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        if not name or not email or not password:
            flash("All fields are required!", "danger")
            return redirect(url_for("register"))

        conn = get_db_connection()
        cursor = conn.cursor()

        # check if email already exists
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        existing_user = cursor.fetchone()

        if existing_user:
            flash("Email already registered. Please login.", "warning")
            return redirect(url_for("login"))

        # insert new user
        cursor.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                       (name, email, password))
        conn.commit()
        conn.close()

        flash("Registered successfully! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    flash_msg = session.pop('appointment_flash', None)

    conn = get_db_connection()
    orders = conn.execute('SELECT * FROM orders WHERE user_id = ?', (session['user_id'],)).fetchall()
    conn.close()

    if flash_msg:
        flash(flash_msg, 'success')

    return render_template('dashboard.html', name=session['user_name'], orders=orders)

@app.route('/my_orders')
def my_orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    orders = conn.execute('SELECT * FROM orders WHERE user_id = ?', (session['user_id'],)).fetchall()
    conn.close()

    return render_template('orders.html', orders=orders)

@app.route('/prescriptions')
def view_prescriptions():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    prescriptions = conn.execute(
        'SELECT prescription_filename, date FROM orders WHERE user_id = ? ORDER BY id DESC',
        (session['user_id'],)
    ).fetchall()
    conn.close()

    return render_template('prescriptions.html', prescriptions=prescriptions)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/order', methods=['GET', 'POST'])
def order():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    selected_medicine = request.args.get('medicine')

    if request.method == 'POST':
        mode = request.form['mode']
        address = request.form['address'] if mode == 'Home Delivery' else 'Store Pickup'
        medicine_name = request.form.get('medicine_name')

        prescription_file = request.files.get('prescription')
        previous_prescription = request.form.get('previous_prescription')
        filename = None

        if prescription_file and prescription_file.filename != '':
            if allowed_file(prescription_file.filename):
                filename = secure_filename(prescription_file.filename)
                upload_path = os.path.join('uploads', 'prescriptions')
                os.makedirs(upload_path, exist_ok=True)
                filepath = os.path.join(upload_path, filename)
                prescription_file.save(filepath)
            else:
                flash("Invalid file type. Only PDF, JPG, JPEG, and PNG allowed.", "danger")
                return redirect(url_for('order'))

        elif previous_prescription:
            filename = previous_prescription

        if not filename:
            flash("Please upload a prescription or select a previous one.", "warning")
            return redirect(url_for('order'))

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO orders (user_id, delivery_mode, address, prescription_filename, date)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, mode, address, filename, datetime.now().strftime("%Y-%m-%d")))
        order_id = cursor.lastrowid
        conn.commit()

        user = conn.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
        user_email = user['email'] if user else None
        conn.close()

        if user_email:
            send_order_confirmation(mail, user_email, session['user_name'], order_id)

        flash(f"Order placed successfully", "success")
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    prescriptions = conn.execute(
        "SELECT prescription_filename, date FROM orders WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    ).fetchall()
    conn.close()

    return render_template('order_medicines.html',
                           prescriptions=prescriptions,
                           selected_medicine=selected_medicine)

@app.route('/uploads/prescriptions/<filename>')
def uploaded_file(filename):
    return send_from_directory(os.path.join('uploads', 'prescriptions'), filename)

@app.route('/book-appointment', methods=['GET', 'POST'])
def book_appointment():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        doctor = request.form.get('doctor')
        full_name = doctor.split(' (')
        doctor_name = full_name[0]
        hospital_name = full_name[1].rstrip(')') if len(full_name) > 1 else 'Unknown'

        appointment_date = request.form.get('appointment_date')
        hour = random.randint(8, 22)
        minute = random.choice([0, 15, 30, 45])
        ampm = "AM" if hour < 12 else "PM"
        formatted_hour = hour if hour <= 12 else hour - 12
        appointment_time = f"{formatted_hour:02d}:{minute:02d} {ampm}"
        report_file = request.files.get('report')
        filename = None

        if report_file and report_file.filename != '':
            if allowed_file(report_file.filename):
                filename = secure_filename(report_file.filename)
                upload_path = os.path.join('uploads', 'reports')
                os.makedirs(upload_path, exist_ok=True)
                report_file.save(os.path.join(upload_path, filename))
            else:
                flash("Invalid file type. Only PDF, JPG, JPEG, and PNG allowed.", "danger")
                return redirect(url_for('book_appointment'))

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO appointments (user_id, doctor_name, hospital_name, date, time, report_filename)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], doctor_name, hospital_name, appointment_date, appointment_time, filename))
        conn.commit()
        conn.close()

        flash(f"Appointment booked with Dr. {doctor_name} at {hospital_name} on {appointment_date} at {appointment_time}", 'success')
        return redirect(url_for('dashboard'))

    return render_template('book_appointment.html')
    
@app.route('/my_appointments')
def my_appointments():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    appointments = conn.execute('''
        SELECT doctor_name, hospital_name, date, time, report_filename, status 
        FROM appointments 
        WHERE user_id = ? ORDER BY id DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()

    return render_template('appointments.html', appointments=appointments)

@app.route('/uploads/appointments/<filename>')
def download_report(filename):
    return send_from_directory(os.path.join('uploads', 'reports'), filename)

@app.template_filter('datetimeformat')
def datetimeformat(value):
    try:
        dt = datetime.strptime(value, "%Y-%m-%d")
        return dt.strftime("%d/%m/%Y")
    except:
        return value

from flask import jsonify

@app.route('/search-alternatives', methods=['GET'])
def search_alternatives():
    query = request.args.get('query', '').lower().strip()
    results = []
    matched_salt = ""
    matched_brand = ""

    if query:
        mock_medicines = {
            'paracetamol': ['Calpol', 'Crocin', 'Dolo 650', 'Crocine', 'Metacin'],
            'ibuprofen': ['Brufen', 'Ibugesic', 'Advil', 'Nurofen'],
            'amoxicillin': ['Mox', 'Amoxil', 'Trimox', 'Moxatag'],
            'ciprofloxacin': ['Ciplox', 'Ciprobid', 'Cetraxal'],
            'azithromycin': ['Zithromax', 'Azax', 'Azee'],
            'fexofenadine': ['Allegra', 'Fexy', 'Telfast'],
            'pantoprazole': ['Pantocid', 'Pan 40', 'Pantop', 'Protonix'],
            'ranitidine': ['Rantac', 'Zantac'],
            'aspirin': ['Ecosprin', 'Disprin', 'ASA'],
            'metformin': ['Metformin', 'Glycomet', 'Glucophage'],
            'losartan': ['Losar', 'Repace', 'Cozaar'],
            'telmisartan': ['Telma', 'Telmisat', 'Telsar'],
            'amlodipine': ['Amlodipine', 'Amlopin', 'Norvasc'],
            'atorvastatin': ['Lipitor', 'Atocor', 'Tonact'],
            'allopurinol': ['Zyloric', 'Aloprim']
        }

        for salt, brands in mock_medicines.items():
            if query in salt.lower():
                matched_salt = salt
                results = brands
                break
            for brand in brands:
                if query in brand.lower():
                    matched_salt = salt
                    matched_brand = brand
                    results = brands
                    break
            if results:
                break

    return jsonify({
        'matched_salt': matched_salt,
        'matched_brand': matched_brand,
        'results': results
    })

@app.route('/download-prescription/<filename>')
def download_prescription(filename):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']

    conn = get_db_connection()
    prescription = conn.execute(
        "SELECT * FROM orders WHERE user_id = ? AND prescription_filename = ?",
        (user_id, filename)
    ).fetchone()
    conn.close()

    if not prescription:
        return "Access denied", 403

    return send_from_directory(
        os.path.join('uploads', 'prescriptions'),
        filename,
        as_attachment=True
    )

# Flask-Mail Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'healthcart.notify@gmail.com'   # Replace with your Gmail
app.config['MAIL_PASSWORD'] = 'azwbflitkhykjsvk'  # Replace with generated password
app.config['MAIL_DEFAULT_SENDER'] = ('HealthCart Notifications', 'healthcart.notify@gmail.com')

mail = Mail(app)

# ---------- MAIN ---------- #

if __name__ == '__main__':
    app.run(debug=True, port=5003)
