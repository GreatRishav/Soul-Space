# app/routes/api_routes.py

from flask import Blueprint, jsonify, request, session, current_app
import logging
import random
from app.services.services import (
    send_appointment_emails, fetch_youtube_videos,
    get_counselor_details, get_messages, get_user_conversations,
    get_ai_chat_response  # <-- Import the correct chat function
)

api_bp = Blueprint('api', __name__)

# --- CORRECTED CHAT ENDPOINT ---
@api_bp.route('/chat', methods=['POST'])
def chat_api():
    data = request.get_json()
    user_message = data.get('message')
    history = data.get('history', [])
    language = data.get('language', 'en-IN') # Get language from the frontend

    if not user_message:
        return jsonify({"reply": "No message received."}), 400
    
    try:
        # Call the conversational service with history and language
        reply = get_ai_chat_response(history, user_message, language)
        return jsonify({"reply": reply})
    except Exception as e:
        logging.error(f"Chat API error: {e}")
        return jsonify({"reply": "Sorry, an error occurred on the server."}), 500

# --- OTHER ROUTES (UNCHANGED) ---

@api_bp.route('/appointments', methods=['POST'])
def save_appointment():
    try:
        send_appointment_emails(request.json)
        return jsonify({"success": True, "message": "Appointment booked and email sent!"})
    except Exception as e:
        logging.error(f"Appointment booking error: {e}")
        return jsonify({"success": False, "message": "Failed to send confirmation email."}), 500

@api_bp.route('/youtube')
def youtube_videos():
    language = request.args.get('language', 'english').lower()
    genre = request.args.get('genre', 'Mindfulness')
    try:
        videos = fetch_youtube_videos(language, genre)
        return jsonify(videos)
    except Exception as e:
        logging.error(f"YouTube API Error: {e}")
        return jsonify({"error": str(e)}), 500

@api_bp.route('/youtube/genres')
def youtube_genres():
    return jsonify({"genres": current_app.config['GENRES']})

@api_bp.route('/youtube/languages')
def youtube_languages():
    return jsonify({"languages": list(current_app.config['LANGUAGE_CODES'].keys())})

@api_bp.route('/counselors')
def get_counselors_api():
    return jsonify(get_counselor_details())

@api_bp.route('/random_card')
def get_random_card():
    counselors = get_counselor_details()
    if not counselors:
        return jsonify({"message": "No counselors found."}), 404
    return jsonify(random.choice(counselors))

@api_bp.route('/messages/<int:partner_id>')
def get_messages_api(partner_id):
    user_id = session.get('user_id')
    if not user_id: 
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(get_messages(user_id, partner_id))

@api_bp.route('/conversations')
def get_conversations_api():
    user_id = session.get('user_id')
    if not user_id: 
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(get_user_conversations(user_id))

# In app/routes/api_routes.py
from app.services.services import get_all_professionals # Add this to your imports

# Add this new route
@api_bp.route('/professionals')
def get_professionals_api():
    try:
        data = get_all_professionals()
        return jsonify(data)
    except Exception as e:
        logging.error(f"Error fetching professionals: {e}")
        return jsonify({"error": "Could not fetch professionals data"}), 500