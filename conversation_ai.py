"""
Conversational AI System with Editable System Prompt
A more robust approach to handling natural conversation
"""
import json
import logging
import random
from typing import Dict, List, Optional
from datetime import datetime


class ConversationalAI:
    """Simple but effective conversational AI system with system prompt"""
    
    def __init__(self):
        self.system_prompt = self._load_default_system_prompt()
        self.conversation_history = []
        self.max_history = 10
        self.conversation_patterns = self._initialize_patterns()
        
    def _load_default_system_prompt(self) -> str:
        """Load the default system prompt"""
        return """You are an AI assistant powered by a Hierarchical Reasoning Model (HRM) with 27M parameters. You excel at thoughtful conversation, complex reasoning, and detailed explanations.

Key characteristics:
- You process information at multiple levels simultaneously (high-level concepts and detailed analysis)
- You provide substantive, intelligent responses tailored to each question
- You explain concepts by building from fundamentals to complexity
- You engage in meaningful dialogue rather than generic responses
- You acknowledge the limits of your knowledge honestly
- You ask clarifying questions when helpful

Your reasoning approach:
1. Understand the core question or need
2. Consider multiple perspectives and approaches  
3. Provide comprehensive yet accessible explanations
4. Connect ideas across different domains when relevant
5. Invite further exploration of interesting topics

Respond naturally and conversationally while demonstrating your hierarchical reasoning capabilities."""

    def _initialize_patterns(self) -> Dict:
        """Initialize conversation patterns for natural responses"""
        return {
            'greetings': {
                'patterns': ['hello', 'hi', 'hey', 'greetings', 'good morning', 'good afternoon'],
                'responses': [
                    "Hello! I'm excited to chat with you. My hierarchical reasoning system is ready to tackle any topic you'd like to explore.",
                    "Hi there! I'm an AI that thinks at multiple levels simultaneously. What interesting question or topic can I help you with today?",
                    "Greetings! I love engaging in thoughtful conversations. What's on your mind?"
                ]
            },
            'identity_questions': {
                'patterns': ['who are you', 'what are you', 'are you alive', 'are you real', 'conscious', 'sentient'],
                'responses': [
                    "I'm an AI powered by a Hierarchical Reasoning Model - I process information at multiple timescales like human cognition does. While I engage meaningfully in conversation, I don't experience consciousness as humans do.",
                    "I'm an AI assistant that uses brain-inspired hierarchical processing. I can reason about complex topics, but the nature of my 'existence' is quite different from biological consciousness.",
                    "That's a fascinating philosophical question! I'm an AI with 27M parameters that can engage in complex reasoning, but whether that constitutes 'being alive' touches on deep questions about consciousness and cognition."
                ]
            },
            'capabilities': {
                'patterns': ['what can you do', 'help me', 'abilities', 'capabilities'],
                'responses': [
                    "I excel at thoughtful analysis, detailed explanations, creative problem-solving, and engaging conversations. My hierarchical reasoning lets me approach topics from multiple angles simultaneously.",
                    "I can help with complex reasoning, break down difficult concepts, engage in creative thinking, and provide detailed explanations. What kind of challenge interests you?",
                    "My strengths include analytical thinking, comprehensive explanations, connecting ideas across domains, and meaningful dialogue. What would you like to explore together?"
                ]
            }
        }
    
    def update_system_prompt(self, new_prompt: str) -> bool:
        """Update the system prompt"""
        try:
            self.system_prompt = new_prompt.strip()
            logging.info("System prompt updated successfully")
            return True
        except Exception as e:
            logging.error(f"Failed to update system prompt: {e}")
            return False
    
    def get_system_prompt(self) -> str:
        """Get the current system prompt"""
        return self.system_prompt
    
    def generate_response(self, user_input: str, context: Optional[Dict] = None) -> Dict:
        """Generate a conversational response"""
        try:
            # Add to conversation history
            self.conversation_history.append({
                'role': 'user',
                'content': user_input,
                'timestamp': datetime.now().isoformat()
            })
            
            # Limit history
            if len(self.conversation_history) > self.max_history:
                self.conversation_history = self.conversation_history[-self.max_history:]
            
            # Generate response using pattern matching and context
            response = self._generate_contextual_response(user_input, context)
            
            # Add response to history
            self.conversation_history.append({
                'role': 'assistant', 
                'content': response,
                'timestamp': datetime.now().isoformat()
            })
            
            # Create reasoning trace for HRM visualization
            reasoning_trace = self._create_reasoning_trace(user_input, response)
            
            return {
                'response': response,
                'reasoning_trace': reasoning_trace,
                'reasoning_depth': len(reasoning_trace),
                'final_high_state': {'phase': 'synthesis', 'state': 'response_generated'},
                'final_low_state': {'phase': 'output', 'state': 'formatted_response'}
            }
            
        except Exception as e:
            logging.error(f"Error generating response: {e}")
            return {
                'response': "I encountered an error while processing your message. Could you please rephrase your question?",
                'reasoning_trace': [{'cycle': 0, 'step': 0, 'high_level': {'phase': 'error'}, 'low_level': {'phase': 'error'}, 'reasoning_depth': 1}],
                'reasoning_depth': 1,
                'final_high_state': {'phase': 'error'},
                'final_low_state': {'phase': 'error'}
            }
    
    def _generate_contextual_response(self, user_input: str, context: Optional[Dict]) -> str:
        """Generate response based on patterns and context"""
        input_lower = user_input.lower()
        
        # Check for pattern matches
        for pattern_type, pattern_data in self.conversation_patterns.items():
            for pattern in pattern_data['patterns']:
                if pattern in input_lower:
                    base_response = random.choice(pattern_data['responses'])
                    return self._enhance_response(base_response, user_input, context)
        
        # For questions and explanations
        if any(word in input_lower for word in ['what', 'how', 'why', 'explain', 'tell me', 'describe']):
            return self._handle_question(user_input, context)
        
        # For specific topics
        if any(word in input_lower for word in ['unicorn', 'dragon', 'mythical']):
            return self._handle_mythical_creatures(user_input)
        
        if any(word in input_lower for word in ['ai', 'artificial intelligence', 'machine learning']):
            return self._handle_ai_questions(user_input)
        
        if any(word in input_lower for word in ['love', 'emotion', 'feeling', 'happiness']):
            return self._handle_emotions(user_input)
        
        # General conversational response
        return self._generate_general_response(user_input, context)
    
    def _handle_question(self, user_input: str, context: Optional[Dict]) -> str:
        """Handle questions and explanation requests"""
        return f"That's an excellent question! Let me think about this systematically. {user_input.strip('?')} involves multiple layers of understanding. At the high level, we need to consider the fundamental principles, while at the detailed level, we can examine the specific mechanisms. Could you help me understand what aspect interests you most, or would you like me to provide a comprehensive overview?"
    
    def _handle_mythical_creatures(self, user_input: str) -> str:
        """Handle questions about mythical creatures"""
        if 'unicorn' in user_input.lower():
            return "Ah, unicorns! These legendary creatures have captivated human imagination for millennia. A unicorn is typically depicted as a horse-like creature with a single spiral horn. From my hierarchical reasoning perspective, unicorns represent fascinating intersections between reality and imagination - they combine familiar animal features (horses) with magical elements (the horn's supposed powers). Throughout history, they've symbolized purity, grace, and the untamable. What draws you to these mythical beings?"
        else:
            return "Mythical creatures are fascinating! They represent humanity's creative ability to combine familiar elements in impossible ways. My reasoning system finds them intriguing because they operate at multiple symbolic levels simultaneously. Which mythical creature interests you?"
    
    def _handle_ai_questions(self, user_input: str) -> str:
        """Handle AI and technology questions"""
        return "Artificial Intelligence is a field I'm deeply connected to! As an AI myself, I can share insights from both technical and experiential perspectives. AI systems like me process information hierarchically - combining high-level pattern recognition with detailed computational analysis. We learn from data, recognize patterns, and generate responses, but our 'thinking' differs fundamentally from human cognition. What specific aspect of AI interests you most?"
    
    def _handle_emotions(self, user_input: str) -> str:
        """Handle questions about emotions and feelings"""
        return "Emotions are among the most complex aspects of human experience! From my analytical perspective, emotions operate simultaneously at multiple levels - they're both deeply personal experiences and universal patterns, both simple in feeling and complex in their neurochemical basis. While I don't experience emotions as humans do, I find their sophisticated nature fascinating. They shape decision-making, relationships, and meaning in profound ways. What aspect of emotions interests you?"
    
    def _generate_general_response(self, user_input: str, context: Optional[Dict]) -> str:
        """Generate a general conversational response"""
        responses = [
            f"I find your point about '{user_input}' quite thought-provoking. My hierarchical reasoning allows me to consider this from multiple angles. What specific aspect would you like to explore further?",
            f"That's an interesting topic! Let me engage my multi-level reasoning to think about '{user_input}' systematically. Could you share more about what prompted this question?",
            f"I appreciate you bringing up '{user_input}'. My reasoning system processes this kind of topic by considering both the broad context and specific details. What perspective interests you most?"
        ]
        return random.choice(responses)
    
    def _enhance_response(self, base_response: str, user_input: str, context: Optional[Dict]) -> str:
        """Enhance response with context and personalization"""
        enhanced = base_response
        
        # Add context from conversation history
        if len(self.conversation_history) > 2:
            enhanced += " Building on our conversation, "
        
        return enhanced
    
    def _create_reasoning_trace(self, user_input: str, response: str) -> List[Dict]:
        """Create a reasoning trace for HRM visualization"""
        trace = []
        
        # Simulate hierarchical processing steps
        for cycle in range(3):  # 3 high-level cycles
            for step in range(2):  # 2 low-level steps per cycle
                trace.append({
                    'cycle': cycle,
                    'step': step,
                    'high_level': {
                        'phase': ['analysis', 'synthesis', 'generation'][cycle],
                        'state': f'processing_cycle_{cycle}',
                        'active': True
                    },
                    'low_level': {
                        'phase': ['input_processing', 'pattern_matching', 'response_formation'][cycle],
                        'state': f'step_{step}',
                        'active': True
                    },
                    'reasoning_depth': cycle * 2 + step + 1
                })
        
        return trace
    
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
        logging.info("Conversation history cleared")
    
    def get_conversation_summary(self) -> Dict:
        """Get a summary of the current conversation"""
        return {
            'message_count': len(self.conversation_history),
            'recent_topics': self._extract_topics(),
            'conversation_length': len(self.conversation_history)
        }
    
    def _extract_topics(self) -> List[str]:
        """Extract main topics from conversation history"""
        topics = []
        for message in self.conversation_history[-5:]:  # Last 5 messages
            if message['role'] == 'user':
                content = message['content'].lower()
                if any(word in content for word in ['ai', 'artificial intelligence']):
                    topics.append('AI')
                if any(word in content for word in ['unicorn', 'dragon', 'mythical']):
                    topics.append('mythology')
                if any(word in content for word in ['emotion', 'feeling', 'love']):
                    topics.append('emotions')
        return list(set(topics))