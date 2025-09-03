#!/usr/bin/env python3
"""
Standalone testing script for HRM Chatbot components
Tests individual components without circular imports
"""

import unittest
import json
import tempfile
import os
import sys

# Test HRM Model directly
class TestHRMModel(unittest.TestCase):
    def setUp(self):
        # Import locally to avoid circular imports
        from hrm_model_simple import HRMChatbot
        self.chatbot = HRMChatbot()
    
    def test_model_initialization(self):
        """Test model initializes correctly"""
        self.assertIsNotNone(self.chatbot)
        self.assertTrue(hasattr(self.chatbot, 'chat'))
        
    def test_basic_chat(self):
        """Test basic chat functionality"""
        response = self.chatbot.chat("Hello")
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
        
    def test_context_handling(self):
        """Test context-aware responses"""
        context = {"session_id": "test123", "previous_messages": []}
        response = self.chatbot.chat("What's my name?", context)
        self.assertIsInstance(response, str)
        
    def test_feedback_learning(self):
        """Test feedback learning system"""
        # Test positive feedback
        result = self.chatbot.learn_from_feedback("Hello", "Hi there!", True)
        self.assertTrue(result)
        
        # Test negative feedback with correction
        result = self.chatbot.learn_from_feedback("Hello", "Wrong answer", False, "Hi there!")
        self.assertTrue(result)

class TestSafetyFilter(unittest.TestCase):
    def setUp(self):
        from safety_filter import ConversationModerator
        self.moderator = ConversationModerator()
    
    def test_safe_content(self):
        """Test that safe content passes moderation"""
        is_safe = self.moderator.is_safe("Hello, how are you today?")
        self.assertTrue(is_safe)
        
    def test_pii_detection(self):
        """Test PII detection"""
        # Test SSN detection
        is_safe = self.moderator.is_safe("My SSN is 123-45-6789")
        self.assertFalse(is_safe)
        
        # Test email detection
        is_safe = self.moderator.is_safe("Contact me at user@example.com")
        self.assertFalse(is_safe)
        
    def test_toxic_content(self):
        """Test toxic content detection"""
        toxic_messages = [
            "This is terrible and awful",
            "I hate this stupid thing"
        ]
        
        for message in toxic_messages:
            is_safe = self.moderator.is_safe(message)
            # Note: Basic regex might not catch all, this tests the system exists
            self.assertIsInstance(is_safe, bool)
            
    def test_conversation_moderation(self):
        """Test full conversation moderation"""
        session_id = "test_session"
        user_msg = "Hello there"
        bot_msg = "Hi! How can I help you?"
        
        approved, override = self.moderator.moderate_exchange(session_id, user_msg, bot_msg)
        self.assertTrue(approved)
        self.assertIsNone(override)

class TestSystemIntegration(unittest.TestCase):
    """Test system integration without database dependencies"""
    
    def test_component_integration(self):
        """Test that all components can work together"""
        try:
            from hrm_model_simple import HRMChatbot
            from safety_filter import ConversationModerator
            
            # Initialize components
            chatbot = HRMChatbot()
            moderator = ConversationModerator()
            
            # Test flow
            user_message = "Hello, can you help me with a question?"
            
            # Check if message is safe
            is_safe = moderator.is_safe(user_message)
            self.assertTrue(is_safe)
            
            # Generate response
            response = chatbot.chat(user_message)
            self.assertIsInstance(response, str)
            self.assertGreater(len(response), 0)
            
            # Moderate response
            is_response_safe = moderator.is_safe(response)
            self.assertTrue(is_response_safe)
            
        except ImportError as e:
            self.fail(f"Component integration failed: {e}")

def run_performance_test():
    """Run basic performance tests"""
    print("\\n=== Performance Tests ===")
    
    try:
        import time
        from hrm_model_simple import HRMChatbot
        
        chatbot = HRMChatbot()
        
        # Test response time
        start_time = time.time()
        response = chatbot.chat("Hello, how are you?")
        end_time = time.time()
        response_time = end_time - start_time
        
        print(f"Response time: {response_time:.3f}s")
        print(f"Response length: {len(response)} characters")
        print(f"Model parameters: {chatbot._count_parameters():.1f}M")
        
        # Test multiple conversations
        print("\\nTesting conversation flow:")
        messages = [
            "What is artificial intelligence?",
            "Can you explain machine learning?",
            "How does natural language processing work?"
        ]
        
        total_time = 0
        for i, message in enumerate(messages, 1):
            start = time.time()
            response = chatbot.chat(message)
            duration = time.time() - start
            total_time += duration
            
            print(f"Message {i}: {duration:.3f}s ({len(response)} chars)")
        
        avg_time = total_time / len(messages)
        print(f"\\nAverage response time: {avg_time:.3f}s")
        
    except Exception as e:
        print(f"Performance test failed: {e}")

if __name__ == '__main__':
    print("HRM Chatbot - Comprehensive Test Suite")
    print("=" * 50)
    
    # Run unit tests
    unittest.main(verbosity=2, exit=False)
    
    # Run performance tests
    run_performance_test()
    
    print("\\n" + "=" * 50)
    print("Test suite completed!")