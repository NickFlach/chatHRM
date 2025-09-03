import uuid
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from app import db
from models import Conversation, LearningExample

class ConversationManager:
    """
    Manages conversation sessions, context, and learning
    """
    
    def __init__(self):
        self.active_sessions = {}
        self.session_timeout = timedelta(hours=24)
        
    def create_session(self) -> str:
        """Create a new conversation session"""
        session_id = str(uuid.uuid4())
        self.active_sessions[session_id] = {
            'created_at': datetime.utcnow(),
            'last_activity': datetime.utcnow(),
            'context': {},
            'conversation_count': 0,
            'user_preferences': {}
        }
        logging.info(f"Created new session: {session_id}")
        # Initialize with foundation examples if this is the first session
        self._maybe_initialize_foundation_examples()
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session information"""
        if session_id not in self.active_sessions:
            return None
            
        session = self.active_sessions[session_id]
        
        # Check if session has expired
        if datetime.utcnow() - session['last_activity'] > self.session_timeout:
            self.cleanup_session(session_id)
            return None
            
        return session
    
    def update_session_activity(self, session_id: str):
        """Update the last activity time for a session"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]['last_activity'] = datetime.utcnow()
    
    def store_conversation(self, session_id: str, user_message: str, 
                          bot_response: str, context_data: Optional[Dict] = None) -> int:
        """
        Store a conversation exchange in the database
        
        Args:
            session_id: Session identifier
            user_message: User's message
            bot_response: Bot's response
            context_data: Optional context information
            
        Returns:
            Conversation ID
        """
        try:
            conversation = Conversation()
            conversation.session_id = session_id
            conversation.user_message = user_message
            conversation.bot_response = bot_response
            conversation.context_data = json.dumps(context_data) if context_data else None
            
            db.session.add(conversation)
            db.session.commit()
            
            # Update session statistics
            if session_id in self.active_sessions:
                self.active_sessions[session_id]['conversation_count'] += 1
            
            return conversation.id
            
        except Exception as e:
            logging.error(f"Error storing conversation: {e}")
            db.session.rollback()
            return -1
    
    def get_conversation_history(self, session_id: str, limit: int = 10) -> List[Dict]:
        """
        Get recent conversation history for a session
        
        Args:
            session_id: Session identifier
            limit: Maximum number of conversations to retrieve
            
        Returns:
            List of conversation dictionaries
        """
        try:
            conversations = Conversation.query.filter_by(session_id=session_id)\
                .order_by(Conversation.timestamp.desc())\
                .limit(limit).all()
            
            return [conv.to_dict() for conv in reversed(conversations)]
            
        except Exception as e:
            logging.error(f"Error retrieving conversation history: {e}")
            return []
    
    def get_session_conversations(self, session_id: str, limit: int = 50):
        """
        Get conversation objects for a session (for API history endpoint)
        
        Args:
            session_id: Session identifier
            limit: Maximum number of conversations to retrieve
            
        Returns:
            List of Conversation objects
        """
        try:
            conversations = Conversation.query.filter_by(session_id=session_id)\
                .order_by(Conversation.timestamp.desc())\
                .limit(limit).all()
            
            return list(reversed(conversations))
            
        except Exception as e:
            logging.error(f"Error retrieving session conversations: {e}")
            return []
    
    def record_feedback(self, conversation_id: int, feedback: int, 
                       correction: Optional[str] = None) -> bool:
        """
        Record user feedback for a conversation
        
        Args:
            conversation_id: ID of the conversation
            feedback: 1 for positive, -1 for negative
            correction: Optional correction provided by user
            
        Returns:
            Success status
        """
        try:
            conversation = Conversation.query.get(conversation_id)
            if not conversation:
                logging.error(f"Conversation {conversation_id} not found")
                return False
            
            # Update conversation with feedback
            conversation.user_feedback = feedback
            
            # Create learning example
            target_response = correction if correction else conversation.bot_response
            quality_score = 1.0 if feedback > 0 else (0.8 if correction else -0.5)
            
            learning_example = LearningExample()
            learning_example.input_text = conversation.user_message
            learning_example.target_response = target_response
            learning_example.source = 'user_feedback'
            learning_example.quality_score = quality_score
            
            db.session.add(learning_example)
            db.session.commit()
            
            logging.info(f"Recorded feedback for conversation {conversation_id}: {feedback}")
            return True
            
        except Exception as e:
            logging.error(f"Error recording feedback: {e}")
            db.session.rollback()
            return False
    
    def get_learning_examples(self, min_quality: float = 0.5, limit: int = 100) -> List[Dict]:
        """
        Get high-quality learning examples for training
        
        Args:
            min_quality: Minimum quality score threshold
            limit: Maximum number of examples to retrieve
            
        Returns:
            List of learning example dictionaries
        """
        try:
            examples = LearningExample.query\
                .filter(LearningExample.quality_score >= min_quality)\
                .filter(LearningExample.used_for_training == False)\
                .order_by(LearningExample.quality_score.desc())\
                .limit(limit).all()
            
            return [example.to_dict() for example in examples]
            
        except Exception as e:
            logging.error(f"Error retrieving learning examples: {e}")
            return []
    
    def mark_examples_as_used(self, example_ids: List[int]) -> bool:
        """
        Mark learning examples as used for training
        
        Args:
            example_ids: List of example IDs to mark
            
        Returns:
            Success status
        """
        try:
            LearningExample.query.filter(LearningExample.id.in_(example_ids))\
                .update({'used_for_training': True}, synchronize_session=False)
            db.session.commit()
            
            logging.info(f"Marked {len(example_ids)} examples as used for training")
            return True
            
        except Exception as e:
            logging.error(f"Error marking examples as used: {e}")
            db.session.rollback()
            return False
    
    def get_session_context(self, session_id: str) -> Dict:
        """Get context for a session"""
        session = self.get_session(session_id)
        if not session:
            return {}
        
        # Build context from recent conversations
        recent_conversations = self.get_conversation_history(session_id, limit=5)
        
        context = {
            'session_info': {
                'id': session_id,
                'conversation_count': session['conversation_count'],
                'duration': str(datetime.utcnow() - session['created_at']),
            },
            'recent_topics': self._extract_topics(recent_conversations),
            'user_preferences': session.get('user_preferences', {}),
            'conversation_style': self._analyze_conversation_style(recent_conversations)
        }
        
        return context
    
    def update_user_preferences(self, session_id: str, preferences: Dict):
        """Update user preferences for a session"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]['user_preferences'].update(preferences)
    
    def _extract_topics(self, conversations: List[Dict]) -> List[str]:
        """Extract main topics from recent conversations"""
        topics = []
        
        for conv in conversations:
            # Simple keyword extraction
            text = conv['user_message'].lower()
            
            # Common topic keywords
            topic_keywords = {
                'technology': ['computer', 'software', 'ai', 'tech', 'programming'],
                'science': ['science', 'research', 'study', 'experiment'],
                'education': ['learn', 'study', 'school', 'education', 'knowledge'],
                'personal': ['feeling', 'think', 'believe', 'opinion', 'personal'],
                'help': ['help', 'assist', 'support', 'problem', 'issue']
            }
            
            for topic, keywords in topic_keywords.items():
                if any(keyword in text for keyword in keywords):
                    if topic not in topics:
                        topics.append(topic)
        
        return topics[:3]  # Return top 3 topics
    
    def _analyze_conversation_style(self, conversations: List[Dict]) -> Dict:
        """Analyze the conversation style from recent exchanges"""
        if not conversations:
            return {'style': 'new_user'}
        
        total_chars = sum(len(conv['user_message']) for conv in conversations)
        avg_length = total_chars / len(conversations)
        
        question_count = sum(1 for conv in conversations if '?' in conv['user_message'])
        question_ratio = question_count / len(conversations)
        
        style = {
            'message_length': 'long' if avg_length > 100 else 'short',
            'interaction_type': 'inquisitive' if question_ratio > 0.5 else 'conversational',
            'engagement_level': 'high' if len(conversations) > 10 else 'moderate'
        }
        
        return style
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        current_time = datetime.utcnow()
        expired_sessions = []
        
        for session_id, session_data in self.active_sessions.items():
            if current_time - session_data['last_activity'] > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self.cleanup_session(session_id)
        
        if expired_sessions:
            logging.info(f"Cleaned up {len(expired_sessions)} expired sessions")
    
    def cleanup_session(self, session_id: str):
        """Clean up a specific session"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            logging.info(f"Cleaned up session: {session_id}")
    
    def _maybe_initialize_foundation_examples(self):
        """Initialize the model with foundation training examples if needed"""
        try:
            # Check if we already have learning examples
            existing_count = LearningExample.query.count()
            if existing_count > 0:
                return  # Already initialized
            
            # Import and add foundation examples
            try:
                from hrm_pretraining import pretraining_data
                examples = pretraining_data.get_high_quality_examples()
                
                for example_data in examples:
                    example = LearningExample()
                    example.input_text = example_data["input_text"]
                    example.target_response = example_data["target_response"]
                    example.source = example_data["source"]
                    example.quality_score = example_data["quality_score"]
                    
                    db.session.add(example)
                
                db.session.commit()
                logging.info(f"Initialized model with {len(examples)} foundation examples")
                
            except ImportError:
                logging.info("Foundation examples not available - starting with empty model")
                
        except Exception as e:
            logging.error(f"Error initializing foundation examples: {e}")
            db.session.rollback()

    def get_session_stats(self) -> Dict:
        """Get statistics about active sessions"""
        total_sessions = len(self.active_sessions)
        total_conversations = sum(session['conversation_count'] 
                                for session in self.active_sessions.values())
        
        return {
            'active_sessions': total_sessions,
            'total_conversations': total_conversations,
            'average_conversations_per_session': total_conversations / max(total_sessions, 1)
        }
