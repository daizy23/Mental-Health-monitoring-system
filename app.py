# app.py
# app.py (Top Section)
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta  # <-- ADD timedelta HERE

app = Flask(__name__)
app.secret_key = 'super_secret_machine_learning_key'

# --- STRICT SECURITY SETTINGS ---
# 1. Ensure cookies are deleted when the browser closes
app.config['SESSION_PERMANENT'] = False 
# 2. Force an automatic logout after 30 minutes of inactivity
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30) 

# --- DATABASE CONFIGURATION ---
# (Keep your existing database code here...)

app = Flask(__name__)
app.secret_key = 'super_secret_machine_learning_key'

# --- DATABASE CONFIGURATION ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mental_health.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- DATABASE MODELS (TABLES) ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    # This links the user to their assessment history
    assessments = db.relationship('Assessment', backref='user', lazy=True)

class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    quiz_score = db.Column(db.Integer, nullable=False)
    typing_speed = db.Column(db.Float, nullable=False)
    result = db.Column(db.String(50), nullable=False)

# Create the database file when the app starts
with app.app_context():
    db.create_all()

# --- AUTHENTICATION ROUTES ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        age = request.form.get('age')
        gender = request.form.get('gender')
        email = request.form.get('email')
        password = request.form.get('password')

        # Check if user already exists
        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email address already exists. Please login.', 'danger')
            return redirect(url_for('login'))

        # Create new user and hash the password
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(name=name, age=age, gender=gender, email=email, password=hashed_password)
        
        db.session.add(new_user)
        db.session.commit()

        flash('Successfully registered! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        # Check if user exists and password matches
        if user and check_password_hash(user.password, password):
            # --- SECURITY UPGRADE ---
            session.permanent = True  # Activates the 30-minute timer
            
            session['user_id'] = user.id
            session['user_name'] = user.name
            flash('Successfully logged in!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Login failed. Check your email and password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

# --- DASHBOARD & CORE ROUTES ---
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Session expired. Please log in again.', 'danger')
        return redirect(url_for('login'))
    
    current_user = User.query.get(session['user_id'])
    history = Assessment.query.filter_by(user_id=current_user.id).order_by(Assessment.date.desc()).all()
    
    # --- SECURITY UPGRADE: Prevent browser caching ---
    response = app.make_response(render_template('dashboard.html', user=current_user, history=history))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/')
def home():
    # We removed the forced redirect! Everyone sees the homepage first now.
    return render_template('index.html')
    
    # If they are NOT logged in, make the login page the first thing they see!
    return redirect(url_for('login'))

@app.route('/questionnaire', methods=['GET', 'POST'])
def questionnaire():
    if request.method == 'POST':
        q1 = int(request.form.get('q1', 0))
        q2 = int(request.form.get('q2', 0))
        q3 = int(request.form.get('q3', 0))
        session['quiz_score'] = q1 + q2 + q3
        return redirect(url_for('qa'))
    return render_template('questionnaire.html')

@app.route('/qa')
def qa():
    return render_template('qa.html')

@app.route('/process_typing_data', methods=['POST'])
def process_typing_data():
    typing_data = request.get_json()
    quiz_score = session.get('quiz_score', 0)
    typing_speed = typing_data.get('speed', 0)
    
    # 1. Print it to your terminal so you can verify it is working!
    print("--- NEW ASSESSMENT RECEIVED ---")
    print(f"Quiz Score: {quiz_score}")
    print(f"Typing Speed: {typing_speed} chars/sec")
    print(f"Backspaces: {typing_data.get('backspaces', 0)}")
    print(f"Pauses: {typing_data.get('pauses', 0)}")
    
    # Dummy ML Logic
    if quiz_score >= 6 or typing_speed < 1.5:
        prediction = "High emotional distress"
    elif quiz_score >= 3:
        prediction = "Moderate stress"
    else:
        prediction = "Normal / Low stress"
        
    # 2. Save ALL the data to the session so the result page can see it
    session['final_result'] = prediction
    session['final_speed'] = typing_speed
    session['final_score'] = quiz_score
    
    # --- Save to Database if user is logged in! ---
    if 'user_id' in session:
        new_assessment = Assessment(
            user_id=session['user_id'],
            quiz_score=quiz_score,
            typing_speed=typing_speed,
            result=prediction
        )
        db.session.add(new_assessment)
        db.session.commit()

    return jsonify({"status": "success", "redirect_url": url_for('result')})

@app.route('/result')
def result():
    # 3. Grab everything from the session to send to the HTML page
    final_status = session.get('final_result', 'Unknown')
    final_speed = session.get('final_speed', 0)
    final_score = session.get('final_score', 0)
    
    return render_template('result.html', status=final_status, speed=final_speed, score=final_score)
if __name__ == '__main__':
    app.run(debug=True)