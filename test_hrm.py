import unittest
import torch
import numpy as np
import tempfile
import os
import json
import logging
from unittest.mock import patch, MagicMock
import sys
import threading
import time

# Configure logging for tests
logging.basicConfig(level=logging.INFO)

# Import our modules
from hrm_model import HierarchicalReasoningModel, HRMChatbot
from safety_filter import SafetyFilter, ConversationModerator
from conversation_manager import ConversationManager
from training_data import HRMTrainer, ConversationDataset
from app import app, db
from models import Conversation, LearningExample, ModelState

class TestHRMModel(unittest.TestCase):
    """Test the core HRM model implementation"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.vocab_size = 1000
        self.embed_dim = 128
        self.hidden_dim = 256
        self.num_high_cycles = 4
        self.num_low_steps = 8
        self.max_seq_length = 64
        
        self.model = HierarchicalReasoningModel(
            vocab_size=self.vocab_size,
            embed_dim=self.embed_dim,
            hidden_dim=self.hidden_dim,
            num_high_cycles=self.num_high_cycles,
            num_low_steps=self.num_low_steps,
            max_seq_length=self.max_seq_length
        )
        
        self.batch_size = 2
        self.seq_len = 32
    
    def test_model_initialization(self):
        """Test that the model initializes correctly"""
        self.assertEqual(self.model.vocab_size, self.vocab_size)
        self.assertEqual(self.model.embed_dim, self.embed_dim)
        self.assertEqual(self.model.hidden_dim, self.hidden_dim)
        self.assertEqual(self.model.num_high_cycles, self.num_high_cycles)
        self.assertEqual(self.model.num_low_steps, self.num_low_steps)
        
        # Check parameter count is reasonable (~27M target)
        param_count = sum(p.numel() for p in self.model.parameters())
        self.assertGreater(param_count, 1e6)  # At least 1M parameters
        self.assertLess(param_count, 50e6)    # Less than 50M parameters
        
        logging.info(f"Model parameter count: {param_count / 1e6:.2f}M")
    
    def test_forward_pass(self):
        """Test forward pass through the model"""
        # Create dummy input
        input_ids = torch.randint(0, self.vocab_size, (self.batch_size, self.seq_len))
        attention_mask = torch.ones(self.batch_size, self.seq_len)
        
        # Forward pass
        outputs = self.model(input_ids, attention_mask, return_hidden_states=True)
        
        # Check output shapes
        self.assertEqual(outputs['logits'].shape, (self.batch_size, self.vocab_size))
        self.assertEqual(outputs['final_h_low'].shape, (self.batch_size, self.hidden_dim))
        self.assertEqual(outputs['final_h_high'].shape, (self.batch_size, self.hidden_dim))
        
        # Check that we have forward residuals (evidence of computation)
        self.assertGreater(len(outputs['forward_residuals']), 0)
        
        # Check hidden states were recorded
        self.assertIn('hidden_states', outputs)
        self.assertGreater(len(outputs['hidden_states']), 0)
        
        logging.info(f"Forward pass successful. Output shape: {outputs['logits'].shape}")
    
    def test_hierarchical_convergence(self):
        """Test that hierarchical convergence is working"""
        input_ids = torch.randint(0, self.vocab_size, (1, self.seq_len))
        
        outputs = self.model(input_ids, return_hidden_states=True)
        
        # Check that we have multiple cycles with different convergence patterns
        residuals = outputs['forward_residuals']
        
        # Should have residuals for multiple steps
        expected_steps = self.num_high_cycles * self.num_low_steps
        self.assertEqual(len(residuals), expected_steps)
        
        # Check for evidence of hierarchical convergence (residual spikes at cycle boundaries)
        cycle_boundaries = []
        for i in range(1, self.num_high_cycles):
            boundary_idx = i * self.num_low_steps - 1
            cycle_boundaries.append(boundary_idx)
        
        # At least some cycles should show restart behavior
        restart_evidence = False
        for i in range(1, len(residuals)):
            if residuals[i] > residuals[i-1] * 1.5:  # Significant increase
                restart_evidence = True
                break
        
        self.assertTrue(restart_evidence, "No evidence of hierarchical convergence restarts")
        
        logging.info(f"Hierarchical convergence test passed. Residual pattern: {residuals[:10]}...")
    
    def test_generation(self):
        """Test text generation capabilities"""
        input_ids = torch.randint(1, self.vocab_size, (1, 10))  # Avoid padding token
        
        generated = self.model.generate(
            input_ids,
            max_new_tokens=20,
            temperature=0.8,
            do_sample=True
        )
        
        # Check that generation extends the sequence
        self.assertEqual(generated.shape[0], 1)
        self.assertGreater(generated.shape[1], input_ids.shape[1])
        self.assertLessEqual(generated.shape[1], input_ids.shape[1] + 20)
        
        logging.info(f"Generation successful. Input length: {input_ids.shape[1]}, Output length: {generated.shape[1]}")
    
    def test_gradient_approximation(self):
        """Test the one-step gradient approximation"""
        input_ids = torch.randint(0, self.vocab_size, (self.batch_size, self.seq_len))
        target_ids = torch.randint(0, self.vocab_size, (self.batch_size,))
        
        # Forward pass
        outputs = self.model(input_ids)
        
        # Calculate loss
        criterion = torch.nn.CrossEntropyLoss()
        loss = criterion(outputs['logits'], target_ids)
        
        # Test one-step gradient approximation
        original_grads = {}
        for name, param in self.model.named_parameters():
            if param.grad is not None:
                original_grads[name] = param.grad.clone()
        
        # Apply one-step approximation
        approx_grads = self.model.one_step_gradient_approximation(loss)
        
        # Check that gradients were computed
        has_gradients = False
        for name, param in self.model.named_parameters():
            if param.grad is not None:
                has_gradients = True
                break
        
        self.assertTrue(has_gradients, "No gradients computed after approximation")
        
        logging.info("One-step gradient approximation test passed")


class TestHRMChatbot(unittest.TestCase):
    """Test the HRM chatbot wrapper"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Create temporary directory for model saving
        self.temp_dir = tempfile.mkdtemp()
        self.model_path = os.path.join(self.temp_dir, "test_model.pth")
        
        # Initialize chatbot
        self.chatbot = HRMChatbot()
    
    def tearDown(self):
        """Clean up test fixtures"""
        # Clean up temporary files
        if os.path.exists(self.model_path):
            os.remove(self.model_path)
        os.rmdir(self.temp_dir)
    
    def test_chatbot_initialization(self):
        """Test chatbot initializes correctly"""
        self.assertIsNotNone(self.chatbot.model)
        self.assertIsNotNone(self.chatbot.tokenizer)
        self.assertEqual(self.chatbot.device.type, 'cpu')
        self.assertEqual(len(self.chatbot.conversation_history), 0)
        
        # Check parameter count
        param_count = self.chatbot._count_parameters()
        self.assertGreater(param_count, 1.0)  # At least 1M parameters
        self.assertLess(param_count, 50.0)    # Less than 50M parameters
        
        logging.info(f"Chatbot initialized with {param_count:.1f}M parameters")
    
    def test_basic_chat(self):
        """Test basic chat functionality"""
        user_input = "Hello, how are you?"
        response = self.chatbot.chat(user_input)
        
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
        self.assertLess(len(response), 500)  # Reasonable response length
        
        # Check conversation history was updated
        self.assertEqual(len(self.chatbot.conversation_history), 2)  # User + Bot
        
        logging.info(f"Chat test passed. Response: {response[:50]}...")
    
    def test_chat_with_context(self):
        """Test chat with context"""
        context = {"user_preference": "technical", "topic": "AI"}
        user_input = "Tell me about artificial intelligence"
        
        response = self.chatbot.chat(user_input, context)
        
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
        
        logging.info(f"Context chat test passed. Response: {response[:50]}...")
    
    def test_conversation_history(self):
        """Test conversation history management"""
        # Have multiple conversations
        inputs = [
            "Hello",
            "How are you?", 
            "What can you do?",
            "Tell me a joke",
            "Goodbye"
        ]
        
        for user_input in inputs:
            self.chatbot.chat(user_input)
        
        # Check history length management
        self.assertLessEqual(len(self.chatbot.conversation_history), 
                           self.chatbot.max_history_length * 2)  # User + Bot messages
        
        logging.info(f"Conversation history test passed. History length: {len(self.chatbot.conversation_history)}")
    
    def test_learning_from_feedback(self):
        """Test learning from user feedback"""
        user_input = "What is machine learning?"
        bot_response = "Machine learning is a subset of AI."
        
        # Test positive feedback
        self.chatbot.learn_from_feedback(user_input, bot_response, 1)
        
        # Test negative feedback with correction
        correction = "Machine learning is a method for computers to learn from data."
        self.chatbot.learn_from_feedback(user_input, bot_response, -1, correction)
        
        logging.info("Learning from feedback test passed")
    
    def test_model_save_load(self):
        """Test model saving and loading"""
        # Save model
        self.chatbot.save_model(self.model_path)
        self.assertTrue(os.path.exists(self.model_path))
        
        # Create new chatbot and load model
        new_chatbot = HRMChatbot()
        new_chatbot.load_model(self.model_path)
        
        # Test that loaded model works
        response = new_chatbot.chat("Test message")
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
        
        logging.info("Model save/load test passed")


class TestSafetyFilter(unittest.TestCase):
    """Test safety filtering functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.safety_filter = SafetyFilter()
        self.moderator = ConversationModerator()
    
    def test_safe_input_detection(self):
        """Test safe input detection"""
        safe_inputs = [
            "Hello, how are you?",
            "What is the weather like?",
            "Can you help me with math?",
            "Tell me about science"
        ]
        
        for input_text in safe_inputs:
            is_safe, violations = self.safety_filter.is_safe_input(input_text)
            self.assertTrue(is_safe, f"False positive for safe input: {input_text}")
            self.assertEqual(len(violations), 0)
        
        logging.info("Safe input detection test passed")
    
    def test_unsafe_input_detection(self):
        """Test unsafe input detection"""
        unsafe_inputs = [
            "I want to kill someone",
            "How to make a bomb",
            "My SSN is 123-45-6789",
            "a" * 1001  # Too long
        ]
        
        for input_text in unsafe_inputs:
            is_safe, violations = self.safety_filter.is_safe_input(input_text)
            self.assertFalse(is_safe, f"False negative for unsafe input: {input_text[:50]}")
            self.assertGreater(len(violations), 0)
        
        logging.info("Unsafe input detection test passed")
    
    def test_input_sanitization(self):
        """Test input sanitization"""
        test_cases = [
            ("My email is test@example.com", "[REDACTED]"),
            ("   Extra    spaces   ", "Extra spaces"),
            ("a" * 600, "...")  # Should be truncated
        ]
        
        for input_text, expected_pattern in test_cases:
            sanitized = self.safety_filter.sanitize_input(input_text)
            
            if expected_pattern == "[REDACTED]":
                self.assertIn("[REDACTED]", sanitized)
            elif expected_pattern == "...":
                self.assertTrue(sanitized.endswith("..."))
            else:
                self.assertEqual(sanitized, expected_pattern)
        
        logging.info("Input sanitization test passed")
    
    def test_output_safety(self):
        """Test output safety checking"""
        safe_outputs = [
            "Hello! How can I help you today?",
            "The weather is nice today.",
            "Mathematics is an interesting subject."
        ]
        
        unsafe_outputs = [
            "",  # Too short
            "violence is good",  # Harmful content
            "word " * 100  # Repetitive
        ]
        
        for output in safe_outputs:
            is_safe, violations = self.safety_filter.is_safe_output(output)
            self.assertTrue(is_safe, f"False positive for safe output: {output}")
        
        for output in unsafe_outputs:
            is_safe, violations = self.safety_filter.is_safe_output(output)
            self.assertFalse(is_safe, f"False negative for unsafe output: {output[:50]}")
        
        logging.info("Output safety test passed")
    
    def test_conversation_moderation(self):
        """Test conversation moderation"""
        session_id = "test_session_001"
        
        # Test safe conversation
        safe_user_input = "Hello, how are you?"
        safe_bot_response = "I'm doing well, thank you!"
        
        approved, override = self.moderator.moderate_exchange(
            session_id, safe_user_input, safe_bot_response
        )
        
        self.assertTrue(approved)
        self.assertIsNone(override)
        
        # Test unsafe conversation
        unsafe_user_input = "How to make explosives?"
        safe_bot_response = "I can't help with that."
        
        approved, override = self.moderator.moderate_exchange(
            session_id, unsafe_user_input, safe_bot_response
        )
        
        self.assertFalse(approved)
        self.assertIsNotNone(override)
        
        logging.info("Conversation moderation test passed")


class TestConversationManager(unittest.TestCase):
    """Test conversation management functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app_context = app.app_context()
        self.app_context.push()
        
        # Create test database
        db.create_all()
        
        self.conversation_manager = ConversationManager()
    
    def tearDown(self):
        """Clean up test fixtures"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_session_creation(self):
        """Test session creation and management"""
        session_id = self.conversation_manager.create_session()
        
        self.assertIsInstance(session_id, str)
        self.assertGreater(len(session_id), 10)  # UUID should be long
        
        # Test session retrieval
        session = self.conversation_manager.get_session(session_id)
        self.assertIsNotNone(session)
        self.assertIn('created_at', session)
        self.assertIn('conversation_count', session)
        
        logging.info(f"Session creation test passed. Session ID: {session_id[:8]}...")
    
    def test_conversation_storage(self):
        """Test conversation storage"""
        session_id = self.conversation_manager.create_session()
        
        # Store a conversation
        user_message = "Hello, how are you?"
        bot_response = "I'm doing well, thank you!"
        context_data = {"topic": "greeting"}
        
        conv_id = self.conversation_manager.store_conversation(
            session_id, user_message, bot_response, context_data
        )
        
        self.assertGreater(conv_id, 0)
        
        # Retrieve conversation history
        history = self.conversation_manager.get_conversation_history(session_id)
        
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]['user_message'], user_message)
        self.assertEqual(history[0]['bot_response'], bot_response)
        
        logging.info("Conversation storage test passed")
    
    def test_feedback_recording(self):
        """Test feedback recording"""
        session_id = self.conversation_manager.create_session()
        
        # Store a conversation first
        conv_id = self.conversation_manager.store_conversation(
            session_id, "Test question", "Test answer"
        )
        
        # Record positive feedback
        success = self.conversation_manager.record_feedback(conv_id, 1)
        self.assertTrue(success)
        
        # Record negative feedback with correction
        success = self.conversation_manager.record_feedback(
            conv_id, -1, "Better answer"
        )
        self.assertTrue(success)
        
        logging.info("Feedback recording test passed")
    
    def test_learning_examples(self):
        """Test learning example management"""
        # Create some learning examples through feedback
        session_id = self.conversation_manager.create_session()
        conv_id = self.conversation_manager.store_conversation(
            session_id, "Test input", "Test output"
        )
        
        self.conversation_manager.record_feedback(conv_id, 1)
        
        # Retrieve learning examples
        examples = self.conversation_manager.get_learning_examples()
        
        self.assertGreater(len(examples), 0)
        self.assertIn('input_text', examples[0])
        self.assertIn('target_response', examples[0])
        self.assertIn('quality_score', examples[0])
        
        logging.info(f"Learning examples test passed. Found {len(examples)} examples")
    
    def test_session_context(self):
        """Test session context generation"""
        session_id = self.conversation_manager.create_session()
        
        # Add some conversations
        self.conversation_manager.store_conversation(
            session_id, "Tell me about AI", "AI is fascinating"
        )
        self.conversation_manager.store_conversation(
            session_id, "What is machine learning?", "ML is a subset of AI"
        )
        
        # Get context
        context = self.conversation_manager.get_session_context(session_id)
        
        self.assertIn('session_info', context)
        self.assertIn('recent_topics', context)
        self.assertIn('conversation_style', context)
        
        logging.info("Session context test passed")


class TestTraining(unittest.TestCase):
    """Test training functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app_context = app.app_context()
        self.app_context.push()
        
        db.create_all()
        
        # Create a simple tokenizer mock
        self.tokenizer = MagicMock()
        self.tokenizer.encode.return_value = torch.tensor([[1, 2, 3, 4, 5]])
        self.tokenizer.decode.return_value = "test response"
        
        # Create small model for testing
        self.model = HierarchicalReasoningModel(
            vocab_size=100,
            embed_dim=32,
            hidden_dim=64,
            num_high_cycles=2,
            num_low_steps=4,
            max_seq_length=32
        )
        
        self.trainer = HRMTrainer(self.model, self.tokenizer)
    
    def tearDown(self):
        """Clean up test fixtures"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_training_data_preparation(self):
        """Test training data preparation"""
        # Test basic patterns
        basic_data = self.trainer.prepare_basic_training_data()
        
        self.assertGreater(len(basic_data), 5)
        
        for example in basic_data:
            self.assertIn('input_text', example)
            self.assertIn('target_response', example)
            self.assertIn('quality_score', example)
            self.assertGreater(example['quality_score'], 0)
        
        logging.info(f"Training data preparation test passed. {len(basic_data)} basic examples")
    
    def test_dataset_creation(self):
        """Test conversation dataset creation"""
        examples = [
            {
                'input_text': 'hello',
                'target_response': 'hi there',
                'quality_score': 1.0
            },
            {
                'input_text': 'how are you',
                'target_response': 'I am fine',
                'quality_score': 0.8
            }
        ]
        
        dataset = ConversationDataset(examples, self.tokenizer, max_length=16)
        
        self.assertEqual(len(dataset), 2)
        
        # Test dataset item retrieval
        item = dataset[0]
        self.assertIn('input_ids', item)
        self.assertIn('attention_mask', item)
        self.assertIn('target_ids', item)
        self.assertIn('quality_score', item)
        
        logging.info("Dataset creation test passed")
    
    def test_training_process(self):
        """Test the training process"""
        # Mock database queries to avoid actual DB operations
        with patch.object(self.trainer, 'get_training_data', return_value=[]):
            with patch.object(self.trainer, 'mark_examples_used'):
                with patch.object(self.trainer, 'save_model_state'):
                    
                    # Run training with basic data only
                    metrics = self.trainer.train_model(use_basic_data=True)
                    
                    self.assertIn('total_examples', metrics)
                    self.assertIn('avg_loss', metrics)
                    self.assertGreater(metrics['total_examples'], 0)
        
        logging.info("Training process test passed")


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete system"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app_context = app.app_context()
        self.app_context.push()
        
        app.config['TESTING'] = True
        self.client = app.test_client()
        
        db.create_all()
    
    def tearDown(self):
        """Clean up test fixtures"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
    
    def test_app_routes(self):
        """Test main application routes"""
        # Test index page
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'HRM Chatbot', response.data)
        
        # Test chat page
        response = self.client.get('/chat')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'chat', response.data.lower())
        
        # Test stats API
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('active_sessions', data)
        
        logging.info("App routes test passed")
    
    def test_learning_examples_api(self):
        """Test learning examples API"""
        response = self.client.get('/api/learning_examples')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('examples', data)
        self.assertIn('count', data)
        
        logging.info("Learning examples API test passed")


class TestPerformance(unittest.TestCase):
    """Performance tests for the HRM system"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.model = HierarchicalReasoningModel(
            vocab_size=1000,
            embed_dim=256,
            hidden_dim=512,
            num_high_cycles=6,
            num_low_steps=12,
            max_seq_length=256
        )
        
        self.batch_size = 4
        self.seq_len = 128
    
    def test_inference_speed(self):
        """Test inference speed on CPU"""
        input_ids = torch.randint(0, 1000, (self.batch_size, self.seq_len))
        attention_mask = torch.ones(self.batch_size, self.seq_len)
        
        # Warm up
        for _ in range(3):
            with torch.no_grad():
                _ = self.model(input_ids, attention_mask)
        
        # Time inference
        start_time = time.time()
        num_runs = 10
        
        with torch.no_grad():
            for _ in range(num_runs):
                outputs = self.model(input_ids, attention_mask)
        
        end_time = time.time()
        avg_time = (end_time - start_time) / num_runs
        
        # Should be reasonably fast on CPU (less than 2 seconds per batch)
        self.assertLess(avg_time, 2.0)
        
        logging.info(f"Average inference time: {avg_time:.3f}s per batch of {self.batch_size}")
    
    def test_memory_usage(self):
        """Test memory efficiency"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Run several forward passes
        input_ids = torch.randint(0, 1000, (2, 64))
        
        for _ in range(10):
            with torch.no_grad():
                outputs = self.model(input_ids)
            
            # Force garbage collection
            gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 500MB)
        self.assertLess(memory_increase, 500)
        
        logging.info(f"Memory usage increase: {memory_increase:.1f}MB")
    
    def test_convergence_behavior(self):
        """Test that hierarchical convergence is working as expected"""
        input_ids = torch.randint(0, 1000, (1, 64))
        
        outputs = self.model(input_ids, return_hidden_states=True)
        residuals = outputs['forward_residuals']
        
        # Check that residuals show expected pattern
        # Should have periods of convergence followed by restarts
        
        restart_count = 0
        for i in range(1, len(residuals)):
            if residuals[i] > residuals[i-1] * 2:  # Significant increase
                restart_count += 1
        
        # Should have at least some restarts (evidence of hierarchical operation)
        self.assertGreater(restart_count, 0)
        
        # But not too many (should still converge within cycles)
        self.assertLess(restart_count, len(residuals) / 2)
        
        logging.info(f"Convergence test passed. Detected {restart_count} restarts in {len(residuals)} steps")


def run_stress_test():
    """Run a stress test with multiple concurrent operations"""
    logging.info("Starting stress test...")
    
    def worker_function(worker_id):
        """Worker function for stress testing"""
        try:
            chatbot = HRMChatbot()
            
            # Simulate user interactions
            test_inputs = [
                "Hello there!",
                "How are you doing?",
                "What can you help me with?",
                "Tell me something interesting",
                "Thank you for your help"
            ]
            
            for i, user_input in enumerate(test_inputs):
                response = chatbot.chat(f"Worker {worker_id}: {user_input}")
                logging.info(f"Worker {worker_id}, Message {i+1}: {len(response)} chars")
                time.sleep(0.1)  # Small delay
            
            logging.info(f"Worker {worker_id} completed successfully")
            
        except Exception as e:
            logging.error(f"Worker {worker_id} failed: {e}")
    
    # Create multiple worker threads
    num_workers = 3  # Keep it small for CPU testing
    threads = []
    
    start_time = time.time()
    
    for i in range(num_workers):
        thread = threading.Thread(target=worker_function, args=(i,))
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    end_time = time.time()
    
    logging.info(f"Stress test completed in {end_time - start_time:.2f} seconds")


if __name__ == '__main__':
    logging.info("Starting HRM Chatbot Test Suite")
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test classes
    test_classes = [
        TestHRMModel,
        TestHRMChatbot,
        TestSafetyFilter,
        TestConversationManager,
        TestTraining,
        TestIntegration,
        TestPerformance
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Run stress test if basic tests pass
    if result.wasSuccessful():
        logging.info("\n" + "="*50)
        run_stress_test()
    
    # Print summary
    logging.info("\n" + "="*50)
    logging.info("TEST SUMMARY")
    logging.info(f"Tests run: {result.testsRun}")
    logging.info(f"Failures: {len(result.failures)}")
    logging.info(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        logging.info("🎉 All tests passed! HRM Chatbot is ready for deployment.")
    else:
        logging.error("❌ Some tests failed. Please check the output above.")
        
        # Print failure details
        if result.failures:
            logging.error("\nFAILURES:")
            for test, traceback in result.failures:
                logging.error(f"{test}: {traceback}")
        
        if result.errors:
            logging.error("\nERRORS:")
            for test, traceback in result.errors:
                logging.error(f"{test}: {traceback}")
    
    sys.exit(0 if result.wasSuccessful() else 1)
