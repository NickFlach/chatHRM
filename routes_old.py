import json
import logging
from datetime import datetime
from flask import render_template, request, jsonify, session, Response
# SocketIO imports removed for HTTP-only approach
from app import app, db
from chat_middleware import chat_middleware
try:
    from hrm_model import HRMChatbot
except ImportError:
    from hrm_model_simple import HRMChatbot
from safety_filter import ConversationModerator
from conversation_manager import ConversationManager

# Initialize components
chatbot = HRMChatbot()
moderator = ConversationModerator()
conversation_manager = ConversationManager()

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/chat')
def chat_page():
    """Chat interface page"""
    # Create new session if not exists
    if 'session_id' not in session:
        session['session_id'] = conversation_manager.create_session()
    
    # Initialize middleware session
    chat_middleware.create_session(session['session_id'])
    
    return render_template('chat.html', session_id=session['session_id'])

@app.route('/api/stats')
def get_stats():
    """Get system statistics"""
    try:
        stats = conversation_manager.get_session_stats()
        
        # Add model information
        stats.update({
            'model_parameters': f"{chatbot._count_parameters():.1f}M",
            'model_type': 'Hierarchical Reasoning Model (HRM)',
            'cpu_optimized': True
        })
        
        return jsonify(stats)
    except Exception as e:
        logging.error(f"Error getting stats: {e}")
        return jsonify({'error': 'Unable to retrieve stats'}), 500

@app.route('/api/learning_examples')
def get_learning_examples():
    """Get learning examples for analysis"""
    try:
        examples = conversation_manager.get_learning_examples(limit=50)
        return jsonify({
            'examples': examples,
            'count': len(examples)
        })
    except Exception as e:
        logging.error(f"Error getting learning examples: {e}")
        return jsonify({'error': 'Unable to retrieve learning examples'}), 500

# New Gunicorn-Compatible Chat API
@app.route('/api/chat/send', methods=['POST'])
def send_chat_message():
    """Send message via HTTP (Gunicorn compatible)"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        message = data.get('message', '').strip()
        
        if not session_id or not message:
            return jsonify({
                'status': 'error',
                'error': 'Missing session_id or message'
            }), 400
        
        # Process message through middleware
        result = chat_middleware.send_message(session_id, message, chatbot)
        
        return jsonify({
            'status': 'success',
            'message': 'Message sent for processing'
        })
        
    except Exception as e:
        logging.error(f"Error in send_chat_message: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

@app.route('/api/chat/response/<session_id>')
def get_chat_response(session_id):
    """Get response via long polling (Gunicorn compatible)"""
    try:
        # Get response with 25 second timeout
        response = chat_middleware.get_response(session_id, timeout=25)
        
        if response:
            # Store in conversation history
            if response.get('type') == 'bot_response':
                conversation_manager.store_conversation(
                    session_id, 
                    "(user message)", 
                    response['message']
                )
            
            return jsonify({
                'status': 'success',
                'response': response
            })
        else:
            return jsonify({
                'status': 'no_response',
                'message': 'No response available'
            })
            
    except Exception as e:
        logging.error(f"Error in get_chat_response: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

# SocketIO handlers disabled for HTTP-only approach

# # @socketio.on('connect')
# def handle_connect():
#     """Handle client connection"""
#     logging.info(f"Client connected")
#     emit('status', {'message': 'Connected to HRM Chatbot'})

# All SocketIO handlers disabled for HTTP-only approach

"""
# # @socketio.on('start_session')
# def handle_start_session():
#     '''Handle session start'''
#     try:
#         session_id = conversation_manager.create_session()
#         emit('session_created', {
#             'session_id': session_id,
#             'message': 'Hello! I\'m an AI assistant using Hierarchical Reasoning Model. How can I help you today?'
#         })
#         logging.info(f"Started new session: {session_id}")
#     except Exception as e:
#         logging.error(f"Error starting session: {e}")
#         emit('error', {'message': 'Failed to start session'})

# # @socketio.on('send_message')
# def handle_message(data):
    """Handle incoming chat message"""
    try:
        logging.info(f"Processing message: {data}")
        session_id = data.get('session_id')
        user_message = data.get('message', '').strip()
        
        if not session_id or not user_message:
            logging.error(f"❌ Invalid data - session_id: {session_id}, message: '{user_message}'")
            emit('error', {'message': 'Invalid message data'})
            return
            
        # Check if session is blocked
        if moderator.is_session_blocked(session_id):
            emit('bot_response', {
                'message': "This session has been temporarily restricted due to safety concerns.",
                'session_id': session_id,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            })
            return

        # Safety check for user message
        if not moderator.is_safe(user_message):
            blocked_msg = "I can't respond to that message. Please try something else."
            logging.warning(f"Unsafe message blocked: '{user_message}' -> {blocked_msg}")
            emit('bot_response', {
                'message': blocked_msg,
                'session_id': session_id,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            })
            return

        # Get conversation context
        context = conversation_manager.get_session_context(session_id)
        
        # Generate response using HRM model
        bot_response = chatbot.chat(user_message, context)
        
        # Safety check for bot response
        if not moderator.is_safe(bot_response):
            logging.warning(f"Unsafe bot response filtered: '{bot_response}'")
            bot_response = "I apologize, but I cannot provide that response. Let's talk about something else."
        
        logging.info(f"Generated response: {bot_response[:50]}...")
        
        # Store conversation
        conversation_id = conversation_manager.store_conversation(
            session_id, user_message, bot_response
        )
        
        emit('bot_response', {
            'message': bot_response,
            'session_id': session_id,
            'conversation_id': conversation_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        })
        
        logging.info(f"✅ Successfully processed message in session {session_id}")
        
    except Exception as e:
        logging.error(f"Error handling message: {e}")
        emit('error', {'message': 'Sorry, I encountered an error. Please try again.'})

# @socketio.on('feedback')
# def handle_feedback(data):
    """Handle user feedback"""
    try:
        conversation_id = data.get('conversation_id')
        feedback = data.get('feedback')  # 1 for positive, -1 for negative
        correction = data.get('correction')
        
        if not conversation_id or feedback is None:
            emit('error', {'message': 'Invalid feedback data'})
            return
        
        success = conversation_manager.record_feedback(
            conversation_id, feedback, correction
        )
        
        if success:
            # Update the chatbot's learning
            from models import Conversation
            conv = db.session.get(Conversation, conversation_id)
            if conv:
                chatbot.learn_from_feedback(
                    conv.user_message, conv.bot_response, feedback, correction
                )
            
            emit('feedback_received', {
                'message': 'Thank you for your feedback! I\'ll learn from this.',
                'conversation_id': conversation_id
            })
        else:
            emit('error', {'message': 'Failed to record feedback'})
            
    except Exception as e:
        logging.error(f"Error handling feedback: {e}")
        emit('error', {'message': 'Failed to process feedback'})

# @socketio.on('get_history')
# def handle_get_history(data):
    """Handle request for conversation history"""
    try:
        session_id = data.get('session_id')
        limit = data.get('limit', 10)
        
        if not session_id:
            emit('error', {'message': 'Session ID required'})
            return
        
        history = conversation_manager.get_conversation_history(session_id, limit)
        
        emit('conversation_history', {
            'session_id': session_id,
            'history': history
        })
        
    except Exception as e:
        logging.error(f"Error getting history: {e}")
        emit('error', {'message': 'Failed to retrieve conversation history'})

# @socketio.on('clear_session')
# def handle_clear_session(data):
    """Handle request to clear session"""
    try:
        session_id = data.get('session_id')
        
        if not session_id:
            emit('error', {'message': 'Session ID required'})
            return
        
        # Reset session warnings
        moderator.reset_session_warnings(session_id)
        
        # Clear session data
        conversation_manager.cleanup_session(session_id)
        
        # Create new session
        new_session_id = conversation_manager.create_session()
        
        emit('session_cleared', {
            'new_session_id': new_session_id,
            'message': 'Session cleared. Starting fresh!'
        })
        
    except Exception as e:
        logging.error(f"Error clearing session: {e}")
        emit('error', {'message': 'Failed to clear session'})

# Background task to clean up expired sessions
# @socketio.on_error_default
def default_error_handler(e):
    logging.error(f"SocketIO error: {e}")
    # emit('error', {'message': 'Connection error occurred'})

# Periodic cleanup (would typically be handled by a background worker)
import threading
import time

def cleanup_worker():
    """Background worker to clean up expired sessions"""
    while True:
        try:
            conversation_manager.cleanup_expired_sessions()
            time.sleep(3600)  # Run every hour
        except Exception as e:
            logging.error(f"Error in cleanup worker: {e}")
            time.sleep(300)  # Wait 5 minutes on error

# Start cleanup worker
cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
cleanup_thread.start()
