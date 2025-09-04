#!/usr/bin/env python3
import uuid
import threading
import json
import logging
import time
from datetime import datetime
from flask import render_template, request, jsonify, session, Response
# SocketIO imports removed for HTTP-only approach
from app import app, db
from chat_middleware import chat_middleware
try:
    from hrm_model import HRMChatbot
except ImportError:
    from hrm_model_simple import HRMChatbot

from conversation_ai import ConversationalAI

from conversation_manager import ConversationManager
from safety_filter import SafetyFilter
from memory_system import memory_system
from domain_specialist import domain_system
from zkp_identity import zkp_identity_system

# Initialize components
conversation_manager = ConversationManager()
moderator = SafetyFilter()
chatbot = HRMChatbot()
conversation_ai = ConversationalAI()

@app.route('/')
def index():
    """Homepage with project info"""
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

@app.route('/api/system-prompt', methods=['GET'])
def get_system_prompt():
    """Get the current system prompt"""
    try:
        return jsonify({
            'status': 'success',
            'system_prompt': conversation_ai.get_system_prompt()
        })
    except Exception as e:
        logging.error(f"Error getting system prompt: {e}")
        return jsonify({'error': 'Unable to retrieve system prompt'}), 500

@app.route('/api/system-prompt', methods=['POST'])
def update_system_prompt():
    """Update the system prompt"""
    try:
        data = request.get_json()
        new_prompt = data.get('system_prompt', '').strip()
        
        if not new_prompt:
            return jsonify({
                'status': 'error',
                'error': 'System prompt cannot be empty'
            }), 400
        
        success = conversation_ai.update_system_prompt(new_prompt)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': 'System prompt updated successfully'
            })
        else:
            return jsonify({
                'status': 'error',
                'error': 'Failed to update system prompt'
            }), 500
            
    except Exception as e:
        logging.error(f"Error updating system prompt: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

# New Gunicorn-Compatible Chat API
@app.route('/api/chat/send', methods=['POST'])
def send_chat_message():
    """Send message via HTTP (Gunicorn compatible) - DIRECT APPROACH"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        message = data.get('message', '').strip()
        
        if not session_id or not message:
            return jsonify({
                'status': 'error',
                'error': 'Missing session_id or message'
            }), 400
        
        # Initialize global storage if needed
        if not hasattr(app, 'processing_sessions'):
            app.processing_sessions = set()
        if not hasattr(app, 'chat_responses'):
            app.chat_responses = {}
        if not hasattr(app, 'processed_messages'):
            app.processed_messages = {}
            
        # Create unique message ID to prevent duplicate processing
        message_id = f"{session_id}:{hash(message)}:{int(time.time())}"
        
        # Check if this exact message was already processed recently
        if message_id in app.processed_messages:
            return jsonify({
                'status': 'success',
                'message': 'Message already processed'
            })
            
        # Check if this session is already processing
        if session_id in app.processing_sessions:
            return jsonify({
                'status': 'error',
                'error': 'Please wait - previous message is still processing'
            }), 429
        
        # Mark session as processing
        app.processing_sessions.add(session_id)
        app.processed_messages[message_id] = time.time()
        
        try:
            # Clear any old response for this session
            if session_id in app.chat_responses:
                del app.chat_responses[session_id]
            
            # Get memory-enhanced context
            base_context = conversation_manager.get_session_context(session_id)
            enhanced_context = memory_system.get_memory_enhanced_context(session_id, base_context)
            
            # Use the original HRM model with enhanced context
            chat_result = chatbot.chat_with_reasoning(message, enhanced_context)
            response = chat_result['response']
            logging.info(f"HRM-generated response: {response[:100]}...")
            
            # Update memory system with conversation data
            conversation_data = {
                'user_message': message,
                'bot_response': response,
                'reasoning_trace': chat_result.get('reasoning_trace', []),
                'session_id': session_id,
                'timestamp': datetime.now().isoformat()
            }
            memory_system.update_user_memory(session_id, conversation_data)
            
            app.chat_responses[session_id] = {
                'message': response,
                'user_message': message,
                'timestamp': time.time(),
                'message_id': message_id,
                'reasoning_trace': chat_result.get('reasoning_trace', []),
                'reasoning_depth': chat_result.get('reasoning_depth', 0),
                'final_high_state': chat_result.get('final_high_state', {}),
                'final_low_state': chat_result.get('final_low_state', {})
            }
            
            return jsonify({
                'status': 'success',
                'message': 'Response ready'
            })
            
        except Exception as e:
            logging.error(f"Direct chat error: {e}")
            return jsonify({
                'status': 'error', 
                'error': str(e)
            }), 500
        finally:
            # Always remove from processing set
            app.processing_sessions.discard(session_id)
        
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
        # Get from global storage instead of middleware
        if not hasattr(app, 'chat_responses') or session_id not in app.chat_responses:
            return jsonify({
                'status': 'no_response',
                'message': 'No response available'
            })
            
        response_data = app.chat_responses[session_id]
        
        # Check if this response has already been retrieved
        if response_data.get('retrieved', False):
            return jsonify({
                'status': 'no_response',
                'message': 'Response already retrieved'
            })
        
        # Mark as retrieved to prevent duplicate retrieval
        response_data['retrieved'] = True
        
        # Store in conversation history only once
        if 'conversation_id' not in response_data:
            conversation_id = conversation_manager.store_conversation(
                session_id, 
                response_data.get('user_message', "(user message)"), 
                response_data['message']
            )
            response_data['conversation_id'] = conversation_id
        
        response = {
            'type': 'bot_response',
            'message': response_data['message'],
            'timestamp': response_data['timestamp'],
            'conversation_id': str(response_data['conversation_id']) if response_data['conversation_id'] else None,
            'reasoning_trace': response_data.get('reasoning_trace', []),
            'reasoning_depth': response_data.get('reasoning_depth', 0),
            'final_high_state': response_data.get('final_high_state', {}),
            'final_low_state': response_data.get('final_low_state', {})
        }
        
        # Clean up old responses after a delay to prevent memory leaks
        def cleanup_response():
            time.sleep(30)  # Wait 30 seconds
            if session_id in app.chat_responses:
                del app.chat_responses[session_id]
        
        threading.Thread(target=cleanup_response, daemon=True).start()
        
        return jsonify({
            'status': 'success',
            'response': response
        })
            
    except Exception as e:
        logging.error(f"Error in get_chat_response: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

@app.route('/api/chat/history/<session_id>')
def get_chat_history(session_id):
    """Get conversation history for a session"""
    try:
        # Get conversations for this session
        conversations = conversation_manager.get_session_conversations(session_id)
        
        # Format conversations for display
        formatted_conversations = []
        for conv in conversations:
            formatted_conversations.append({
                'user_message': conv.user_message,
                'bot_response': conv.bot_response,
                'timestamp': conv.timestamp.isoformat() if conv.timestamp else None,
                'feedback_score': conv.user_feedback
            })
        
        return jsonify({
            'status': 'success',
            'conversations': formatted_conversations,
            'total': len(formatted_conversations)
        })
        
    except Exception as e:
        logging.error(f"Error getting chat history: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e),
            'conversations': [],
            'total': 0
        }), 500

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    """Submit feedback for a conversation"""
    try:
        data = request.get_json()
        conversation_id = data.get('conversation_id')
        feedback = data.get('feedback')  # 1 for positive, -1 for negative
        
        if not conversation_id or feedback is None:
            return jsonify({
                'status': 'error',
                'error': 'Missing conversation_id or feedback'
            }), 400
        
        # Skip temp conversation IDs
        if conversation_id == 'temp':
            return jsonify({
                'status': 'success',
                'message': 'Feedback recorded (temporary)'
            })
        
        # Record feedback
        success = conversation_manager.record_feedback(
            int(conversation_id), 
            feedback
        )
        
        if success:
            return jsonify({
                'status': 'success',
                'message': 'Feedback recorded successfully'
            })
        else:
            return jsonify({
                'status': 'error',
                'error': 'Failed to record feedback'
            }), 500
            
    except Exception as e:
        logging.error(f"Error submitting feedback: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

# All SocketIO handlers are disabled for HTTP-only Gunicorn compatibility
# The middleware and HTTP API endpoints above handle all chat functionality

# Background cleanup worker
def cleanup_worker():
    """Background worker to clean up expired sessions and old messages"""
    while True:
        try:
            conversation_manager.cleanup_expired_sessions()
            
            # Clean up old processed messages (older than 1 hour)
            if hasattr(app, 'processed_messages'):
                current_time = time.time()
                old_messages = [msg_id for msg_id, timestamp in app.processed_messages.items() 
                              if current_time - timestamp > 3600]
                for msg_id in old_messages:
                    del app.processed_messages[msg_id]
                
                if old_messages:
                    logging.info(f"Cleaned up {len(old_messages)} old processed messages")
            
            time.sleep(3600)  # Run every hour
        except Exception as e:
            logging.error(f"Error in cleanup worker: {e}")
            time.sleep(300)  # Wait 5 minutes on error

# Start cleanup worker
cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
cleanup_thread.start()

@app.route('/api/system-prompt', methods=['GET', 'POST'])
def system_prompt():
    """Get or update system prompt"""
    if request.method == 'GET':
        # Return current system prompt
        default_prompt = "You are a helpful AI assistant powered by a Hierarchical Reasoning Model."
        current_prompt = session.get('system_prompt', default_prompt)
        return jsonify({
            'status': 'success',
            'system_prompt': current_prompt
        })
    
    elif request.method == 'POST':
        # Update system prompt
        data = request.get_json()
        if not data or 'system_prompt' not in data:
            return jsonify({'status': 'error', 'error': 'No system_prompt provided'}), 400
        
        new_prompt = data['system_prompt'].strip()
        if not new_prompt:
            return jsonify({'status': 'error', 'error': 'System prompt cannot be empty'}), 400
        
        # Store in session
        session['system_prompt'] = new_prompt
        
        return jsonify({
            'status': 'success',
            'message': 'System prompt updated successfully'
        })

@app.route('/api/export-conversation', methods=['GET'])
def export_conversation():
    """Export current conversation data"""
    try:
        session_id = session.get('session_id')
        if not session_id:
            return jsonify({'error': 'No active session'}), 400
        
        # Get conversation history
        conversations = conversation_manager.get_session_conversations(session_id, limit=100)
        
        export_data = {
            'session_id': session_id,
            'exported_at': datetime.now().isoformat(),
            'conversation_count': len(conversations),
            'conversations': [conv.to_dict() for conv in conversations],
            'metadata': {
                'hrm_version': '1.0',
                'export_format': 'json'
            }
        }
        
        return jsonify(export_data)
    
    except Exception as e:
        logging.error(f"Error exporting conversation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/zkp-identity', methods=['POST'])
def zkp_identity():
    """Handle zero-knowledge proof identity verification"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        behavioral_signature = data.get('behavioral_signature', {})
        session_data = data.get('session_data', {})
        
        # Add current message to session data
        current_message = request.form.get('message') or session_data.get('current_message', '')
        session_data['current_message'] = current_message
        session_data['conversation_history'] = []  # Would get from session
        
        # Identify user using ZKP
        identity_commitment, handle, confidence = zkp_identity_system.identify_user(session_data)
        
        return jsonify({
            'status': 'success',
            'identity_commitment': identity_commitment,
            'handle': handle,
            'confidence': round(confidence, 3),
            'is_new_user': confidence >= 0.95,  # New identity if very high confidence
            'privacy_preserved': True
        })
    
    except Exception as e:
        logging.error(f"Error in ZKP identity: {e}")
        return jsonify({'error': 'Identity processing failed'}), 500

@app.route('/api/zkp-new-handle', methods=['POST'])
def zkp_new_handle():
    """Generate new disposable handle for existing identity"""
    try:
        data = request.get_json()
        if not data or 'identity_commitment' not in data:
            return jsonify({'error': 'Identity commitment required'}), 400
        
        identity_commitment = data['identity_commitment']
        desired_handle = data.get('desired_handle')
        
        # Generate new handle for this identity
        new_handle = zkp_identity_system.handle_manager.generate_handle(
            identity_commitment, desired_handle
        )
        
        return jsonify({
            'status': 'success',
            'new_handle': new_handle,
            'identity_commitment': identity_commitment[:16] + '...',  # Truncated for security
            'privacy_preserved': True
        })
    
    except Exception as e:
        logging.error(f"Error generating new handle: {e}")
        return jsonify({'error': 'Handle generation failed'}), 500