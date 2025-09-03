"""
Chat Middleware - Gunicorn-Compatible Real-time Chat
Uses Server-Sent Events and AJAX polling instead of WebSockets
"""
import json
import time
import uuid
from threading import Thread, Event
from queue import Queue, Empty
import logging

class ChatMiddleware:
    def __init__(self):
        self.active_sessions = {}
        self.message_queues = {}
        self.response_events = {}
        
    def create_session(self, session_id):
        """Create a new chat session"""
        if session_id not in self.active_sessions:
            self.active_sessions[session_id] = {
                'created': time.time(),
                'last_activity': time.time()
            }
            self.message_queues[session_id] = Queue()
            self.response_events[session_id] = Event()
        return session_id
    
    def send_message(self, session_id, message, hrm_chatbot):
        """Process message and queue response"""
        if session_id not in self.active_sessions:
            return None
            
        self.active_sessions[session_id]['last_activity'] = time.time()
        
        # Process in background thread
        def process_message():
            try:
                logging.info(f"Processing message for session {session_id}: {message[:50]}...")
                # Generate HRM response
                response = hrm_chatbot.chat(message)
                logging.info(f"Generated response length: {len(response) if response else 0}")
                
                # Queue the response
                self.message_queues[session_id].put({
                    'type': 'bot_response',
                    'message': response,
                    'user_message': message,  # Include original user message
                    'timestamp': time.time(),
                    'session_id': session_id
                })
                
                # Signal that response is ready
                self.response_events[session_id].set()
                logging.info(f"Response queued and event set for session {session_id}")
                
            except Exception as e:
                logging.error(f"Error processing message: {e}", exc_info=True)
                self.message_queues[session_id].put({
                    'type': 'error',
                    'message': 'Sorry, I encountered an error processing your message.',
                    'timestamp': time.time(),
                    'session_id': session_id
                })
                self.response_events[session_id].set()
        
        Thread(target=process_message, daemon=True).start()
        return "Message received and processing..."
    
    def get_response(self, session_id, timeout=30):
        """Get response for session (blocking with timeout)"""
        if session_id not in self.active_sessions:
            return None
            
        try:
            # Wait for response with timeout
            if self.response_events[session_id].wait(timeout):
                response = self.message_queues[session_id].get_nowait()
                self.response_events[session_id].clear()
                return response
            else:
                return {'type': 'timeout', 'message': 'Request timed out'}
        except Empty:
            return None
    
    def cleanup_old_sessions(self, max_age=3600):
        """Clean up sessions older than max_age seconds"""
        current_time = time.time()
        to_remove = []
        
        for session_id, data in self.active_sessions.items():
            if current_time - data['last_activity'] > max_age:
                to_remove.append(session_id)
        
        for session_id in to_remove:
            self.active_sessions.pop(session_id, None)
            self.message_queues.pop(session_id, None)
            self.response_events.pop(session_id, None)

# Global middleware instance
chat_middleware = ChatMiddleware()