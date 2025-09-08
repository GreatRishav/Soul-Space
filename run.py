# In run.py (This is CORRECT)
from app import create_app, socketio # Correctly imports from the 'app' package

app = create_app()

if __name__ == '__main__':
    socketio.run(app, debug=True)