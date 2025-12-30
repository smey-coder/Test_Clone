from flask import Flask, render_template, request, session, redirect, url_for
import sqlite3
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_session'  # កូដសម្ងាត់សម្រាប់ Session

# --- ការកំណត់ EMAIL របស់អ្នក ---
SENDER_EMAIL = "sanreaksmey01@gmail.com"
SENDER_PASSWORD = "wzlirbkozkmcclml"  # App Password របស់អ្នក

# --- ផ្នែក DATABASE (SQLite) ---
def init_db():
    conn = sqlite3.connect('otp.db')
    c = conn.cursor()
    # បង្កើត Table ដែលមាន username, password, email និង otp
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (email TEXT PRIMARY KEY, username TEXT, password TEXT, otp TEXT)''')
    conn.commit()
    conn.close()

# ហៅ function បង្កើត database ពេល run កូដដំបូង
init_db()

# --- មុខងារបង្កើតលេខកូដ OTP ---
def generate_otp():
    return str(random.randint(100000, 999999)) # លេខ 6 ខ្ទង់

# --- មុខងារផ្ញើ EMAIL ---
def send_email_otp(receiver_email, otp):
    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = receiver_email
        msg['Subject'] = "Verification Code"

        # អត្ថបទក្នុង Email
        body = f"សួស្តី,\n\nលេខកូដសម្ងាត់របស់អ្នកគឺ: {otp}\n\nសូមកុំចែករំលែកលេខកូដនេះទៅអ្នកផ្សេង។"
        msg.attach(MIMEText(body, 'plain'))

        # ភ្ជាប់ទៅ Gmail Server
        server = smtplib.SMTP('smtp.gmail.com', 465)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        text = msg.as_string()
        server.sendmail(SENDER_EMAIL, receiver_email, text)
        server.quit()
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

# --- ROUTES (ផ្លូវដើររបស់ Website) ---

# 1. ទំព័រដើម (Register Form)
@app.route('/')
def home():
    return render_template('index.html')

# 2. ទទួលទិន្នន័យពី Form -> Save -> Send Email
@app.route('/send_otp', methods=['POST'])
def send_otp():
    # ទទួលទិន្នន័យពី Form HTML
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    
    # បង្កើត OTP ថ្មី
    otp = generate_otp()

    # Save ចូល Database
    try:
        conn = sqlite3.connect('otp.db')
        c = conn.cursor()
        # REPLACE នឹងដាក់ទិន្នន័យថ្មីចូល បើ Email មានរួចហើយ
        c.execute("REPLACE INTO users (email, username, password, otp) VALUES (?, ?, ?, ?)", 
                  (email, username, password, otp))
        conn.commit()
        conn.close()
    except Exception as e:
        return f"Database Error: {e}"

    # ផ្ញើ Email
    if send_email_otp(email, otp):
        session['email'] = email # ទុក Email ក្នុង Session
        return redirect(url_for('verify_page'))
    else:
        return "<h1>បរាជ័យ!</h1><p>មិនអាចផ្ញើ Email បានទេ។ សូមពិនិត្យមើល Internet របស់អ្នក។</p>"

# 3. បង្ហាញទំព័រ Verify OTP
@app.route('/verify')
def verify_page():
    if 'email' not in session:
        return redirect(url_for('home'))
    return render_template('verify.html')

# 4. ពិនិត្យមើល OTP ដែល user បញ្ចូល
@app.route('/verify_otp', methods=['POST'])
def verify_otp():
    user_otp = request.form.get('otp_code')
    email = session.get('email')

    if not email:
        return redirect(url_for('home'))

    conn = sqlite3.connect('otp.db')
    c = conn.cursor()
    # ទាញយកឈ្មោះ និង OTP មកផ្ទៀងផ្ទាត់
    c.execute("SELECT username, otp FROM users WHERE email=?", (email,))
    result = c.fetchone()
    conn.close()

    if result:
        db_username = result[0]
        db_otp = result[1]
        
        if db_otp == user_otp:
            # ជោគជ័យ -> បង្ហាញទំព័រ success.html
            return render_template('success.html', username=db_username, email=email)
        else:
            # បរាជ័យ -> បង្ហាញទំព័រ verify.html វិញជាមួយសារ Error
            return render_template('verify.html', message="លេខកូដមិនត្រឹមត្រូវ! សូមព្យាយាមម្តងទៀត។")
    else:
        return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)