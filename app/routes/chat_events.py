# app/routes/chat_events.py

import logging
from datetime import datetime
from flask import session
from flask_socketio import emit, join_room, leave_room
from app import socketio # Import from the app package
from app.services.database import execute_query
from app.services.services import get_user_details_from_db

@socketio.on('connect')
def handle_connect():
    user_id = session.get('user_id')
    if user_id:
        join_room(str(user_id))
        logging.info(f"SocketIO: User {user_id} connected and joined room.")

@socketio.on('disconnect')
def handle_disconnect():
    user_id = session.get('user_id')
    if user_id:
        leave_room(str(user_id))
        logging.info(f"SocketIO: User {user_id} disconnected.")

@socketio.on('send_message')
def handle_send_message(data):
    sender_id = session.get('user_id')
    receiver_id = data.get('receiver_id')
    content = data.get('content')
    
    if not all([sender_id, receiver_id, content]):
        return

    try:
        execute_query(
            "INSERT INTO messages (sender_id, receiver_id, content) VALUES (%s, %s, %s)",
            (sender_id, int(receiver_id), content),
            commit=True
        )
        
        message_data = {
            'sender_id': sender_id,
            'receiver_id': int(receiver_id),
            'content': content,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }
        
        # Emit to both the sender and receiver's rooms
        emit('new_message', message_data, room=str(sender_id))
        emit('new_message', message_data, room=str(receiver_id))
        logging.info(f"Message from {sender_id} to {receiver_id} broadcasted.")
        
    except Exception as e:
        logging.error(f"Error handling message: {e}")