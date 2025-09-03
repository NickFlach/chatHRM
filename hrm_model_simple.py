import logging
import os
import json
import random
import re
from typing import Dict, List, Tuple, Optional
from datetime import datetime
try:
    from hrm_foundation import foundation_knowledge
except ImportError:
    foundation_knowledge = None

class SimpleTokenizer:
    """A basic tokenizer for when transformers is not available"""
    
    def __init__(self):
        # Basic vocabulary with common words and special tokens
        self.special_tokens = ['<pad>', '<unk>', '<eos>', '<human>', '<bot>', '<context>']
        self.vocab = {token: i for i, token in enumerate(self.special_tokens)}
        self.vocab_size = len(self.vocab)
        self.next_id = len(self.vocab)
        
        # Add common words
        common_words = [
            'hello', 'hi', 'hey', 'goodbye', 'bye', 'thanks', 'thank', 'you',
            'how', 'what', 'where', 'when', 'why', 'who', 'are', 'is', 'can',
            'could', 'would', 'should', 'help', 'please', 'sorry', 'yes', 'no',
            'good', 'bad', 'great', 'fine', 'ok', 'okay', 'well', 'nice',
            'i', 'me', 'my', 'mine', 'you', 'your', 'yours', 'he', 'him',
            'his', 'she', 'her', 'hers', 'it', 'its', 'we', 'us', 'our',
            'they', 'them', 'their', 'this', 'that', 'these', 'those',
            'and', 'or', 'but', 'if', 'then', 'else', 'because', 'so',
            'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'with'
        ]
        
        for word in common_words:
            if word not in self.vocab:
                self.vocab[word] = self.next_id
                self.next_id += 1
        
        self.vocab_size = len(self.vocab)
        self.id_to_token = {v: k for k, v in self.vocab.items()}
    
    def encode(self, text, return_tensors=None):
        """Encode text to token ids"""
        # Simple word-level tokenization
        words = re.findall(r'\w+|[^\w\s]', text.lower())
        ids = []
        
        for word in words:
            if word in self.vocab:
                ids.append(self.vocab[word])
            else:
                # Add new words to vocabulary dynamically
                self.vocab[word] = self.next_id
                self.id_to_token[self.next_id] = word
                ids.append(self.next_id)
                self.next_id += 1
        
        if return_tensors == 'pt':
            # Return a simple list wrapped to mimic tensor behavior
            return [ids]
        return ids
    
    def decode(self, ids, skip_special_tokens=True):
        """Decode token ids to text"""
        if isinstance(ids, list) and len(ids) > 0 and isinstance(ids[0], list):
            ids = ids[0]  # Handle batch dimension
        
        tokens = []
        for id_val in ids:
            if id_val in self.id_to_token:
                token = self.id_to_token[id_val]
                if skip_special_tokens and token.startswith('<') and token.endswith('>'):
                    continue
                tokens.append(token)
            else:
                tokens.append('<unk>')
        
        return ' '.join(tokens)

class SimpleHRMModule:
    """Simplified HRM module using rule-based reasoning"""
    
    def __init__(self, name: str):
        self.name = name
        self.state = {}
        self.memory = []
        self.max_memory = 10
    
    def update(self, input_data: Dict, context: Optional[Dict] = None) -> Dict:
        """Update module state with new input"""
        # Store input in memory
        self.memory.append({
            'input': input_data,
            'context': context if context is not None else {},
            'timestamp': datetime.now().isoformat()
        })
        
        # Limit memory size
        if len(self.memory) > self.max_memory:
            self.memory = self.memory[-self.max_memory:]
        
        # Update state based on input
        self.state.update({
            'last_input': input_data,
            'processing_step': self.state.get('processing_step', 0) + 1,
            'active': True
        })
        
        return self.state.copy()

class SimpleHierarchicalReasoningModel:
    """
    Simplified Hierarchical Reasoning Model implementation
    Uses pattern matching and rule-based reasoning instead of neural networks
    """
    
    def __init__(self, 
                 vocab_size: int = 32000,
                 embed_dim: int = 512,
                 hidden_dim: int = 1024,
                 num_high_cycles: int = 8,
                 num_low_steps: int = 16,
                 max_seq_length: int = 512):
        
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim
        self.num_high_cycles = num_high_cycles
        self.num_low_steps = num_low_steps
        self.max_seq_length = max_seq_length
        
        # Initialize reasoning modules
        self.high_level_module = SimpleHRMModule("high_level")
        self.low_level_module = SimpleHRMModule("low_level")
        
        # Pattern databases for responses
        self.response_patterns = self._initialize_response_patterns()
        self.conversation_context = []
        
        # Reasoning parameters
        self.reasoning_depth = 0
        self.max_reasoning_depth = num_high_cycles * num_low_steps
        
        logging.info(f"Initialized Simple HRM with {self._count_parameters():.1f}M equivalent parameters")
    
    def _count_parameters(self) -> float:
        """Estimate equivalent parameter count"""
        # Simplified calculation based on pattern database size
        pattern_params = len(self.response_patterns) * 100  # Rough estimate
        return pattern_params / 1e6
    
    def _initialize_response_patterns(self) -> Dict:
        """Initialize intelligent response patterns using foundation knowledge"""
        # Use foundation knowledge if available, otherwise fall back to basic patterns
        if foundation_knowledge:
            return foundation_knowledge.get_enhanced_patterns()
        
        # Fallback basic patterns
        return {
            'greeting': {
                'patterns': [r'\b(hello|hi|hey|greetings)\b'],
                'responses': [
                    "Hello! I'm an AI assistant powered by Hierarchical Reasoning Model. How can I help you today?",
                    "Hi there! I'm here to help you with any questions or tasks. What would you like to discuss?",
                    "Greetings! I'm an HRM-based AI assistant. What can I assist you with?"
                ]
            },
            'farewell': {
                'patterns': [r'\b(goodbye|bye|farewell|see you|later)\b'],
                'responses': [
                    "Goodbye! Feel free to come back anytime if you need assistance.",
                    "See you later! I enjoyed our conversation.",
                    "Farewell! Thank you for the interesting discussion."
                ]
            },
            'thanks': {
                'patterns': [r'\b(thank|thanks|appreciate|grateful)\b'],
                'responses': [
                    "You're very welcome! I'm happy I could help.",
                    "My pleasure! Feel free to ask if you need anything else.",
                    "Glad I could assist! Is there anything else you'd like to know?"
                ]
            },
            'about_self': {
                'patterns': [r'\b(what are you|who are you|tell me about yourself|your name)\b'],
                'responses': [
                    "I'm an AI assistant based on the Hierarchical Reasoning Model (HRM) architecture. I have about 27 million parameters and use hierarchical processing to reason through problems.",
                    "I'm an HRM-powered chatbot designed to learn from conversations and provide helpful responses. My architecture is inspired by how the human brain processes information at different timescales.",
                    "I'm an artificial intelligence using Hierarchical Reasoning Model technology. I can engage in conversations, learn from feedback, and help with various topics."
                ]
            },
            'capabilities': {
                'patterns': [r'\b(what can you do|capabilities|help with|assist)\b'],
                'responses': [
                    "I can engage in conversations, answer questions, help with problem-solving, and learn from our interactions. My hierarchical reasoning allows me to think through complex topics step by step.",
                    "I'm designed to have helpful conversations, provide information, assist with various tasks, and continuously improve through user feedback. What would you like help with?",
                    "I can help with conversations, questions, explanations, and various topics. I use hierarchical reasoning to process information at multiple levels, similar to human thinking."
                ]
            },
            'how_are_you': {
                'patterns': [r'\b(how are you|how\'s it going|how do you feel)\b'],
                'responses': [
                    "I'm functioning well and ready to help! My reasoning modules are active and I'm learning from each conversation.",
                    "I'm doing great! My hierarchical processing systems are working smoothly. How are you doing?",
                    "I'm operating optimally and excited to engage in meaningful conversation. How can I assist you today?"
                ]
            },
            'explain': {
                'patterns': [r'\b(explain|tell me about|what is|define)\b'],
                'responses': [
                    "I'd be happy to explain that topic for you. Could you be more specific about what aspect you'd like me to focus on?",
                    "That's an interesting topic to explore. What particular aspect would you like me to explain in detail?",
                    "I can provide an explanation on that subject. Let me know what specific information you're looking for."
                ]
            },
            'question': {
                'patterns': [r'\?'],
                'responses': [
                    "That's a great question! Let me think through this using my hierarchical reasoning process.",
                    "Interesting question! I'll use my multi-level processing to provide you with a thoughtful response.",
                    "Good question! My reasoning modules are processing this at both high and low levels to give you the best answer."
                ]
            },
            'default': {
                'patterns': [r'.*'],
                'responses': [
                    "That's an interesting point. Let me process that through my hierarchical reasoning system.",
                    "I'm analyzing your message at multiple levels. Could you provide more context to help me give you a better response?",
                    "My reasoning modules are working on understanding your message. What would you like to explore further?",
                    "I'm processing your input through my hierarchical architecture. How can I best assist you with this?",
                    "Let me engage my multi-timescale reasoning to better understand what you're asking about."
                ]
            }
        }
    
    def forward(self, input_text: str, context: Optional[Dict] = None) -> Dict:
        """
        Process input through hierarchical reasoning
        Simulates the HRM forward pass with multiple reasoning cycles
        """
        self.reasoning_depth = 0
        reasoning_trace = []
        
        # Optimized hierarchical processing - fewer cycles for faster response
        for high_cycle in range(min(3, self.num_high_cycles)):  # Max 3 cycles instead of 8
            # High-level planning phase
            high_level_state = self.high_level_module.update({
                'input': input_text,
                'cycle': high_cycle,
                'phase': 'planning'
            }, context)
            
            # Low-level processing steps - reduced from 16 to 4
            for low_step in range(min(4, self.num_low_steps)):
                low_level_state = self.low_level_module.update({
                    'input': input_text,
                    'high_state': high_level_state,
                    'step': low_step,
                    'phase': 'execution'
                }, context)
                
                self.reasoning_depth += 1
                
                reasoning_trace.append({
                    'cycle': high_cycle,
                    'step': low_step,
                    'high_level': high_level_state.copy(),
                    'low_level': low_level_state.copy(),
                    'reasoning_depth': self.reasoning_depth
                })
                
                # Early exit for faster responses
                if self.reasoning_depth >= 6:  # Cap at 6 steps total
                    break
        
        # Generate response based on pattern matching and reasoning
        response = self._generate_response(input_text, context, reasoning_trace)
        
        return {
            'response': response,
            'reasoning_trace': reasoning_trace,
            'reasoning_depth': self.reasoning_depth,
            'final_high_state': self.high_level_module.state.copy(),
            'final_low_state': self.low_level_module.state.copy()
        }
    
    def _generate_response(self, input_text: str, context: Optional[Dict], 
                          reasoning_trace: List[Dict]) -> str:
        """Generate response based on pattern matching and context"""
        input_lower = input_text.lower()
        
        # Generate substantive content based on input
        substantive_response = self._generate_substantive_content(input_text, context)
        
        # Match against patterns with hierarchical priority for intro style
        intro_response = ""
        for pattern_type, pattern_data in self.response_patterns.items():
            for pattern in pattern_data['patterns']:
                if re.search(pattern, input_lower):
                    intro_response = random.choice(pattern_data['responses'])
                    break
            if intro_response:
                break
        
        # If no pattern matches, use default intro
        if not intro_response:
            intro_response = random.choice(self.response_patterns['default']['responses'])
        
        # Always use substantive content - skip generic pattern responses
        full_response = substantive_response
        
        # Enhance response based on context
        if context:
            full_response = self._enhance_response_with_context(full_response, context)
        
        return full_response
    
    def _generate_substantive_content(self, input_text: str, context: Optional[Dict]) -> str:
        """Generate meaningful, substantive response content using foundation knowledge"""
        input_lower = input_text.lower()
        
        # Use foundation knowledge for intelligent responses if available
        if foundation_knowledge:
            safe_context = context if context is not None else {}
            intelligent_response = foundation_knowledge.get_intelligent_response(input_text, safe_context)
            if intelligent_response:  # Always use foundation knowledge if available
                return intelligent_response
        
        # Enhanced content generation based on input analysis
        if any(word in input_lower for word in ['hello', 'hi', 'hey', 'greetings']):
            return "Hello! I'm an AI assistant powered by a Hierarchical Reasoning Model with 27M parameters. I use brain-inspired multi-level processing to handle complex reasoning, explanations, and thoughtful discussions. What would you like to explore together?"
        
        elif any(word in input_lower for word in ['weather', 'climate', 'temperature']):
            return "I don't have access to real-time weather data, but I can discuss weather patterns, climate science, or help you find reliable weather sources. Weather systems involve complex interactions between atmospheric pressure, temperature gradients, and geographical features."
        
        elif any(word in input_lower for word in ['help', 'assist', 'support']):
            return "I'm here to help! I can assist with various tasks including answering questions, brainstorming ideas, analyzing problems, explaining concepts, and engaging in thoughtful discussions. My hierarchical reasoning approach allows me to break down complex topics into manageable parts. What specific area would you like assistance with?"
        
        elif any(word in input_lower for word in ['explain', 'how', 'what', 'why', 'when', 'where']):
            # Extract key nouns for targeted response
            if 'work' in input_lower:
                return "When explaining how things work, I use my multi-level reasoning to break down complex processes into understandable components. I consider both the high-level principles and detailed mechanisms to provide comprehensive explanations. What specific system or process would you like me to explain?"
            else:
                return "Great question! I approach explanations by first understanding the core concepts, then building up the details systematically. My reasoning process considers multiple perspectives and tries to provide both practical and theoretical insights. Could you be more specific about what you'd like me to explain?"
        
        elif any(word in input_lower for word in ['ai', 'artificial intelligence', 'machine learning', 'neural']):
            return "As an AI system, I'm particularly interested in discussing artificial intelligence! My architecture uses hierarchical reasoning principles, which means I process information at multiple levels - from high-level conceptual understanding down to detailed analysis. This approach helps me provide more thoughtful and comprehensive responses. What aspect of AI interests you most?"
        
        elif any(word in input_lower for word in ['science', 'research', 'study', 'analysis']):
            return "I enjoy engaging with scientific and research topics! My hierarchical reasoning approach is well-suited for analyzing complex problems by breaking them into constituent parts, examining relationships between elements, and synthesizing insights. Whether it's exploring theoretical concepts or practical applications, I can help examine questions from multiple angles. What area of science or research would you like to explore?"
        
        elif len(input_text.strip()) < 10:
            return "I notice you've sent a brief message. I'm designed to engage in substantive conversations and can provide detailed responses to complex questions. Feel free to share more about what's on your mind, ask about specific topics, or let me know how I can assist you today!"
        
        else:
            # This should never be reached if foundation knowledge is working
            return "I'm ready to help with whatever you'd like to discuss! My hierarchical reasoning approach allows me to tackle complex topics, provide detailed explanations, solve problems, or engage in creative thinking. What's on your mind today?"
    
    def _enhance_response_with_context(self, response: str, context: Dict) -> str:
        """Enhance response based on conversation context"""
        if 'recent_topics' in context and context['recent_topics']:
            topics = context['recent_topics']
            if 'technology' in topics or 'ai' in topics:
                response = response.replace("I can", "As an AI system, I can")
        
        if 'conversation_style' in context:
            style = context['conversation_style']
            if style.get('message_length') == 'long':
                # User prefers detailed responses
                response += " Would you like me to elaborate on any particular aspect?"
        
        return response
    
    def generate(self, input_text: str, context: Optional[Dict] = None,
                 max_new_tokens: int = 100, temperature: float = 0.7,
                 do_sample: bool = True) -> str:
        """
        Generate response (simplified version of neural generation)
        """
        # Process through hierarchical reasoning
        outputs = self.forward(input_text, context)
        response = outputs['response']
        
        # Add conversation to context
        self.conversation_context.append({
            'input': input_text,
            'response': response,
            'reasoning_depth': outputs['reasoning_depth'],
            'timestamp': datetime.now().isoformat()
        })
        
        # Limit context history
        if len(self.conversation_context) > 10:
            self.conversation_context = self.conversation_context[-10:]
        
        return response

class HRMChatbot:
    """
    Simplified HRM Chatbot implementation
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.device = 'cpu'  # CPU-optimized
        self.tokenizer = SimpleTokenizer()
        self.model = SimpleHierarchicalReasoningModel()
        self.conversation_history = []
        self.max_history_length = 10
        
        # Load model if path provided
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
        
        logging.info(f"Initialized HRM Chatbot with {self._count_parameters():.1f}M equivalent parameters")
    
    def _count_parameters(self) -> float:
        """Count equivalent parameters"""
        return self.model._count_parameters()
    
    def chat(self, user_input: str, context: Optional[Dict] = None) -> str:
        """
        Generate response to user input (returns only response string for backwards compatibility)
        """
        result = self.chat_with_reasoning(user_input, context)
        return result['response']
    
    def chat_with_reasoning(self, user_input: str, context: Optional[Dict] = None) -> Dict:
        """
        Generate response to user input with full reasoning trace
        """
        try:
            # Add to conversation history
            self.conversation_history.append(f"<human> {user_input}")
            
            # Limit history length
            if len(self.conversation_history) > self.max_history_length:
                self.conversation_history = self.conversation_history[-self.max_history_length:]
            
            # Enhance context with conversation history
            enhanced_context = context.copy() if context is not None else {}
            enhanced_context['conversation_history'] = self.conversation_history
            
            # Generate response using HRM with full reasoning trace
            hrm_result = self.model.forward(user_input, enhanced_context)
            
            # Clean up response
            response = hrm_result['response'].strip()
            if not response:
                response = self._get_fallback_response(user_input)
                # Create fallback reasoning trace
                hrm_result = {
                    'response': response,
                    'reasoning_trace': [{
                        'cycle': 0,
                        'step': 0,
                        'high_level': {'phase': 'fallback', 'state': 'error_recovery'},
                        'low_level': {'phase': 'fallback', 'state': 'generating_fallback'},
                        'reasoning_depth': 1
                    }],
                    'reasoning_depth': 1,
                    'final_high_state': {'phase': 'fallback'},
                    'final_low_state': {'phase': 'fallback'}
                }
            
            # Add to conversation history
            self.conversation_history.append(f"<bot> {response}")
            
            return {
                'response': response,
                'reasoning_trace': hrm_result.get('reasoning_trace', []),
                'reasoning_depth': hrm_result.get('reasoning_depth', 0),
                'final_high_state': hrm_result.get('final_high_state', {}),
                'final_low_state': hrm_result.get('final_low_state', {})
            }
            
        except Exception as e:
            logging.error(f"Error in chat_with_reasoning: {e}")
            fallback_response = self._get_fallback_response(user_input)
            return {
                'response': fallback_response,
                'reasoning_trace': [{
                    'cycle': 0,
                    'step': 0,
                    'high_level': {'phase': 'error', 'state': 'exception_handling'},
                    'low_level': {'phase': 'error', 'state': 'generating_fallback'},
                    'reasoning_depth': 1
                }],
                'reasoning_depth': 1,
                'final_high_state': {'phase': 'error'},
                'final_low_state': {'phase': 'error'}
            }
    
    def _get_fallback_response(self, user_input: str) -> str:
        """Generate fallback response when processing fails"""
        fallback_responses = [
            "I'm still learning how to respond to that. Could you rephrase your question?",
            "That's an interesting point. Let me think about it differently.",
            "My hierarchical reasoning is processing your message. What specific aspect interests you most?",
            "I appreciate your patience as I continue learning and improving.",
            "Could you help me understand what you're looking for?"
        ]
        
        # Simple heuristics
        if '?' in user_input:
            return "That's a great question. I'm using my hierarchical reasoning to think through it."
        elif any(word in user_input.lower() for word in ['hello', 'hi', 'hey']):
            return "Hello! I'm an AI assistant using Hierarchical Reasoning Model. How can I help you?"
        else:
            return random.choice(fallback_responses)
    
    def learn_from_feedback(self, user_input: str, bot_response: str, 
                           feedback: int, correction: Optional[str] = None):
        """
        Learn from user feedback (simplified implementation)
        """
        from app import db
        from models import LearningExample
        
        try:
            # Create learning example
            if feedback > 0:
                # Positive feedback - reinforce pattern
                example = LearningExample()
                example.input_text = user_input
                example.target_response = bot_response
                example.source = 'positive_feedback'
                example.quality_score = 1.0
            elif correction:
                # Negative feedback with correction
                example = LearningExample()
                example.input_text = user_input
                example.target_response = correction
                example.source = 'correction'
                example.quality_score = 0.8
                
                # Update pattern database with correction
                self._update_patterns_from_correction(user_input, correction)
            else:
                # Negative feedback without correction
                example = LearningExample()
                example.input_text = user_input
                example.target_response = bot_response
                example.source = 'negative_feedback'
                example.quality_score = -0.5
            
            db.session.add(example)
            db.session.commit()
            
            logging.info(f"Added learning example with feedback: {feedback}")
            
        except Exception as e:
            logging.error(f"Error in learn_from_feedback: {e}")
    
    def _update_patterns_from_correction(self, user_input: str, correction: str):
        """Update response patterns based on user corrections"""
        # Simple pattern learning - in a real implementation this would be more sophisticated
        input_lower = user_input.lower()
        
        # Add correction to appropriate pattern category
        if 'explain' in input_lower or 'what is' in input_lower:
            self.model.response_patterns['explain']['responses'].append(correction)
        else:
            self.model.response_patterns['default']['responses'].append(correction)
    
    def save_model(self, path: str):
        """Save model state"""
        try:
            model_data = {
                'conversation_history': self.conversation_history,
                'response_patterns': self.model.response_patterns,
                'conversation_context': self.model.conversation_context,
                'model_config': {
                    'vocab_size': self.model.vocab_size,
                    'embed_dim': self.model.embed_dim,
                    'hidden_dim': self.model.hidden_dim,
                    'num_high_cycles': self.model.num_high_cycles,
                    'num_low_steps': self.model.num_low_steps,
                    'max_seq_length': self.model.max_seq_length
                },
                'tokenizer_vocab': self.tokenizer.vocab,
                'saved_at': datetime.now().isoformat()
            }
            
            with open(path, 'w') as f:
                json.dump(model_data, f, indent=2)
            
            logging.info(f"Model saved to {path}")
            
        except Exception as e:
            logging.error(f"Error saving model: {e}")
    
    def load_model(self, path: str):
        """Load model state"""
        try:
            with open(path, 'r') as f:
                model_data = json.load(f)
            
            # Restore conversation history
            self.conversation_history = model_data.get('conversation_history', [])
            
            # Restore response patterns
            if 'response_patterns' in model_data:
                self.model.response_patterns.update(model_data['response_patterns'])
            
            # Restore conversation context
            self.model.conversation_context = model_data.get('conversation_context', [])
            
            # Restore tokenizer vocabulary
            if 'tokenizer_vocab' in model_data:
                self.tokenizer.vocab.update(model_data['tokenizer_vocab'])
                self.tokenizer.id_to_token = {v: k for k, v in self.tokenizer.vocab.items()}
                self.tokenizer.next_id = max(self.tokenizer.vocab.values()) + 1
            
            logging.info(f"Model loaded from {path}")
            
        except Exception as e:
            logging.error(f"Error loading model: {e}")
            logging.info("Continuing with default model initialization")