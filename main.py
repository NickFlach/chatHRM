from app import app, socketio
import logging

if __name__ == '__main__':
    logging.info("Starting HRM Chatbot on port 5000")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, use_reloader=False, log_output=True)
