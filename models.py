from app import db
from datetime import datetime
import json
import hashlib

class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(64), nullable=False, index=True)
    user_message = db.Column(db.Text, nullable=False)
    bot_response = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_feedback = db.Column(db.Integer)  # 1 for positive, -1 for negative, None for no feedback
    context_data = db.Column(db.Text)  # JSON string for storing context
    
    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'user_message': self.user_message,
            'bot_response': self.bot_response,
            'timestamp': self.timestamp.isoformat(),
            'user_feedback': self.user_feedback,
            'context_data': json.loads(self.context_data) if self.context_data else None
        }

class LearningExample(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    input_text = db.Column(db.Text, nullable=False)
    target_response = db.Column(db.Text, nullable=False)
    source = db.Column(db.String(50), default='user_feedback')  # 'user_feedback', 'correction', etc.
    quality_score = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    used_for_training = db.Column(db.Boolean, default=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'input_text': self.input_text,
            'target_response': self.target_response,
            'source': self.source,
            'quality_score': self.quality_score,
            'created_at': self.created_at.isoformat(),
            'used_for_training': self.used_for_training
        }

class ModelState(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    model_version = db.Column(db.String(32), unique=True, nullable=False)
    parameters_path = db.Column(db.String(255), nullable=False)
    training_samples = db.Column(db.Integer, default=0)
    performance_metrics = db.Column(db.Text)  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'model_version': self.model_version,
            'parameters_path': self.parameters_path,
            'training_samples': self.training_samples,
            'performance_metrics': json.loads(self.performance_metrics) if self.performance_metrics else None,
            'created_at': self.created_at.isoformat(),
            'is_active': self.is_active
        }

class UserProfile(db.Model):
    """Long-term user profiles for cross-session memory"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(64), unique=True, nullable=False, index=True)  # Anonymous user identifier
    first_seen = db.Column(db.DateTime, default=datetime.utcnow)
    last_active = db.Column(db.DateTime, default=datetime.utcnow)
    total_conversations = db.Column(db.Integer, default=0)
    preferences = db.Column(db.Text)  # JSON string for user preferences
    interests = db.Column(db.Text)  # JSON string for detected interests/topics
    reasoning_style = db.Column(db.String(50), default='balanced')  # preferred reasoning depth
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'first_seen': self.first_seen.isoformat(),
            'last_active': self.last_active.isoformat(),
            'total_conversations': self.total_conversations,
            'preferences': json.loads(self.preferences) if self.preferences else {},
            'interests': json.loads(self.interests) if self.interests else [],
            'reasoning_style': self.reasoning_style
        }

class ReasoningPattern(db.Model):
    """Stores successful reasoning patterns for adaptive learning"""
    id = db.Column(db.Integer, primary_key=True)
    pattern_name = db.Column(db.String(100), nullable=False)
    input_pattern = db.Column(db.Text, nullable=False)  # Pattern that triggers this reasoning
    reasoning_approach = db.Column(db.Text, nullable=False)  # JSON string describing the approach
    success_rate = db.Column(db.Float, default=0.0)  # Success rate based on user feedback
    usage_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'pattern_name': self.pattern_name,
            'input_pattern': self.input_pattern,
            'reasoning_approach': json.loads(self.reasoning_approach) if self.reasoning_approach else {},
            'success_rate': self.success_rate,
            'usage_count': self.usage_count,
            'created_at': self.created_at.isoformat(),
            'last_updated': self.last_updated.isoformat()
        }
