#!/usr/bin/env python3
"""
Direct test of the HRM chatbot functionality
"""

import sys
sys.path.append('.')

from hrm_model_simple import HRMChatbot
from safety_filter import ConversationModerator
from conversation_manager import ConversationManager

def test_chatbot_directly():
    print("Testing HRM Chatbot directly...")
    
    # Initialize components
    chatbot = HRMChatbot()
    moderator = ConversationModerator()
    conversation_manager = ConversationManager()
    
    # Test basic chat
    print("Testing basic chat:")
    response = chatbot.chat("Hi")
    print(f"User: Hi")
    print(f"Bot: {response}")
    
    # Test with context
    print("\nTesting with context:")
    session_id = conversation_manager.create_session()
    context = conversation_manager.get_session_context(session_id)
    
    response2 = chatbot.chat("How are you?", context)
    print(f"User: How are you?")
    print(f"Bot: {response2}")
    
    # Test safety filter
    print("\nTesting safety filter:")
    safe = moderator.is_safe("Hello there!")
    print(f"Is 'Hello there!' safe? {safe}")
    
    unsafe = moderator.is_safe("my email is test@example.com")
    print(f"Is 'my email is test@example.com' safe? {unsafe}")
    
    print("\nDirect test completed successfully!")

if __name__ == "__main__":
    test_chatbot_directly()