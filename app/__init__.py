# app/__init__.py

from flask import Flask
from flask_mail import Mail
from flask_socketio import SocketIO
import logging

# Initialize extensions without attaching them to a specific app instance
mail = Mail()
socketio = SocketIO()

def create_app():
    """Application factory function."""
    app = Flask(__name__)
    
    # Load configuration from config.py
    app.config.from_object('config.Config')
    
    # Set up logging
    logging.basicConfig(level=logging.INFO)

    # Initialize extensions with the app
    mail.init_app(app)
    socketio.init_app(app)

    # Register teardown context for database
    from .services import database
    app.teardown_appcontext(database.close_db)

    # Import and register blueprints
    from .routes.main_routes import main_bp
    from .routes.auth_routes import auth_bp
    from .routes.api_routes import api_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp, url_prefix='/api') # All API routes will be under /api

    # Import SocketIO event handlers to register them
    from .routes import chat_events

    return app