#!/usr/bin/env python3
"""
Simple training system for HRM Chatbot
Implements CPU-optimized learning from user feedback
"""

import json
import logging
import os
from typing import List, Dict, Optional
from datetime import datetime
from app import app, db
from models import LearningExample

class SimpleTrainer:
    """
    Simplified training system that works without PyTorch dependencies
    Focuses on pattern recognition and response improvement
    """
    
    def __init__(self):
        self.knowledge_base = {}
        self.response_patterns = {}
        self.feedback_history = []
        self.training_data_file = "training_data.json"
        self.load_training_data()
    
    def learn_from_feedback(self, user_input: str, bot_response: str, is_positive: bool, correction: Optional[str] = None) -> bool:
        """
        Learn from user feedback to improve responses
        
        Args:
            user_input: Original user input
            bot_response: Bot's response
            is_positive: Whether feedback was positive
            correction: User's correction if provided
            
        Returns:
            True if learning was successful
        """
        try:
            with app.app_context():
                # Create learning example in database
                example = LearningExample()
                example.input_text = user_input
                example.target_response = correction if correction else bot_response
                example.source = 'positive_feedback' if is_positive else 'negative_feedback'
                example.quality_score = 1.0 if is_positive else -0.5
                
                db.session.add(example)
                db.session.commit()
                
                # Update local knowledge
                self._update_knowledge_base(user_input, bot_response, is_positive, correction)
                self.save_training_data()
                
                logging.info(f"Learned from {'positive' if is_positive else 'negative'} feedback")
                return True
                
        except Exception as e:
            logging.error(f"Error in learn_from_feedback: {e}")
            return False
    
    def _update_knowledge_base(self, user_input: str, bot_response: str, is_positive: bool, correction: Optional[str] = None):
        """Update internal knowledge base with new information"""
        
        # Extract key patterns from user input
        key_words = self._extract_keywords(user_input.lower())
        
        # Store response patterns
        for word in key_words:
            if word not in self.response_patterns:
                self.response_patterns[word] = {'positive': [], 'negative': []}
            
            if is_positive:
                self.response_patterns[word]['positive'].append(bot_response)
            else:
                self.response_patterns[word]['negative'].append(bot_response)
                if correction:
                    self.response_patterns[word]['positive'].append(correction)
        
        # Store feedback history
        self.feedback_history.append({
            'input': user_input,
            'response': bot_response,
            'positive': is_positive,
            'correction': correction,
            'timestamp': datetime.now().isoformat()
        })
        
        # Keep only recent feedback (last 1000 entries)
        if len(self.feedback_history) > 1000:
            self.feedback_history = self.feedback_history[-1000:]
    
    def get_improved_response(self, user_input: str, original_response: str) -> str:
        """
        Generate an improved response based on learned patterns
        
        Args:
            user_input: User's input
            original_response: Original bot response
            
        Returns:
            Improved response or original if no improvement found
        """
        key_words = self._extract_keywords(user_input.lower())
        
        # Look for positive response patterns
        for word in key_words:
            if word in self.response_patterns:
                positive_responses = self.response_patterns[word]['positive']
                if positive_responses:
                    # Return the most recent positive response for this pattern
                    return positive_responses[-1]
        
        return original_response
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords from text"""
        # Simple keyword extraction
        words = text.split()
        
        # Filter out common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'can', 'may', 'might'}
        
        keywords = [word for word in words if len(word) > 2 and word not in stop_words]
        
        return keywords[:5]  # Return top 5 keywords
    
    def get_training_stats(self) -> Dict:
        """Get statistics about training data"""
        try:
            with app.app_context():
                total_examples = LearningExample.query.count()
                positive_examples = LearningExample.query.filter(LearningExample.quality_score > 0).count()
                negative_examples = LearningExample.query.filter(LearningExample.quality_score < 0).count()
                
                return {
                    'total_examples': total_examples,
                    'positive_examples': positive_examples,
                    'negative_examples': negative_examples,
                    'response_patterns': len(self.response_patterns),
                    'feedback_history_size': len(self.feedback_history)
                }
        except Exception as e:
            logging.error(f"Error getting training stats: {e}")
            return {}
    
    def load_training_data(self):
        """Load training data from file"""
        try:
            if os.path.exists(self.training_data_file):
                with open(self.training_data_file, 'r') as f:
                    data = json.load(f)
                    self.response_patterns = data.get('response_patterns', {})
                    self.feedback_history = data.get('feedback_history', [])
                    logging.info(f"Loaded training data: {len(self.response_patterns)} patterns")
        except Exception as e:
            logging.error(f"Error loading training data: {e}")
    
    def save_training_data(self):
        """Save training data to file"""
        try:
            data = {
                'response_patterns': self.response_patterns,
                'feedback_history': self.feedback_history,
                'last_updated': datetime.now().isoformat()
            }
            with open(self.training_data_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logging.error(f"Error saving training data: {e}")

# Initialize global trainer instance
trainer = SimpleTrainer()

def train_from_conversation_data():
    """
    Train the model from existing conversation data
    This function can be called periodically to improve the model
    """
    try:
        with app.app_context():
            # Get recent learning examples
            examples = LearningExample.query.order_by(LearningExample.created_at.desc()).limit(100).all()
            
            improved_count = 0
            for example in examples:
                if example.quality_score > 0:  # Positive feedback
                    trainer._update_knowledge_base(
                        example.input_text,
                        example.target_response,
                        True,
                        None
                    )
                    improved_count += 1
            
            trainer.save_training_data()
            logging.info(f"Trained on {improved_count} positive examples")
            
            return improved_count
            
    except Exception as e:
        logging.error(f"Error in train_from_conversation_data: {e}")
        return 0

if __name__ == "__main__":
    # Run training on existing data
    count = train_from_conversation_data()
    print(f"Training completed. Processed {count} examples.")
    
    # Print training stats
    stats = trainer.get_training_stats()
    print(f"Training Statistics: {stats}")