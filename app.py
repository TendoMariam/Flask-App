
import sqlite3

def get_db():
    return sqlite3.connect('database.db')


from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret"

def get_db():
    return sqlite3.connect('database.db')

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        ).fetchone()

        if user:
            session['user_id'] = user[0]
            session['role'] = user[3]
            return redirect('/dashboard')

    return render_template('login.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect('/')

    db = get_db()

    # Check active session
    active = db.execute(
        "SELECT * FROM attendance WHERE user_id=? AND clock_out IS NULL",
        (session['user_id'],)
    ).fetchone()

    if request.method == 'POST':
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        if not active:
            db.execute(
                "INSERT INTO attendance (user_id, clock_in) VALUES (?, ?)",
                (session['user_id'], now)
            )
        else:
            db.execute(
                "UPDATE attendance SET clock_out=? WHERE id=?",
                (now, active[0])
            )

        db.commit()
        return redirect('/dashboard')

    logs = db.execute(
        "SELECT * FROM attendance WHERE user_id=?",
        (session['user_id'],)
    ).fetchall()

    return render_template('dashboard.html', active=active, logs=logs)

@app.route('/admin')
def admin():
    if session.get('role') != 'admin':
        return redirect('/dashboard')

    db = get_db()

    users = db.execute("SELECT * FROM users").fetchall()
    active = db.execute(
        "SELECT * FROM attendance WHERE clock_out IS NULL"
    ).fetchall()

    return render_template('admin.html', users=users, active=active)


from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'secret_key_for_session'

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    if 'user_id' in session:
        return render_template('dashboard.html', name=session['username'])
    return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db_connection()
        user = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                          (username, password)).fetchone()
        db.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/')
        return "Invalid login!"
    
    return '''
        <form method="post">
            Username: <input type="text" name="username"><br>
            Password: <input type="password" name="password"><br>
            <input type="submit" value="Login">
        </form>
    '''

@app.route('/clock_in')
def clock_in():
    if 'user_id' in session:
        db = get_db_connection()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.execute('INSERT INTO attendance (user_id, clock_in) VALUES (?, ?)', 
                   (session['user_id'], now))
        db.commit()
        db.close()
        return f"Clocked in at {now}! <a href='/'>Back</a>"
    return redirect('/login')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)

import csv
from flask import send_file
import io

@app.route('/export_csv')
def export_csv():
    if session.get('role') != 'admin':
        return redirect('/dashboard')

    db = get_db()
    data = db.execute('SELECT * FROM attendance').fetchall()

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'User ID', 'Clock In', 'Clock Out'])
    for row in data:
        writer.writerow(row)

    output.seek(0)
    
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype='text/csv',
        as_attachment=True,
        download_name='attendance.csv'
    )
import csv
import io
from flask import make_response

# ... (keep your existing code and get_db_connection function) ...

@app.route('/export_csv')
def export_csv():
    # 1. Fetch all attendance records from the database
    db = get_db_connection()
    query = '''
        SELECT users.username, attendance.clock_in, attendance.clock_out 
        FROM attendance 
        JOIN users ON users.id = attendance.user_id
    '''
    records = db.execute(query).fetchall()
    db.close()

    # 2. Create an in-memory string buffer for the CSV data
    si = io.StringIO()
    cw = csv.writer(si)
    
    # 3. Write the Header Row
    cw.writerow(['Username', 'Clock In Time', 'Clock Out Time'])
    
    # 4. Write the Data Rows
    for row in records:
        cw.writerow([row['username'], row['clock_in'], row['clock_out']])

    # 5. Create the response and set the headers for download
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=attendance_report.csv"
    output.headers["Content-type"] = "text/csv"
    
    return output