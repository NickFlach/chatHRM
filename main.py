#!/usr/bin/env python3
"""
HRM Chatbot - Production WebSocket Server
"""
import os
import logging

# Eventlet disabled for Gunicorn sync worker compatibility
# try:
#     import eventlet
#     eventlet.monkey_patch()
#     print("✅ Using eventlet for async WebSocket support")
# except ImportError:
#     print("⚠️  eventlet not available, falling back to threading")
print("🔧 Using pure Flask for Gunicorn sync worker compatibility")

from app import app  # socketio removed for HTTP-only approach

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# This fixes Gunicorn trying to import 'app' from main
app = app

if __name__ == '__main__':
    print("🚀 Starting HRM Chatbot with HTTP-only support")
    print("📡 Server: http://0.0.0.0:5000")
    print("🧠 HRM Model: Hierarchical Reasoning Architecture")
    
    # Run Flask development server (HTTP-only, Gunicorn compatible)
    app.run(
        host='0.0.0.0', 
        port=5000,
        debug=False,
        use_reloader=False
    )
