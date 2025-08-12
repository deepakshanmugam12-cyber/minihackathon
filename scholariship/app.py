from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename
from pymongo import MongoClient
from bson.objectid import ObjectId
import os

app = Flask(__name__)
app.secret_key = "secretkey"
app.config['UPLOAD_FOLDER'] = 'uploads'

# ===== MongoDB Connection =====
client = MongoClient("mongodb+srv://deep:deepak123@cluster0.pvmxktm.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")  # Change to Atlas URI if needed
db = client["scholarship_app"]  # Database name
users_col = db["users"]
applications_col = db["applications"]

@app.route('/')
def index():
    return render_template('index.html')

# ===== Register =====
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = 'student'

        if users_col.find_one({"username": username}):
            return "Username already exists"

        users_col.insert_one({"username": username, "password": password, "role": role})
        return redirect(url_for('login'))

    return render_template('register.html')

# ===== Login =====
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = users_col.find_one({"username": username, "password": password})
        if user:
            session['user_id'] = str(user["_id"])
            session['username'] = user["username"]
            session['role'] = user["role"]
            if user["role"] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            return "Invalid credentials"
    return render_template('login.html')

# ===== Student Dashboard =====
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    apps = list(applications_col.find({"user_id": session['user_id']}))
    return render_template('dashboard.html', apps=apps)

# ===== Apply for Scholarship =====
@app.route('/apply', methods=['GET', 'POST'])
def apply():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect(url_for('login'))

    if request.method == 'POST':
        scholarship_name = request.form['scholarship_name']
        file = request.files['document']
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        applications_col.insert_one({
            "user_id": session['user_id'],
            "scholarship_name": scholarship_name,
            "status": "Pending",
            "document": filename
        })

        return redirect(url_for('dashboard'))
    return render_template('apply.html')

# ===== Admin Dashboard =====
@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    apps = list(applications_col.find())
    for app_data in apps:
        user = users_col.find_one({"_id": ObjectId(app_data["user_id"])})
        app_data["username"] = user["username"] if user else "Unknown"
    return render_template('admin_dashboard.html', apps=apps)

# ===== Approve Application =====
@app.route('/approve/<app_id>')
def approve(app_id):
    if session.get('role') == 'admin':
        applications_col.update_one({"_id": ObjectId(app_id)}, {"$set": {"status": "Approved"}})
    return redirect(url_for('admin_dashboard'))

# ===== Reject Application =====
@app.route('/reject/<app_id>')
def reject(app_id):
    if session.get('role') == 'admin':
        applications_col.update_one({"_id": ObjectId(app_id)}, {"$set": {"status": "Rejected"}})
    return redirect(url_for('admin_dashboard'))

# ===== Serve Uploaded Files =====
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ===== Logout =====
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
    app.run(debug=True)
