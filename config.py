# config.py

import os

class Config:
    # ------------------- WARNING -------------------
    # It is strongly recommended to use environment variables for sensitive data.
    # Example: os.environ.get('SECRET_KEY', 'default_secret_key')
    # ------------------------------------------------

    # Flask Config
    SECRET_KEY = "super_secret_key_here"

    # MySQL Config
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'
    MYSQL_PASSWORD = '1234'
    MYSQL_DB = 'tmsl_student'

    # Gemini Config
    GEMINI_API_KEY = "AIzaSyCNvcQ0ZjLOofRp9TTQnUZDIy9UjT4raW0"

    # Mail Config
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'durga12312a@gmail.com'
    MAIL_PASSWORD = 'YOUR_APP_PASSWORD_HERE' # Replace with your actual app password
    MAIL_DEFAULT_SENDER = ('SoulSpace', 'durga12312a@gmail.com')

    # YouTube Config
    YOUTUBE_API_KEY = "AIzaSyCkWCGM-AU-Jy0-AMPzX8MuUZqtk8lgfUQ"

    # --- Application Constants ---
    
    # Questionnaire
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

    # YouTube API Constants
    LANGUAGE_CODES = {
        'english': 'en',
        'hindi': 'hi',
        'bengali': 'bn',
        'kashmiri': None
    }
    GENRES = [
        'Mindfulness', 'Meditation', 'Anxiety Relief', 'Stress Management',
        'Therapy', 'Self-Care', 'Motivation', 'Depression Support'
    ]

    # User Roles
    COUNSELOR_EMAILS = ["emily.carter@soulspace.com", "rishav@soulspace.com", "alex.johnson@mock.com"]
    ADMIN_EMAILS = ["soumo@soulspace.com", "rishav@admin.com"]