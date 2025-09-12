# app/routes/auth_routes.py

from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, current_app
from werkzeug.security import generate_password_hash, check_password_hash
import logging
from app.services.database import execute_query
from app.services.services import get_user_by_email

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register')
def register_page():
    return render_template('register.html')

@auth_bp.route('/login')
def login_page():
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login_page'))

@auth_bp.route('/api/register', methods=['POST'])
def register_api():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "Invalid request format."}), 400

    email = data.get('email')
    password = data.get('password')
    name = data.get('full_name')
    age = data.get('age')
    college = data.get('college')
    semester = data.get('semester')
    course = data.get('course')
    answers = data.get('answers', [])

    if not all([email, password, name, age, college, semester, course]) or len(answers) != 20:
        return jsonify({"success": False, "message": "All fields and 20 answers are required."}), 400
    
    if get_user_by_email(email):
        return jsonify({"success": False, "message": "Email already registered."}), 409

    hashed_password = generate_password_hash(password)
    try:
        # Step 1: Insert the new user into the database.
        execute_query(
            "INSERT INTO users (name, email, password, age, college, semester, course) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (name, email, hashed_password, age, college, semester, course),
            commit=True
        )

        # Step 2: Fetch the newly created user's ID using their unique email.
        new_user = get_user_by_email(email)
        if not new_user:
            return jsonify({"success": False, "message": "Critical error: Failed to retrieve user after creation."}), 500
        user_id = new_user['id']

        # Step 3: Insert the questionnaire answers with the new user_id.
        answer_values = tuple(ans['answer'] for ans in answers)
        q_placeholders = ','.join(['%s'] * 20)
        query = f"INSERT INTO questionnaire_results (user_id, q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, q11, q12, q13, q14, q15, q16, q17, q18, q19, q20) VALUES (%s, {q_placeholders})"
        
        execute_query(query, (user_id,) + answer_values, commit=True)
        
        return jsonify({"success": True, "message": "Registration successful. You can now log in."})
    except Exception as e:
        logging.error(f"Registration database error: {e}")
        return jsonify({"success": False, "message": "A database error occurred during registration."}), 500

@auth_bp.route('/api/login', methods=['POST'])
def login_api():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    user = get_user_by_email(email)

    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['email'] = user['email']
        
        is_counselor = email in current_app.config.get('COUNSELOR_EMAILS', [])
        is_admin = email in current_app.config.get('ADMIN_EMAILS', [])
        session['is_counselor'] = is_counselor
        session['is_admin'] = is_admin

        if is_admin:
            redirect_url = url_for('main.admin_dashboard')
        elif is_counselor:
            redirect_url = url_for('main.counselor_dashboard')
        else:
            redirect_url = url_for('main.ai_support')
        
        return jsonify({"success": True, "redirect_url": redirect_url})
    else:
        return jsonify({"success": False, "message": "Invalid email or password."}), 401