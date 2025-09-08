# app/services/services.py

import google.generativeai as genai
import requests
import logging
from flask import current_app
from flask_mail import Message
from .database import execute_query
from app import mail

# --- User & Counselor Logic ---

def get_user_by_email(email):
    """Fetches a user record by email."""
    query = "SELECT * FROM users WHERE email=%s"
    return execute_query(query, (email,), fetch_one=True)

def get_user_details_from_db(user_id):
    """Fetches user details from the database."""
    query = "SELECT id, name, email FROM users WHERE id=%s"
    return execute_query(query, (user_id,), fetch_one=True)

def get_counselor_details():
    """Fetches a list of counselors from the database."""
    query = "SELECT id, name, email FROM users WHERE email IN %s"
    counselor_emails_tuple = tuple(current_app.config['COUNSELOR_EMAILS'])
    counselors = execute_query(query, (counselor_emails_tuple,))
    
    if not counselors:
        return []

    specialties = {
        "emily.carter@soulspace.com": "Anxiety and Stress Management",
        "james.thompson@soulspace.com": "Relationship Counseling",
        "sophia.martinez@soulspace.com": "Grief Counseling",
        "rishav@soulspace.com": "Burnout and Career Coaching",
        "alex.johnson@mock.com": "General Counseling"
    }
    
    formatted_counselors = [
        {
            "id": c['id'],
            "name": c['name'],
            "photo": f"https://i.pravatar.cc/150?u={c['id']}",
            "specialty": specialties.get(c['email'], "General Inquiry")
        } for c in counselors
    ]
    return formatted_counselors

# --- Messaging Logic ---

def get_user_conversations(user_id):
    """Fetches a list of conversations for a given user."""
    query = """
    SELECT 
        CASE WHEN sender_id = %s THEN receiver_id ELSE sender_id END as partner_id,
        (SELECT name FROM users WHERE id = partner_id) as partner_name,
        (SELECT email FROM users WHERE id = partner_id) as partner_email
    FROM messages
    WHERE sender_id = %s OR receiver_id = %s
    GROUP BY partner_id
    """
    return execute_query(query, (user_id, user_id, user_id))

def get_messages(user1_id, user2_id):
    """Fetches all messages between two users."""
    query = """
    SELECT id, sender_id, receiver_id, content, timestamp 
    FROM messages 
    WHERE (sender_id = %s AND receiver_id = %s) OR (sender_id = %s AND receiver_id = %s)
    ORDER BY timestamp ASC
    """
    return execute_query(query, (user1_id, user2_id, user2_id, user1_id))

# --- External API Services ---

def get_ai_feedback(student_name, answers):
    """Generate AI feedback based on questionnaire answers using Gemini."""
    genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
    answers_text = "\n".join([f"{i+1}. {ans}" for i, ans in enumerate(answers)])
    
    prompt = f"""
    A student named {student_name} has provided these answers to a mental health questionnaire:
    {answers_text}
    
    Provide a compassionate, encouraging, and supportive response. Acknowledge their
    courage, offer insights based on their answers, and suggest small, actionable steps
    for improving their well-being in a non-judgmental tone.
    """
    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Sorry, AI feedback is currently unavailable due to an error: {e}"

def get_ai_chat_response(history, new_message, language='en-IN'):
    """
    Gets a conversational response from the Gemini model,
    maintaining conversation history and responding in the specified language.
    """
    try:
        genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        # STRONGER INSTRUCTION for the AI
        language_instruction = f"IMPORTANT: You are an AI assistant. From this point forward, you MUST respond exclusively in the language associated with the code '{language}'. Do not use English or any other language unless it is the one specified. Your entire response must be in {language}."

        full_history = [{'role': 'user', 'parts': [language_instruction]}, {'role': 'model', 'parts': ["Understood. I will now only respond in the requested language."]}] + history

        chat = model.start_chat(history=full_history)
        
        response = chat.send_message(new_message)
        
        return response.text
        
    except Exception as e:
        logging.error(f"Gemini Chat Error: {e}")
        return "Sorry, I'm having trouble connecting. Please try again later."

def send_appointment_emails(appointment_data):
    """Sends confirmation emails for a new appointment."""
    admin_email = current_app.config['MAIL_USERNAME']
    admin_msg = Message(
        subject="New Appointment Booking",
        recipients=[admin_email]
    )
    admin_msg.body = (
        f"New Appointment Request:\n\n"
        f"Name: {appointment_data['name']}\n"
        f"Email: {appointment_data['email']}\n"
        f"Date: {appointment_data['date']}\n"
        f"Time: {appointment_data['time']}\n"
        f"Counselor: {appointment_data['counselor']}\n"
    )
    mail.send(admin_msg)
    
    user_msg = Message(
        subject="Appointment Confirmation",
        recipients=[appointment_data['email']]
    )
    user_msg.body = (
        f"Hello {appointment_data['name']},\n\n"
        f"Your appointment is confirmed:\n"
        f"Date: {appointment_data['date']}\n"
        f"Time: {appointment_data['time']}\n"
        f"Counselor: {appointment_data['counselor']}\n\n"
        "We look forward to seeing you!"
    )
    mail.send(user_msg)

def fetch_youtube_videos(language, genre):
    """Fetch videos from YouTube based on language and genre."""
    lang_code = current_app.config['LANGUAGE_CODES'].get(language)
    query = f"{genre} mental health"
    
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": 6,
        "key": current_app.config['YOUTUBE_API_KEY']
    }
    if lang_code:
        params['relevanceLanguage'] = lang_code
        
    response = requests.get(url, params=params)
    response.raise_for_status()
    data = response.json()
    
    videos = [
        {
            "title": item["snippet"]["title"],
            "description": item["snippet"]["description"],
            "videoId": item["id"]["videoId"]
        } for item in data.get("items", [])
    ]
    return videos

# In app/services/services.py

def get_all_professionals():
    """Fetches all professionals from the database."""
    query = "SELECT * FROM professionals"
    results = execute_query(query)
    
    # Organize the flat list into the tiered structure the frontend expects
    professionals_data = {
        "psychiatrists": [],
        "counselors": [],
        "student_counselors": []
    }
    
    if not results:
        return professionals_data

    for prof in results:
        # Convert the comma-separated string back into an array
        prof['expertise'] = prof['expertise'].split(',') if prof['expertise'] else []
        
        # Add to the correct category
        if prof['type'] == 'psychiatrist':
            professionals_data['psychiatrists'].append(prof)
        elif prof['type'] == 'counselor':
            professionals_data['counselors'].append(prof)
        elif prof['type'] == 'student_counselor':
            professionals_data['student_counselors'].append(prof)
            
    return professionals_data