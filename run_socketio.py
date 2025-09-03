#!/usr/bin/env python3
"""
Production-ready Flask-SocketIO server
This replaces Gunicorn to properly handle WebSocket connections
"""
import os
import logging

try:
    import eventlet
    eventlet.monkey_patch()
except ImportError:
    print("Warning: eventlet not available, using threading mode")

from app import app, socketio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

if __name__ == '__main__':
    print("🚀 Starting HRM Chatbot with WebSocket support")
    print("📡 Server running on http://0.0.0.0:5000")
    print("✅ WebSocket connections fully supported")
    
    # Run Flask-SocketIO server
    socketio.run(
        app,
        host='0.0.0.0',
        port=5000,
        debug=False,
        use_reloader=False,
        log_output=True,
        allow_unsafe_werkzeug=True
    )