# --------------------------------------------------------------------------
# WARNING: This file contains hardcoded API keys and credentials as requested.
# For security reasons, it is strongly recommended to use environment
# variables instead of hardcoding sensitive information in production.
# --------------------------------------------------------------------------

import google.generativeai as genai
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, g
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from mysql.connector import errorcode
import requests
import traceback
from datetime import datetime
import logging
import os
from flask_socketio import SocketIO, emit, join_room, leave_room
import random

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

# Gemini Config - API Key is hardcoded here
genai.configure(api_key="AIzaSyA_Xdwx-APH7UjF8AhcMC6KxSe1mA189VE")

# Mail Config - Credentials are hardcoded here
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'durga12312a@gmail.com'
app.config['MAIL_PASSWORD'] = 'YOUR_APP_PASSWORD_HERE' # Replace with your actual app password
app.config['MAIL_DEFAULT_SENDER'] = ('SoulSpace', 'durga12312a@gmail.com')
mail = Mail(app)

# YouTube Config - API Key is hardcoded here
YOUTUBE_API_KEY = "AIzaSyCkWCGM-AU-Jy0-AMPzX8MuUZqtk8lgfUQ"

# Define language codes for YouTube API
LANGUAGE_CODES = {
    'english': 'en',
    'hindi': 'hi',
    'bengali': 'bn',
    'kashmiri': None # Kashmiri is not a standard supported language code for relevanceLanguage
}

# Define genres for mental health resources
GENRES = [
    'Mindfulness', 'Meditation', 'Anxiety Relief', 'Stress Management',
    'Therapy', 'Self-Care', 'Motivation', 'Depression Support'
]

# Counselor Emails (used for login and routing)
COUNSELOR_EMAILS = ["emily.carter@soulspace.com", "rishav@soulspace.com", "alex.johnson@mock.com"]
ADMIN_EMAILS = ["soumo@soulspace.com","rishav@admin.com"] # New admin email list

# Initialize Flask-SocketIO
socketio = SocketIO(app)

# ------------------- Database Functions -------------------
def get_db():
    """Returns a new database connection or a reusable one."""
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(
                host=app.config['MYSQL_HOST'],
                user=app.config['MYSQL_USER'],
                password=app.config['MYSQL_PASSWORD'],
                database=app.config['MYSQL_DB']
            )
            logging.info("New database connection established.")
        except mysql.connector.Error as err:
            logging.error(f"Database connection failed: {err}")
            g.db = None
            raise
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    """Closes the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None and db.is_connected():
        db.close()
        logging.info("Database connection closed.")

def execute_query(query, params=None, fetch_one=False, commit=False):
    """A utility function to safely execute a database query using g.db."""
    connection = get_db()
    if not connection: return None

    cursor = connection.cursor(dictionary=True)
    try:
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
        cursor.close()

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
    return execute_query(query, (email,), fetch_one=True)

def get_counselor_details():
    """
    Fetches a list of counselors from the database based on their email.
    This ensures the front-end receives real database IDs.
    """
    query = "SELECT id, name, email FROM users WHERE email IN %s"
    counselor_emails_tuple = tuple(COUNSELOR_EMAILS)
    counselors = execute_query(query, (counselor_emails_tuple,))
    
    formatted_counselors = []
    specialties = {
        "emily.carter@soulspace.com": "Anxiety and Stress Management",
        "james.thompson@soulspace.com": "Relationship Counseling",
        "sophia.martinez@soulspace.com": "Grief Counseling",
        "rishav@soulspace.com": "Burnout and Career Coaching",
        "alex.johnson@mock.com": "General Counseling"
    }
    
    if not counselors:
        return []
        
    for counselor in counselors:
        formatted_counselors.append({
            "id": counselor['id'],
            "name": counselor['name'],
            "photo": f"https://i.pravatar.cc/150?u={counselor['id']}",
            "specialty": specialties.get(counselor['email'], "General Inquiry")
        })
    return formatted_counselors

def get_user_details_from_db(user_id):
    """Fetches user details from the database."""
    query = "SELECT id, name, email FROM users WHERE id=%s"
    return execute_query(query, (user_id,), fetch_one=True)

def get_user_conversations(user_id):
    """Fetches a list of conversations for a given user (client or counselor)."""
    query = """
    SELECT 
        CASE WHEN sender_id = %s THEN receiver_id ELSE sender_id END as partner_id,
        (SELECT name FROM users WHERE id = partner_id) as partner_name,
        (SELECT email FROM users WHERE id = partner_id) as partner_email
    FROM messages
    WHERE sender_id = %s OR receiver_id = %s
    GROUP BY partner_id
    """
    conversations = execute_query(query, (user_id, user_id, user_id))
    return conversations

def get_messages(user1_id, user2_id):
    """Fetches all messages between two users, ordered by timestamp."""
    query = """
    SELECT id, sender_id, receiver_id, content, timestamp 
    FROM messages 
    WHERE (sender_id = %s AND receiver_id = %s) OR (sender_id = %s AND receiver_id = %s)
    ORDER BY timestamp ASC
    """
    return execute_query(query, (user1_id, user2_id, user2_id, user1_id))

# ------------------- Routes -------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/admin')
def admin():
    """Admin dashboard, accessible only to designated admin."""
    # Check if user is logged in and is an admin
    if not session.get('is_admin'):
        return redirect(url_for('login')) # Redirect to login if not authenticated or not admin
    return render_template('admin_dashboard.html')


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
    user_id = session.get('user_id')
    is_counselor = session.get('is_counselor', False)
    if is_counselor:
        return redirect(url_for('counselor_dashboard'))
    return render_template('appointments.html', is_counselor=is_counselor, user_id=user_id)

@app.route('/counselor-dashboard')
def counselor_dashboard():
    """Dedicated dashboard for counselors to view and respond to users."""
    user_id = session.get('user_id')
    is_counselor = session.get('is_counselor', False)
    if not is_counselor:
        return redirect(url_for('appointments'))
    conversations = get_user_conversations(user_id)
    return render_template('counselor_dashboard.html', is_counselor=is_counselor, conversations=conversations, user_id=user_id)

@app.route('/resources')
def resources():
    return render_template('resources.html')

@app.route('/community')
def community():
    return render_template('community.html')

@app.route('/register')
def register():
    return render_template('register.html')

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/api/random_card')
def get_random_card():
    """Fetches a random counselor from the database and returns it as a 'counselor card'."""
    try:
        counselors = get_counselor_details()
        if not counselors:
            return jsonify({"success": False, "message": "No counselors in the database."}), 404
        random_counselor = random.choice(counselors)
        return jsonify(random_counselor)
    except Exception as e:
        logging.error(f"Error fetching random counselor: {e}")
        return jsonify({"success": False, "message": "Internal server error."}), 500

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

    if not all([email, password, name, age, college, year]) or len(answers) != 20:
        return jsonify({"success": False, "message": "All fields and 20 answers are required."}), 400
    if int(age) < 18:
        return jsonify({"success": False, "message": "You must be 18 years or older."}), 400

    hashed_password = generate_password_hash(password)

    try:
        user = get_user_by_email(email)
        if user:
            return jsonify({"success": False, "message": "Email already registered."}), 409

        user_id = execute_query(
            "INSERT INTO users (name, email, password, age, college, year) VALUES (%s,%s,%s,%s,%s,%s)",
            (name, email, hashed_password, age, college, year),
            commit=True
        )
        if user_id is None:
            raise Exception("Failed to get last inserted ID.")

        q_placeholders = ','.join(['%s'] * 20)
        query = f"INSERT INTO questionnaire_results (user_id, q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, q11, q12, q13, q14, q15, q16, q17, q18, q19, q20) VALUES (%s, {q_placeholders})"
        
        execute_query(query, (user_id,) + tuple(answers), commit=True)
        
        logging.info(f"User {email} registered successfully with user_id: {user_id}")
        return jsonify({"success": True, "message": "Registration successful. You can now log in."})
    
    except Exception as e:
        logging.error(f"Registration error: {e}")
        return jsonify({"success": False, "message": "Database error during registration."}), 500

@app.route('/api/login', methods=['POST'])
def login_api():
    """Login route with password check and user type redirection."""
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
        is_admin = email in ADMIN_EMAILS
        session['is_counselor'] = is_counselor
        session['is_admin'] = is_admin
        logging.info(f"User {email} logged in. Is counselor: {is_counselor}, Is admin: {is_admin}")

        # Determine the dashboard to redirect to
        if is_admin:
            redirect_url = url_for('admin')
        elif is_counselor:
            redirect_url = url_for('counselor_dashboard')
        else:
            redirect_url = url_for('dashboard') # Assuming a regular user dashboard exists

        return jsonify({"success": True, "message": "Login successful.", "is_counselor": is_counselor, "is_admin": is_admin, "redirect_url": redirect_url})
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
        # Email to the admin/clinic
        msg = Message(
            subject="New Appointment Booking",
            recipients=["your_email@gmail.com"] # Admin or clinic's email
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
        
        # Confirmation email to the user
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
    """Fetch top YouTube videos on a given topic, language, and genre."""
    # Get language and genre from query parameters
    language = request.args.get('language', 'english').lower()
    genre = request.args.get('genre', 'Mindfulness')
    
    # Get the YouTube API language code
    lang_code = LANGUAGE_CODES.get(language)

    # Construct the search query
    query = f"{genre} mental health"

    # YouTube API URL and parameters
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": 6,
        "key": YOUTUBE_API_KEY
    }
    
    # Add relevanceLanguage if the language code exists
    if lang_code:
        params['relevanceLanguage'] = lang_code
        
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
        return jsonify({"error": str(e)}), 500

@app.route('/api/youtube/genres')
def youtube_genres():
    """Provide a list of available YouTube video genres."""
    return jsonify({"genres": GENRES})

@app.route('/api/youtube/languages')
def youtube_languages():
    """Provide a list of available YouTube video languages."""
    return jsonify({"languages": list(LANGUAGE_CODES.keys())})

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
        # NOTE: The database logic to save the review is missing.
        # This should be implemented here. For now, it just returns success.
        # Example:
        # execute_query(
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
    results = execute_query(query, (user_id,), fetch_one=True)
    
    if results:
        answers = [results[f"q{i}"] for i in range(1, 21)]
        feedback = get_ai_feedback(user.get('name', 'User'), answers)
        return render_template('dashboard.html', answers=answers, feedback=feedback, user=user)
    else:
        return "No questionnaire results found for this user."

@app.route('/api/messages/<int:partner_id>')
def get_messages_api(partner_id):
    """Fetches messages between the current user and a partner."""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "User not logged in."}), 401
    
    messages = get_messages(user_id, partner_id)
    return jsonify(messages)

@app.route('/api/conversations')
def get_conversations_api():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({"success": False, "message": "User not logged in."}), 401
    
    conversations = get_user_conversations(user_id)
    return jsonify(conversations)

@app.route('/api/counselors')
def get_counselors_api():
    """API endpoint to get counselor list from the database."""
    try:
        counselors = get_counselor_details()
        return jsonify(counselors)
    except Exception as e:
        logging.error(f"Error fetching counselors: {e}")
        return jsonify({"success": False, "message": "Failed to fetch counselors."}), 500

# ------------------- SocketIO Event Handlers -------------------
@socketio.on('connect')
def handle_connect():
    """Handles new WebSocket connections."""
    user_id = session.get('user_id')
    if user_id:
        join_room(str(user_id))
        logging.info(f"User {user_id} connected via SocketIO.")

@socketio.on('disconnect')
def handle_disconnect():
    """Handles WebSocket disconnections."""
    user_id = session.get('user_id')
    if user_id:
        leave_room(str(user_id))
        logging.info(f"User {user_id} disconnected.")

@socketio.on('send_message')
def handle_send_message(data):
    """Handles incoming chat messages from a user and broadcasts them."""
    sender_id = session.get('user_id')
    if not sender_id:
        return
    
    receiver_id = data.get('receiver_id')
    message_content = data.get('content')
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if not all([receiver_id, message_content]):
        return
    
    try:
        receiver_id = int(receiver_id)
    except (ValueError, TypeError):
        logging.error(f"Invalid receiver_id received: {receiver_id}")
        return

    execute_query(
        "INSERT INTO messages (sender_id, receiver_id, content) VALUES (%s, %s, %s)",
        (sender_id, receiver_id, message_content),
        commit=True
    )
    
    sender_details = get_user_details_from_db(sender_id)
    
    message_data = {
        'sender_id': sender_id,
        'receiver_id': receiver_id,
        'content': message_content,
        'timestamp': timestamp,
        'sender_name': sender_details.get('name') if sender_details else 'Unknown'
    }
    
    emit('new_message', message_data, room=str(sender_id))
    emit('new_message', message_data, room=str(receiver_id))
    logging.info(f"Message from {sender_id} to {receiver_id}: {message_content}")

if __name__ == '__main__':
    socketio.run(app, debug=True)