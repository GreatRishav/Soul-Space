# app/routes/main_routes.py

from flask import Blueprint, render_template, session, redirect, url_for
from app.services.services import get_user_details_from_db, get_ai_feedback, get_user_by_email, get_user_conversations
from app.services.database import execute_query

main_bp = Blueprint('main', __name__)

# --- Page Routes ---

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/dashboard')
def dashboard():
    user_id = session.get('user_id')
    if not user_id: return redirect(url_for('auth.login_page'))

    user = get_user_details_from_db(user_id)
    results = execute_query("SELECT * FROM questionnaire_results WHERE user_id=%s", (user_id,), fetch_one=True)
    
    if not user or not results:
        return "Error loading dashboard data.", 404
        
    answers = [results[f"q{i}"] for i in range(1, 21)]
    feedback = get_ai_feedback(user.get('name', 'User'), answers)
    return render_template('dashboard.html', answers=answers, feedback=feedback, user=user)

@main_bp.route('/profile')
def profile():
    user_id = session.get('user_id')
    if not user_id: return redirect(url_for('auth.login_page'))
    user = get_user_details_from_db(user_id)
    return render_template('profile.html', user=user) if user else ("Error loading profile", 404)

@main_bp.route('/ai-support')
def ai_support():
    user = get_user_by_email(session.get('email')) if session.get('email') else None
    username = user['name'] if user else "User"
    return render_template('ai_support.html', username=username)

@main_bp.route('/appointments')
def appointments():
    if session.get('is_counselor'): return redirect(url_for('main.counselor_dashboard'))
    return render_template('appointments.html')

@main_bp.route('/counselor-dashboard')
def counselor_dashboard():
    if not session.get('is_counselor'): return redirect(url_for('main.appointments'))
    conversations = get_user_conversations(session.get('user_id'))
    return render_template('counselor_dashboard.html', conversations=conversations)

@main_bp.route('/admin')
def admin_dashboard():
    if not session.get('is_admin'): return redirect(url_for('auth.login_page'))
    return render_template('admin_dashboard.html')

@main_bp.route('/resources')
def resources():
    return render_template('resources.html')

@main_bp.route('/community')
def community():
    return render_template('community.html')

@main_bp.route('/gaming')
def gaming():
    return render_template('games.html')