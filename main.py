#!/usr/bin/env python3
"""
HRM Chatbot - Production WebSocket Server
"""
import os
import logging

# Import eventlet for proper async WebSocket handling
try:
    import eventlet
    eventlet.monkey_patch()
    print("✅ Using eventlet for async WebSocket support")
except ImportError:
    print("⚠️  eventlet not available, falling back to threading")

from app import app, socketio

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# This fixes Gunicorn trying to import 'app' from main
app = app

if __name__ == '__main__':
    print("🚀 Starting HRM Chatbot with WebSocket support")
    print("📡 Server: http://0.0.0.0:5000")
    print("🧠 HRM Model: Hierarchical Reasoning Architecture")
    
    # Run proper WebSocket server (not Gunicorn sync worker)
    socketio.run(
        app,
        host='0.0.0.0', 
        port=5000,
        debug=False,
        use_reloader=False,
        log_output=True,
        allow_unsafe_werkzeug=True
    )
