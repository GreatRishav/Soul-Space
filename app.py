import google.generativeai as genai
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from mysql.connector import errorcode
import requests
import traceback
from datetime import datetime
import logging
import os

# Set up logging for better error visibility
logging.basicConfig(level=logging.INFO)

# ------------------- Questionnaire -------------------
QUESTIONS = [
    "On a scale of 1-5, how would you rate your daily mood?",
    "How would you describe your current stress level?",
    "On a scale of 1-5, how would you rate your sleep quality?",
    "How would you describe your energy levels on a typical day?",
    "How often do you feel anxious?",
    "When you feel stressed, how do you typically cope?",
    "How often do you feel connected to others?",
    "On a scale of 1-5, how would you rate your self-esteem or self-worth?",
    "How often have you lost interest in activities you normally enjoy?",
    "How would you rate your ability to focus and concentrate?",
    "How often do you find yourself worrying about the future?",
    "On a scale of 1-5, how would you rate your overall physical health?",
    "How much stress do you feel about your financial situation?",
    "In the past two weeks, how often have you felt down, depressed, or hopeless?",
    "Do you feel you have a strong support system?",
    "How often have you felt overwhelmed or unable to cope with everything you need to do?",
    "How often do you practice mindfulness or meditation?",
    "How often do you exercise or engage in physical activity?",
    "Have you experienced any significant life changes recently?",
    "On a scale of 1-5, how would you rate your overall sense of well-being?"
]

# ------------------- Flask Config -------------------
app = Flask(__name__)
app.secret_key = "super_secret_key_here"

# MySQL Config
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '1234'
app.config['MYSQL_DB'] = 'tmsl_student'

# Gemini Config
genai.configure(api_key="AIzaSyA_Xdwx-APH7UjF8AhcMC6KxSe1mA189VE")

# Mail Config
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'durga12312a@gmail.com'
app.config['MAIL_PASSWORD'] = 'YOUR_APP_PASSWORD_HERE'
app.config['MAIL_DEFAULT_SENDER'] = ('SoulSpace', 'durga12312a@gmail.com')
mail = Mail(app)

# YouTube Config
YOUTUBE_API_KEY = "AIzaSyCkWCGM-AU-Jy0-AMPzX8MuUZqtk8lgfUQ"
SEARCH_QUERY = "mental health"

# Counselor Emails (used for login and routing)
COUNSELOR_EMAILS = ["emily.carter@soulspace.com", "rishav@soulspace.com","alex.johnson@mock.com"]

# ------------------- Database Manager Class -------------------
class DBManager:
    """Manages all MySQL database connections and operations."""
    def __init__(self, app_config):
        self.app_config = app_config

    def connect(self):
        try:
            return mysql.connector.connect(
                host=self.app_config['MYSQL_HOST'],
                user=self.app_config['MYSQL_USER'],
                password=self.app_config['MYSQL_PASSWORD'],
                database=self.app_config['MYSQL_DB']
            )
        except mysql.connector.Error as err:
            if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
                logging.error("Database connection failed: Invalid credentials.")
            elif err.errno == errorcode.ER_BAD_DB_ERROR:
                logging.error("Database connection failed: Database does not exist.")
            else:
                logging.error(f"Database connection failed: {err}")
            raise

    def execute_query(self, query, params=None, fetch_one=False, commit=False):
        """A utility function to safely execute a database query."""
        connection = None
        cursor = None
        try:
            connection = self.connect()
            cursor = connection.cursor(dictionary=True)
            cursor.execute(query, params)
            if commit:
                connection.commit()
                return cursor.lastrowid
            if fetch_one:
                return cursor.fetchone()
            return cursor.fetchall()
        except Exception as e:
            logging.error(f"Error executing query: {e}")
            traceback.print_exc()
            return None
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

db_manager = DBManager(app.config)

# ------------------- Helper Functions -------------------
def get_ai_feedback(student_name, answers):
    """Generate AI feedback based on questionnaire answers."""
    answers_text = "\n".join([f"{i+1}. {ans}" for i, ans in enumerate(answers)])
    
    prompt = f"""
    A student named {student_name} has submitted answers to a mental health questionnaire.
    
    Here are the answers:
    {answers_text}
    
    Based on these answers, provide a compassionate, encouraging, and helpful
    response. Frame your feedback in a way that is supportive and non-judgmental.
    Start with a warm greeting, acknowledge their courage in completing the
    questionnaire, and then provide insights. Suggest small, actionable steps
    they can take to improve their well-being.
    
    For example, if their sleep quality is low, you could suggest a relaxing
    bedtime routine. If their stress level is high, you could suggest
    simple breathing exercises. Ensure the tone is empathetic and gentle.
    """
    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        logging.error(f"Gemini API Error: {e}")
        return "Sorry, AI feedback is currently unavailable."

def get_user_by_email(email):
    """Fetches a user record by email."""
    query = "SELECT * FROM users WHERE email=%s"
    return db_manager.execute_query(query, (email,), fetch_one=True)

def get_counselor_details():
    """Fetches a list of all counselors from a mock or real table."""
    # In a real app, this would query a dedicated counselors table.
    # We will simulate this with a hardcoded list for now.
    counselors = [
        {"id": "counselor_dr_emily", "name": "Dr. Emily Carter", "photo": "https://i.pravatar.cc/150?img=1", "specialty": "Anxiety and Stress Management"},
        {"id": "counselor_james_t", "name": "James Thompson", "photo": "https://i.pravatar.cc/150?img=2", "specialty": "Relationship Counseling"},
        {"id": "counselor_sophia_m", "name": "Sophia Martinez", "photo": "https://i.pravatar.cc/150?img=3", "specialty": "Grief Counseling"},
        {"id": "counselor_rishav", "name": "Rishav", "photo": "https://i.pravatar.cc/150?img=4", "specialty": "Burnout and Career Coaching"},
    ]
    return counselors

def get_user_details_from_db(user_id):
    """Fetches user details from the database."""
    query = "SELECT id, name, email FROM users WHERE id=%s"
    return db_manager.execute_query(query, (user_id,), fetch_one=True)

# ------------------- Routes -------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ai-support')
def ai_support():
    """AI Support dashboard for logged in users."""
    user_email = session.get('email')
    username = None
    if user_email:
        user = get_user_by_email(user_email)
        if user:
            username = user['name'] if user.get('name') else "User"
    return render_template('ai_support.html', username=username or "User")

@app.route('/appointments')
def appointments():
    # Pass session data to the template
    user_id = session.get('user_id')
    is_counselor = session.get('is_counselor', False)

    # If the user is a counselor, redirect them to their dedicated dashboard
    if is_counselor:
        return redirect(url_for('counselor_dashboard'))

    return render_template('appointments.html', is_counselor=is_counselor, user_id=user_id)

@app.route('/counselor-dashboard')
def counselor_dashboard():
    """Dedicated dashboard for counselors to view and respond to users."""
    is_counselor = session.get('is_counselor', False)
    user_id = session.get('user_id')

    if not is_counselor:
        # If not a counselor, redirect to the user view
        return redirect(url_for('appointments'))

    # You could fetch actual user conversations here from the database
    return render_template('counselor_dashboard.html', is_counselor=is_counselor, user_id=user_id)

@app.route('/resources')
def resources():
    return render_template('resources.html')

@app.route('/community')
def community():
    return render_template('community.html')

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/register')
def register():
    return render_template('register.html')

@app.route('/login')
def login():
    return render_template('login.html')

# ------------------- API ROUTES -------------------
@app.route('/api/chat', methods=['POST'])
def chat_api():
    """Chat endpoint for Gemini AI support."""
    data = request.get_json()
    user_message = data.get('message', '')
    if not user_message:
        return jsonify({"reply": "No message received."}), 400
    
    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(user_message)
        reply = response.text
        return jsonify({"reply": reply})
    except Exception as e:
        logging.error(f"Gemini error: {e}")
        return jsonify({"reply": "Sorry, something went wrong."}), 500

@app.route('/api/register', methods=['POST'])
def register_api():
    """Register a new user with questionnaire answers."""
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    name = data.get('full_name')
    age = data.get('age')
    college = data.get('college')
    year = data.get('year')
    answers = [ans for ans in data.get('answers', [])]

    if not email or not password or not name or not age or len(answers) != 20:
        return jsonify({"success": False, "message": "All fields and 20 answers are required."}), 400
    if int(age) < 18:
        return jsonify({"success": False, "message": "You must be 18 years or older."}), 400

    hashed_password = generate_password_hash(password)

    try:
        # Check if email is already registered
        user = get_user_by_email(email)
        if user:
            return jsonify({"success": False, "message": "Email already registered."}), 409

        # Insert user into the users table
        user_id = db_manager.execute_query(
            "INSERT INTO users (name, email, password, age, college, year) VALUES (%s,%s,%s,%s,%s,%s)",
            (name, email, hashed_password, age, college, year),
            commit=True
        )
        if user_id is None:
            raise Exception("Failed to get last inserted ID.")

        # Prepare questionnaire answers for insertion
        q_placeholders = ','.join(['%s'] * 20)
        query = f"INSERT INTO questionnaire_results (user_id, q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, q11, q12, q13, q14, q15, q16, q17, q18, q19, q20) VALUES (%s, {q_placeholders})"
        
        db_manager.execute_query(query, (user_id,) + tuple(answers), commit=True)
        
        logging.info(f"User {email} registered successfully with user_id: {user_id}")
        return jsonify({"success": True, "message": "Registration successful. You can now log in."})
    
    except Exception as e:
        logging.error(f"Registration error: {e}")
        return jsonify({"success": False, "message": "Database error during registration."}), 500

@app.route('/api/login', methods=['POST'])
def login_api():
    """Login route with password check."""
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required."}), 400

    user = get_user_by_email(email)
    
    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['email'] = user['email']
        is_counselor = email in COUNSELOR_EMAILS
        session['is_counselor'] = is_counselor
        logging.info(f"User {email} logged in. Is counselor: {is_counselor}")
        return jsonify({"success": True, "message": "Login successful.", "is_counselor": is_counselor})
    else:
        logging.warning(f"Failed login attempt for email: {email}")
        return jsonify({"success": False, "message": "Invalid email or password."}), 401

@app.route('/logout')
def logout():
    """Clear session and logout user."""
    session.clear()
    return redirect(url_for('login'))

@app.route('/api/appointments', methods=['POST'])
def save_appointment():
    """Save appointment and send confirmation email."""
    data = request.get_json()
    try:
        # Save appointment data to a table (requires a new 'appointments' table)
        # db_manager.execute_query(
        #     "INSERT INTO appointments (user_email, counselor_name, date, time) VALUES (%s, %s, %s, %s)",
        #     (data['email'], data['counselor'], data['date'], data['time']),
        #     commit=True
        # )

        msg = Message(
            subject="New Appointment Booking",
            recipients=["your_email@gmail.com"]
        )
        msg.body = (
            f"📅 New Appointment Request:\n\n"
            f"Name: {data['name']}\n"
            f"Email: {data['email']}\n"
            f"Date: {data['date']}\n"
            f"Time: {data['time']}\n"
            f"Counselor: {data['counselor']}\n"
        )
        mail.send(msg)
        
        user_msg = Message(
            subject="Appointment Confirmation",
            recipients=[data['email']]
        )
        user_msg.body = (
            f"Hello {data['name']},\n\n"
            f"Your appointment has been booked successfully.\n"
            f"📅 Date: {data['date']}\n"
            f"⏰ Time: {data['time']}\n"
            f"👨‍⚕️ Counselor: {data['counselor']}\n\n"
            "We look forward to seeing you!"
        )
        mail.send(user_msg)

        return jsonify({"success": True, "message": "Appointment booked and email sent!"})
    except Exception as e:
        logging.error(f"Appointment booking error: {e}")
        return jsonify({"success": False, "message": "Appointment saved but email not sent."})

@app.route('/api/youtube')
def youtube_videos():
    """Fetch top YouTube videos on mental health."""
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": SEARCH_QUERY,
        "type": "video",
        "maxResults": 6,
        "key": YOUTUBE_API_KEY
    }
    try:
        response = requests.get(url, params=params)
        data = response.json()
        videos = []
        for item in data.get("items", []):
            videos.append({
                "title": item["snippet"]["title"],
                "description": item["snippet"]["description"],
                "videoId": item["id"]["videoId"]
            })
        return jsonify(videos)
    except Exception as e:
        logging.error(f"YouTube API Error: {e}")
        return jsonify([]), 500

@app.route('/api/counselors')
def get_counselors_api():
    """API endpoint to get counselor list."""
    try:
        # For a real application, this would fetch from a database.
        # Example query: "SELECT id, name, specialty, photo_url FROM counselors"
        counselors = get_counselor_details()
        return jsonify(counselors)
    except Exception as e:
        logging.error(f"Error fetching counselors: {e}")
        return jsonify({"success": False, "message": "Failed to fetch counselors."}), 500

@app.route('/api/reviews', methods=['POST'])
def submit_review_api():
    """API endpoint to submit a counselor review and rating."""
    data = request.get_json()
    user_id = session.get('user_id')
    counselor_id = data.get('counselor_id')
    rating = data.get('rating')
    comment = data.get('comment', '')

    if not all([user_id, counselor_id, rating]):
        return jsonify({"success": False, "message": "Missing review data."}), 400

    try:
        # Example insertion into a 'reviews' table
        # db_manager.execute_query(
        #     "INSERT INTO reviews (user_id, counselor_id, rating, comment) VALUES (%s, %s, %s, %s)",
        #     (user_id, counselor_id, rating, comment),
        #     commit=True
        # )
        return jsonify({"success": True, "message": "Review submitted successfully."})
    except Exception as e:
        logging.error(f"Error submitting review: {e}")
        return jsonify({"success": False, "message": "Failed to submit review."}), 500

# ------------------- EXTRA ROUTES -------------------
@app.route('/profile')
def profile():
    """Profile page showing user info."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))
    
    user = get_user_details_from_db(user_id)
    if user:
        return render_template('profile.html', user=user)
    else:
        return "Error loading profile"

@app.route('/dashboard')
def dashboard():
    """Dashboard with questionnaire results + AI feedback."""
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    user = get_user_details_from_db(user_id)
    if not user:
        return "Error loading dashboard: User not found."

    query = "SELECT * FROM questionnaire_results WHERE user_id=%s"
    results = db_manager.execute_query(query, (user_id,), fetch_one=True)
    
    if results:
        answers = [results[f"q{i}"] for i in range(1, 21)]
        feedback = get_ai_feedback(user.get('name', 'User'), answers)
        return render_template('dashboard.html', answers=answers, feedback=feedback, user=user)
    else:
        return "No questionnaire results found for this user."

if __name__ == '__main__':
    # You would use a web server like Gunicorn for a production environment.
    # For local development, this is sufficient.
    app.run(debug=True)
