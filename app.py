from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, datetime

classFees = {
    "Play Group": 900, "Nursery": 950, "LKG": 1000, "UKG": 1050,
    "I": 1250, "II": 1300, "III": 1350, "IV": 1400, "V": 1500,
    "VI": 1650, "VII": 1800, "VIII": 2100, "IX": 2400, "X": 2700
}

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change for your setup

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

class User(UserMixin):
    def __init__(self, id, username, role):
        self.id = id
        self.username = username
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    c.execute('SELECT user_id, username, role FROM user WHERE user_id = ?', (user_id,))
    user = c.fetchone()
    conn.close()
    if user:
        return User(user[0], user[1], user[2])
    return None

def init_db():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    # User Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS user (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    # Student Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class TEXT,
            section TEXT,
            roll_no TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            admission_no TEXT,
            fathers_name TEXT,
            mothers_name TEXT,
            date_of_birth TEXT,
            mobile_no TEXT,
            alternate_mobile_no TEXT,
            address TEXT,
            blood_group TEXT,
            house TEXT,
            gender TEXT,
            admission_date TEXT,
            religion TEXT,
            social_category TEXT,
            UNIQUE (class, section, roll_no)
        )
    ''')
    # Fees Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS fees (
            fee_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_no INTEGER,
            fee_date DATE,
            session TEXT,
            class TEXT,
            section TEXT,
            roll_no TEXT,
            student_name TEXT,
            month TEXT,
            monthly_fee REAL,
            monthly_discount REAL,
            back_dues REAL,
            total_amount REAL,
            total_discount REAL,
            final_amount REAL,
            paid_amount REAL,
            balance_amount REAL
        )
    ''')
    # Student Attendance Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS student_attendance (
            attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            attendance_date TEXT,
            status TEXT,
            FOREIGN KEY(student_id) REFERENCES student(id)
        )
    ''')
    # Staff Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS staff (
            staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            designation TEXT,
            mobile_no TEXT,
            address TEXT,
            date_of_joining TEXT,
            department TEXT,
            gender TEXT
        )
    ''')
    # Staff Attendance Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS staff_attendance (
            attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id INTEGER,
            attendance_date TEXT,
            status TEXT,
            FOREIGN KEY(staff_id) REFERENCES staff(staff_id)
        )
    ''')
    conn.commit()
    conn.close()

def get_session_from_date(date_str):
    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
    year = date_obj.year
    month = date_obj.month
    return f"{year}-{str(year+1)[-2:]}" if month >= 4 else f"{year-1}-{str(year)[-2:]}"

def format_indian_number(amount):
    # Format number with Indian commas and 2 decimals
    try:
        number = float(amount)
    except (ValueError, TypeError):
        return amount  # fallback if not a number
    s = f"{number:.2f}"  # Format with 2 decimals always
    if '.' in s:
        int_part, dec_part = s.split('.')
    else:
        int_part, dec_part = s, ''
    r = int_part[::-1]
    parts = [r[:3]]
    r = r[3:]
    while r:
        parts.append(r[:2])
        r = r[2:]
    formatted_int = ','.join(parts)[::-1]
    return f"{formatted_int}.{dec_part}"

# Register the filter
app.jinja_env.filters['inr_format'] = format_indian_number

def admin_required(f):
    from functools import wraps
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'admin':
            return "Access denied: Admins only", 403
        return f(*args, **kwargs)
    return decorated_function

def ensure_admin():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM user WHERE username = ?", ('school',))
    if c.fetchone()[0] == 0:
        username = "school"
        password = "kipschool2021"  # Set your first admin password
        password_hash = generate_password_hash(password)
        role = 'admin'    # <-- Make sure this is exactly 'admin'
        c.execute("INSERT INTO user (username, password_hash, role) VALUES (?, ?, ?)", (username, password_hash, role))
        print("Admin user created: username='school', password='kipschool2021'")
    else:
        # Update role to admin for safety
        c.execute("UPDATE user SET role = 'admin' WHERE username = ?", ('school',))
        conn.commit()
        print("Existing user 'school' set to admin role")
    conn.close()

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('school.db')
        c = conn.cursor()
        c.execute('SELECT user_id, password_hash, role FROM user WHERE username = ?', (username,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user[1], password):
            user_obj = User(user[0], username, user[2])
            login_user(user_obj)
            flash("Logged in successfully!")
            return redirect(url_for('students'))
        flash("Invalid username or password")
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully!")
    return redirect(url_for('login'))

@app.route('/', methods=['GET', 'POST'])
@login_required
@admin_required
def students():
    if request.method == 'POST':
        class_name = request.form['class']
        section = request.form['section']
        roll_no = request.form['roll_no']
        name = request.form['name']
        admission_no = request.form['admission_no']
        fathers_name = request.form['fathers_name']
        mothers_name = request.form['mothers_name']
        date_of_birth = request.form['date_of_birth']
        mobile_no = request.form['mobile_no']
        alternate_mobile_no = request.form.get('alternate_mobile_no', '')
        address = request.form['address']
        blood_group = request.form['blood_group']
        house = request.form['house']
        gender = request.form['gender']
        admission_date = request.form['admission_date']
        religion = request.form['religion']
        social_category = request.form['social_category']
        conn = sqlite3.connect('school.db')
        c = conn.cursor()
        c.execute('''
            INSERT INTO student (class, section, roll_no, name, admission_no, fathers_name, mothers_name, 
            date_of_birth, mobile_no, alternate_mobile_no, address, blood_group, house,
            gender, admission_date, religion, social_category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (class_name, section, roll_no, name, admission_no, fathers_name, mothers_name, 
              date_of_birth, mobile_no, alternate_mobile_no, address, blood_group, house, 
              gender, admission_date, religion, social_category))
        conn.commit()
        conn.close()
        return redirect('/')
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    c.execute('SELECT * FROM student')
    students_list = c.fetchall()
    conn.close()
    return render_template('students.html', students=students_list)

@app.route('/fees', methods=['GET', 'POST'])
@login_required
def fees():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()

    from datetime import datetime, date

    if request.method == 'POST':
        bill_no = request.form['bill_no']
        fee_date = request.form['fee_date']
        session = request.form['session']
        class_name = request.form['class']
        section = request.form['section']
        roll_no = request.form['roll_no']
        student_name = request.form['student_name']
        month = request.form['month']

        monthly_fee = float(request.form['monthly_fee']) if month.strip() else 0.0
        monthly_discount = float(request.form['monthly_discount'])
        paid_amount = float(request.form['paid_amount'])
        total_discount = float(request.form['total_discount'])
        back_dues = float(request.form['back_dues'])  # passed from dues_report logic

        total_amount = monthly_fee + back_dues
        final_amount = total_amount - total_discount
        balance_amount = final_amount - paid_amount

        c.execute('''
            INSERT INTO fees (bill_no, fee_date, session, class, section, roll_no, student_name, month,
                             monthly_fee, monthly_discount, back_dues, total_amount, total_discount,
                             final_amount, paid_amount, balance_amount)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (bill_no, fee_date, session, class_name, section, roll_no,
              student_name, month, monthly_fee, monthly_discount, back_dues,
              total_amount, total_discount, final_amount, paid_amount, balance_amount))
        conn.commit()
        conn.close()
        return redirect('/fees')

    # GET request to show form
    c.execute('SELECT MAX(bill_no) FROM fees')
    last_bill = c.fetchone()[0]
    bill_no = (last_bill + 1) if last_bill else 1

    c.execute('SELECT * FROM fees ORDER BY fee_date DESC')
    fees_list = c.fetchall()

    c.execute('SELECT DISTINCT class FROM student ORDER BY class')
    class_list = [row[0] for row in c.fetchall()]

    class_name = request.args.get('class', '')
    section = request.args.get('section', '')
    roll_no = request.args.get('roll_no', '')

    back_dues = 0.0
    auto_month = ""

    if class_name and section and roll_no:
        # Fetch last fee record
        c.execute('''
            SELECT balance_amount, fee_date FROM fees
            WHERE class=? AND section=? AND roll_no=?
            ORDER BY fee_date DESC LIMIT 1
        ''', (class_name, section, roll_no))
        record = c.fetchone()

        today = datetime.today()
        month_names = ["January", "February", "March", "April", "May", "June",
                       "July", "August", "September", "October", "November", "December"]
        current_month_str = month_names[today.month - 1]

        if record:
            last_balance = record[0]
            last_fee_date = datetime.strptime(record[1], '%Y-%m-%d')

            # Determine if bill generated in current month
            if last_fee_date.year == today.year and last_fee_date.month == today.month:
                auto_month = "Blank"  # blank month select
            else:
                # Calculate dues including missed months (custom logic outside old formula)
                session_start = 4  # April
                last_paid_month = last_fee_date.month

                missed_months = today.month - last_paid_month  # simple month diff within same year assumed
                if missed_months < 0:
                    missed_months = 0

                auto_month = current_month_str

    conn.close()
    today_date = date.today().strftime('%Y-%m-%d')

    return render_template('fees.html', bill_no=bill_no, fees=fees_list, today=today_date,
                           class_list=class_list, back_dues=back_dues, auto_month=auto_month)


@app.route('/dues_report', methods=['GET'])
def dues_report():
    conn = sqlite3.connect('school.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    selected_class = request.args.get('class', '').strip()
    selected_section = request.args.get('section', '').strip()
    search_roll_no = request.args.get('roll_no', '').strip()
    search_name = request.args.get('name', '').strip()

    where_clauses = []
    params = []

    if selected_class:
        where_clauses.append("class = ?")
        params.append(selected_class)
    if selected_section:
        where_clauses.append("section = ?")
        params.append(selected_section)
    if search_roll_no:
        where_clauses.append("roll_no = ?")
        params.append(search_roll_no)
    if search_name:
        where_clauses.append("name LIKE ?")
        params.append(f"%{search_name}%")

    students_query = "SELECT class, section, roll_no, name FROM student"
    if where_clauses:
        students_query += " WHERE " + " AND ".join(where_clauses)
    students_query += " ORDER BY class, section, roll_no"

    c.execute(students_query, params)
    students = c.fetchall()

    from collections import defaultdict
    student_fees = defaultdict(list)
    c.execute('SELECT class, section, roll_no, balance_amount, month, fee_date FROM fees')
    fees_raw = c.fetchall()
    for fr in fees_raw:
        student_fees[(fr['class'], fr['section'], fr['roll_no'])].append({
            'balance': fr['balance_amount'], 'month': fr['month'], 'fee_date': fr['fee_date']
        })

    month_map = {
        "April": 4, "May": 5, "June": 6, "July": 7, "August": 8, "September": 9,
        "October": 10, "November": 11, "December": 12,
        "January": 1, "February": 2, "March": 3
    }

    today = datetime.today()
    session_start = 4  # April

    dues_data = []
    overall_total = 0.0

    for student in students:
        class_name, section, roll_no, name = student['class'], student['section'], student['roll_no'], student['name']
        key = (class_name, section, roll_no)

        last_fee = None
        if student_fees.get(key):
            last_fee = max(student_fees.get(key), key=lambda x: x['fee_date'] or '')

        # Determine dues based on bill in current month or not
        if last_fee:
            fee_date = datetime.strptime(last_fee['fee_date'], '%Y-%m-%d')
            if fee_date.year == today.year and fee_date.month == today.month:
                dues = last_fee['balance']
            else:
                missed_months = max(0, today.month - datetime.strptime(last_fee['fee_date'], '%Y-%m-%d').month)
                dues = sum(f['balance'] for f in student_fees.get(key, [])) + missed_months * classFees.get(class_name, 0)
        else:
            missed_months = max(0, today.month - session_start + 1)
            dues = missed_months * classFees.get(class_name, 0)

        dues = round(dues, 2)
        overall_total += dues
        final_dues = overall_total
        if last_fee and datetime.strptime(last_fee['fee_date'], '%Y-%m-%d').year == today.year and datetime.strptime(last_fee['fee_date'], '%Y-%m-%d').month == today.month:
           back_dues = dues
        else:
            back_dues = dues - classFees.get(class_name, 0)
        if back_dues < 0:
            back_dues = 0


        dues_data.append({
            'class': class_name,
            'section': section,
            'roll_no': roll_no,
            'name': name,
            'dues': dues,
            'back_dues': back_dues
        })

    conn.close()

    from collections import defaultdict
    classwise = defaultdict(list)
    class_totals = defaultdict(float)
    for d in dues_data:
        class_sec = f"{d['class']}-{d['section']}"
        classwise[class_sec].append(d)
        class_totals[class_sec] += d['dues']

    if today.month >= 4:
        latest_session = f"{today.year}-{str(today.year + 1)[-2:]}"
    else:
        latest_session = f"{today.year - 1}-{str(today.year)[-2:]}"
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    current_month_name = month_names[today.month - 1]

    return render_template(
        'dues_report.html',
        classwise=classwise,
        class_totals=class_totals,
        overall_total=overall_total,
        latest_session=latest_session,
        updated_months=[current_month_name],
        request=request
    )

@app.route('/student_attendance', methods=['GET', 'POST'])
@login_required
def student_attendance():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    if request.method == 'POST':
        data = (
            request.form['student_id'],
            request.form['attendance_date'],
            request.form['status']
        )
        c.execute('''
            INSERT INTO student_attendance (student_id, attendance_date, status)
            VALUES (?, ?, ?)
        ''', data)
        conn.commit()
        conn.close()
        return redirect('/student_attendance')
    c.execute('SELECT sa.attendance_id, s.name, sa.attendance_date, sa.status FROM student_attendance sa JOIN student s ON sa.student_id = s.id')
    attendance_list = c.fetchall()
    c.execute('SELECT id, name FROM student')
    students = c.fetchall()
    conn.close()
    return render_template('student_attendance.html', attendance=attendance_list, students=students)

@app.route('/staff', methods=['GET', 'POST'])
@login_required
def staff():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    if request.method == 'POST':
        data = (
            request.form['name'],
            request.form['designation'],
            request.form['mobile_no'],
            request.form['address'],
            request.form['date_of_joining'],
            request.form['department'],
            request.form['gender']
        )
        c.execute('''
            INSERT INTO staff (name, designation, mobile_no, address, date_of_joining, department, gender)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', data)
        conn.commit()
        conn.close()
        return redirect('/staff')
    c.execute('SELECT * FROM staff')
    staff_list = c.fetchall()
    conn.close()
    return render_template('staff.html', staff=staff_list)

@app.route('/staff_attendance', methods=['GET', 'POST'])
@login_required
def staff_attendance():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    if request.method == 'POST':
        data = (
            request.form['staff_id'],
            request.form['attendance_date'],
            request.form['status']
        )
        c.execute('''
            INSERT INTO staff_attendance (staff_id, attendance_date, status)
            VALUES (?, ?, ?)
        ''', data)
        conn.commit()
        conn.close()
        return redirect('/staff_attendance')
    c.execute('SELECT sa.attendance_id, s.name, sa.attendance_date, sa.status FROM staff_attendance sa JOIN staff s ON sa.staff_id = s.staff_id')
    attendance_list = c.fetchall()
    c.execute('SELECT staff_id, name FROM staff')
    staff = c.fetchall()
    conn.close()
    return render_template('staff_attendance.html', attendance=attendance_list, staff=staff)

@app.route('/get_student_name', methods=['POST'])
@login_required
def get_student_name():
    data = request.get_json()
    class_ = data['class']
    section = data['section']
    roll_no = data['roll_no']
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    c.execute("SELECT name FROM student WHERE class=? AND section=? AND roll_no=?", (class_, section, roll_no))
    row = c.fetchone()
    conn.close()
    return jsonify({'student_name': row[0] if row else ''})

@app.route('/edit_dues/<class_name>/<section>/<roll_no>', methods=['GET', 'POST'])
@login_required
def edit_dues(class_name, section, roll_no):
    conn = sqlite3.connect('school.db')
    c = conn.cursor()

    if request.method == 'POST':
        new_dues = float(request.form['total_dues'])
        c.execute('''
            SELECT fee_id FROM fees
            WHERE class=? AND section=? AND roll_no=?
            ORDER BY fee_date DESC LIMIT 1
        ''', (class_name, section, roll_no))
        record = c.fetchone()
        if record:
            fee_id = record[0]
            c.execute('UPDATE fees SET balance_amount=? WHERE fee_id=?', (new_dues, fee_id))
            conn.commit()
            flash("Dues updated!")
        else:
            flash("No fee record found!")
        conn.close()
        return redirect(url_for('dues_report'))

    c.execute('''
        SELECT balance_amount FROM fees
        WHERE class=? AND section=? AND roll_no=?
        ORDER BY fee_date DESC LIMIT 1
    ''', (class_name, section, roll_no))
    result = c.fetchone()
    total_dues = result[0] if result else 0.0
    conn.close()

    return render_template('edit_dues.html',
                           class_name=class_name,
                           section=section,
                           roll_no=roll_no,
                           total_dues=total_dues)

@app.route('/get_last_balance', methods=['POST'])
def get_last_balance():
    data = request.get_json()
    class_ = data.get('class')
    section = data.get('section')
    roll_no = data.get('roll_no')
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    c.execute('''
        SELECT balance_amount FROM fees
        WHERE class=? AND section=? AND roll_no=?
        ORDER BY fee_date DESC LIMIT 1
    ''', (class_, section, roll_no))
    row = c.fetchone()
    conn.close()
    return jsonify({'back_dues': float(row[0]) if row else 0})

@app.route('/get_dues_amount', methods=['POST'])
@login_required
def get_dues_amount():
    data = request.get_json()
    class_name = data.get('class')
    section = data.get('section')
    roll_no = data.get('roll_no')

    if not all([class_name, section, roll_no]):
        return jsonify({'error': 'Missing parameters'}), 400

    conn = sqlite3.connect('school.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute('SELECT * FROM student WHERE class=? AND section=? AND roll_no=?',
              (class_name, section, roll_no))
    student = c.fetchone()
    if not student:
        conn.close()
        return jsonify({'error': 'Student not found'}), 404

    c.execute('SELECT balance_amount, fee_date FROM fees WHERE class=? AND section=? AND roll_no=?',
              (class_name, section, roll_no))
    fees_records = c.fetchall()

    today = datetime.today()
    session_start = 4  # April
    dues = 0.0

    if fees_records:
        latest_fee = max(fees_records, key=lambda x: x['fee_date'] or '')
        fee_date = datetime.strptime(latest_fee['fee_date'], '%Y-%m-%d')

        if fee_date.year == today.year and fee_date.month == today.month:
            dues = latest_fee['balance_amount']
        else:
            missed_months = max(0, today.month - fee_date.month)
            dues = sum(r['balance_amount'] for r in fees_records) + missed_months * classFees.get(class_name, 0)
    else:
        missed_months = max(0, today.month - session_start + 1)
        dues = missed_months * classFees.get(class_name, 0)

    dues = round(dues, 2)

    # Calculate back dues as per your logic
    if fee_date.year == today.year and fee_date.month == today.month:
        back_dues = dues
    else:
        back_dues = dues - classFees.get(class_name, 0)
        if back_dues < 0:
            back_dues = 0

    conn.close()

    return jsonify({
        'dues': dues,
        'back_dues': back_dues,
        'bill_generated_this_month': fee_date.year == today.year and fee_date.month == today.month
    })

if __name__ == '__main__':
    init_db()
    ensure_admin()
    app.run(host='0.0.0.0', port=5000, debug=True)
