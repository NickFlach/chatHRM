#!/usr/bin/env python3
"""
Production WebSocket Server for HRM Chatbot
This completely replaces Gunicorn with a proper async WebSocket server
"""
import os
import sys
import logging
from pathlib import Path

# Ensure eventlet is used for async operations
try:
    import eventlet
    eventlet.monkey_patch()
    logging.info("✅ Eventlet monkey patching complete")
except ImportError:
    logging.error("❌ Eventlet not available - WebSocket support will be limited")
    sys.exit(1)

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from app import app, socketio

# Configure production logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

def run_production_server():
    """Run the WebSocket server in production mode"""
    print("🚀 HRM Chatbot - Production WebSocket Server")
    print("📡 Binding to 0.0.0.0:5000")
    print("🧠 Hierarchical Reasoning Model Ready")
    print("✅ Full WebSocket Support Enabled")
    print("-" * 50)
    
    try:
        # Run Flask-SocketIO server with eventlet
        socketio.run(
            app,
            host='0.0.0.0',
            port=5000,
            debug=False,
            use_reloader=False,
            log_output=True,
            allow_unsafe_werkzeug=True
        )
    except Exception as e:
        logging.error(f"❌ Server failed to start: {e}")
        sys.exit(1)

if __name__ == '__main__':
    run_production_server()