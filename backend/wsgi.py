"""WSGI entry for Gunicorn."""
from app import create_app
from app.extensions import socketio

app = create_app()

# For running with socketio: python wsgi.py
# For Gunicorn: gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:5001 wsgi:app
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5001, debug=True, allow_unsafe_werkzeug=True)
