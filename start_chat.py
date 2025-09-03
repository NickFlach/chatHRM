#!/usr/bin/env python3
"""
Direct Flask-SocketIO runner that works properly
"""
from app import app, socketio

if __name__ == '__main__':
    print("Starting HRM Chatbot server on http://localhost:5000")
    print("This server uses WebSockets for real-time communication")
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)