"""
Advanced Long-Term Memory System for HRM
Provides cross-session memory, user profiling, and adaptive learning
"""
import json
import logging
import hashlib
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from app import db
from models import UserProfile, ReasoningPattern, Conversation, LearningExample


class HRMMemorySystem:
    """Advanced memory system for hierarchical reasoning model"""
    
    def __init__(self):
        self.user_profiles = {}  # Cache for active user profiles
        self.reasoning_patterns = {}  # Cache for reasoning patterns
        self.memory_horizon = timedelta(days=90)  # How far back to remember
        
    def get_or_create_user_profile(self, session_id: str) -> UserProfile:
        """Get or create a user profile based on session fingerprint"""
        # Create anonymous user ID from session characteristics
        user_id = self._generate_anonymous_user_id(session_id)
        
        # Check cache first
        if user_id in self.user_profiles:
            profile = self.user_profiles[user_id]
            profile.last_active = datetime.utcnow()
            return profile
            
        # Check database
        profile = UserProfile.query.filter_by(user_id=user_id).first()
        
        if not profile:
            # Create new profile
            profile = UserProfile()
            profile.user_id = user_id
            profile.preferences = json.dumps({
                'reasoning_depth': 'adaptive',
                'explanation_style': 'comprehensive',
                'preferred_topics': [],
                'communication_style': 'conversational'
            })
            profile.interests = json.dumps([])
            profile.reasoning_style = 'balanced'
            db.session.add(profile)
            db.session.commit()
            logging.info(f"Created new user profile: {user_id}")
        else:
            # Update last active time
            profile.last_active = datetime.utcnow()
            db.session.commit()
            
        # Cache the profile
        self.user_profiles[user_id] = profile
        return profile
    
    def update_user_memory(self, session_id: str, conversation_data: Dict):
        """Update user's long-term memory based on conversation"""
        profile = self.get_or_create_user_profile(session_id)
        
        # Update conversation count
        profile.total_conversations += 1
        
        # Extract and update interests
        interests = self._extract_interests_from_conversation(conversation_data)
        current_interests = json.loads(profile.interests) if profile.interests else []
        
        # Merge new interests with existing ones
        updated_interests = self._merge_interests(current_interests, interests)
        profile.interests = json.dumps(updated_interests)
        
        # Update preferences based on conversation patterns
        preferences = json.loads(profile.preferences) if profile.preferences else {}
        updated_preferences = self._update_preferences_from_conversation(
            preferences, conversation_data
        )
        profile.preferences = json.dumps(updated_preferences)
        
        # Adapt reasoning style based on user feedback
        if 'user_feedback' in conversation_data and conversation_data['user_feedback']:
            profile.reasoning_style = self._adapt_reasoning_style(
                profile.reasoning_style, conversation_data
            )
        
        db.session.commit()
        logging.info(f"Updated memory for user {profile.user_id}")
    
    def get_personalized_context(self, session_id: str) -> Dict:
        """Get personalized context based on user's memory"""
        profile = self.get_or_create_user_profile(session_id)
        
        # Get user's conversation history (last 30 days)
        recent_cutoff = datetime.utcnow() - timedelta(days=30)
        recent_conversations = Conversation.query.filter(
            Conversation.timestamp >= recent_cutoff
        ).order_by(Conversation.timestamp.desc()).limit(20).all()
        
        # Extract patterns from user's history
        conversation_patterns = self._analyze_user_conversation_patterns(recent_conversations)
        
        context = {
            'user_profile': profile.to_dict(),
            'long_term_interests': json.loads(profile.interests) if profile.interests else [],
            'preferred_reasoning_style': profile.reasoning_style,
            'conversation_patterns': conversation_patterns,
            'personalization': {
                'is_returning_user': profile.total_conversations > 5,
                'expertise_level': self._estimate_expertise_level(profile),
                'preferred_communication_style': self._get_communication_style(profile)
            }
        }
        
        return context
    
    def learn_reasoning_pattern(self, pattern_name: str, input_pattern: str, 
                              reasoning_approach: Dict, success: bool):
        """Learn and adapt reasoning patterns based on success/failure"""
        # Check if pattern already exists
        existing_pattern = ReasoningPattern.query.filter_by(
            pattern_name=pattern_name
        ).first()
        
        if existing_pattern:
            # Update existing pattern
            existing_pattern.usage_count += 1
            existing_pattern.last_updated = datetime.utcnow()
            
            # Update success rate using exponential moving average
            alpha = 0.1  # Learning rate
            current_success = 1.0 if success else 0.0
            existing_pattern.success_rate = (
                alpha * current_success + 
                (1 - alpha) * existing_pattern.success_rate
            )
        else:
            # Create new pattern
            new_pattern = ReasoningPattern()
            new_pattern.pattern_name = pattern_name
            new_pattern.input_pattern = input_pattern
            new_pattern.reasoning_approach = json.dumps(reasoning_approach)
            new_pattern.success_rate = 1.0 if success else 0.0
            new_pattern.usage_count = 1
            db.session.add(new_pattern)
        
        db.session.commit()
        logging.info(f"Updated reasoning pattern: {pattern_name}, Success: {success}")
    
    def get_best_reasoning_approach(self, input_text: str, context: Dict) -> Optional[Dict]:
        """Get the best reasoning approach based on learned patterns"""
        # Get all patterns ordered by success rate
        patterns = ReasoningPattern.query.filter(
            ReasoningPattern.success_rate >= 0.6
        ).order_by(ReasoningPattern.success_rate.desc()).limit(10).all()
        
        # Find the best matching pattern
        best_pattern = None
        best_score = 0.0
        
        for pattern in patterns:
            score = self._calculate_pattern_match_score(
                input_text, pattern.input_pattern, context
            )
            if score > best_score:
                best_score = score
                best_pattern = pattern
        
        if best_pattern and best_score > 0.5:  # Minimum confidence threshold
            reasoning_approach = json.loads(best_pattern.reasoning_approach)
            reasoning_approach['confidence'] = best_score
            reasoning_approach['pattern_name'] = best_pattern.pattern_name
            return reasoning_approach
        
        return None
    
    def get_memory_enhanced_context(self, session_id: str, current_context: Dict) -> Dict:
        """Enhance current context with long-term memory"""
        personalized_context = self.get_personalized_context(session_id)
        
        # Merge contexts
        enhanced_context = current_context.copy()
        enhanced_context.update({
            'long_term_memory': personalized_context,
            'user_modeling': {
                'interests': personalized_context['long_term_interests'],
                'reasoning_style': personalized_context['preferred_reasoning_style'],
                'expertise_indicators': personalized_context['personalization']
            }
        })
        
        return enhanced_context
    
    def _generate_anonymous_user_id(self, session_id: str) -> str:
        """Generate anonymous but consistent user ID"""
        # Use first 8 characters of session ID hash for privacy
        return hashlib.sha256(session_id.encode()).hexdigest()[:16]
    
    def _extract_interests_from_conversation(self, conversation_data: Dict) -> List[str]:
        """Extract interests/topics from conversation content"""
        interests = []
        text = conversation_data.get('user_message', '').lower()
        
        # Interest detection patterns
        interest_patterns = {
            'artificial_intelligence': ['ai', 'artificial intelligence', 'machine learning', 'neural', 'algorithm'],
            'science': ['science', 'physics', 'chemistry', 'biology', 'research', 'experiment'],
            'philosophy': ['philosophy', 'consciousness', 'existence', 'meaning', 'ethics', 'moral'],
            'technology': ['technology', 'computer', 'software', 'programming', 'coding'],
            'mathematics': ['math', 'mathematics', 'equation', 'calculation', 'statistics'],
            'creativity': ['creative', 'art', 'design', 'imagination', 'brainstorm'],
            'education': ['learn', 'study', 'education', 'knowledge', 'teaching'],
            'psychology': ['emotion', 'feeling', 'behavior', 'mind', 'psychology']
        }
        
        for interest, keywords in interest_patterns.items():
            if any(keyword in text for keyword in keywords):
                interests.append(interest)
        
        return interests
    
    def _merge_interests(self, current_interests: List[str], new_interests: List[str]) -> List[str]:
        """Merge new interests with existing ones, with recency weighting"""
        # Simple merge for now - could be enhanced with decay and weighting
        all_interests = list(set(current_interests + new_interests))
        return all_interests[:10]  # Keep top 10 interests
    
    def _update_preferences_from_conversation(self, preferences: Dict, conversation_data: Dict) -> Dict:
        """Update user preferences based on conversation patterns"""
        # Analyze message length preference
        message_length = len(conversation_data.get('user_message', ''))
        if message_length > 200:
            preferences['explanation_style'] = 'detailed'
        elif message_length > 100:
            preferences['explanation_style'] = 'comprehensive'
        else:
            preferences['explanation_style'] = 'concise'
        
        # Analyze question patterns
        if '?' in conversation_data.get('user_message', ''):
            if 'how' in conversation_data.get('user_message', '').lower():
                preferences.setdefault('preferred_question_types', []).append('explanatory')
            elif 'why' in conversation_data.get('user_message', '').lower():
                preferences.setdefault('preferred_question_types', []).append('analytical')
        
        return preferences
    
    def _adapt_reasoning_style(self, current_style: str, conversation_data: Dict) -> str:
        """Adapt reasoning style based on user feedback"""
        feedback = conversation_data.get('user_feedback')
        
        if feedback == 1:  # Positive feedback
            return current_style  # Keep current style if it's working
        elif feedback == -1:  # Negative feedback
            # Cycle through styles: balanced -> detailed -> concise -> balanced
            style_cycle = {
                'balanced': 'detailed',
                'detailed': 'concise', 
                'concise': 'balanced'
            }
            return style_cycle.get(current_style, 'balanced')
        
        return current_style
    
    def _analyze_user_conversation_patterns(self, conversations: List[Conversation]) -> Dict:
        """Analyze patterns in user's conversation history"""
        if not conversations:
            return {'pattern': 'new_user'}
        
        # Calculate various metrics
        total_conversations = len(conversations)
        avg_message_length = sum(len(c.user_message) for c in conversations) / total_conversations
        question_ratio = sum(1 for c in conversations if '?' in c.user_message) / total_conversations
        
        # Analyze feedback patterns
        feedback_conversations = [c for c in conversations if c.user_feedback is not None]
        positive_ratio = 0.0
        if feedback_conversations:
            positive_ratio = sum(1 for c in feedback_conversations if c.user_feedback > 0) / len(feedback_conversations)
        
        return {
            'conversation_frequency': 'high' if total_conversations > 20 else 'moderate',
            'message_style': 'detailed' if avg_message_length > 150 else 'concise',
            'interaction_type': 'inquisitive' if question_ratio > 0.6 else 'conversational',
            'satisfaction_level': 'high' if positive_ratio > 0.7 else 'moderate'
        }
    
    def _estimate_expertise_level(self, profile: UserProfile) -> str:
        """Estimate user's expertise level based on conversation history"""
        interests = json.loads(profile.interests) if profile.interests else []
        conversation_count = profile.total_conversations
        
        # Simple heuristic based on specialized interests and conversation depth
        specialized_interests = ['artificial_intelligence', 'science', 'philosophy', 'mathematics']
        specialized_count = sum(1 for interest in interests if interest in specialized_interests)
        
        if specialized_count >= 3 and conversation_count > 15:
            return 'expert'
        elif specialized_count >= 2 or conversation_count > 8:
            return 'intermediate'
        else:
            return 'beginner'
    
    def _get_communication_style(self, profile: UserProfile) -> str:
        """Get preferred communication style"""
        preferences = json.loads(profile.preferences) if profile.preferences else {}
        return preferences.get('communication_style', 'conversational')
    
    def _calculate_pattern_match_score(self, input_text: str, pattern: str, context: Dict) -> float:
        """Calculate how well an input matches a stored pattern"""
        # Simple similarity scoring - could be enhanced with semantic similarity
        input_lower = input_text.lower()
        pattern_lower = pattern.lower()
        
        # Check for keyword matches
        pattern_words = set(pattern_lower.split())
        input_words = set(input_lower.split())
        
        if not pattern_words:
            return 0.0
        
        # Calculate Jaccard similarity
        intersection = len(pattern_words & input_words)
        union = len(pattern_words | input_words)
        
        base_score = intersection / union if union > 0 else 0.0
        
        # Boost score based on context relevance
        context_boost = 0.0
        if 'long_term_memory' in context:
            user_interests = context['long_term_memory'].get('long_term_interests', [])
            if any(interest in pattern_lower for interest in user_interests):
                context_boost = 0.2
        
        return min(base_score + context_boost, 1.0)
    
    def cleanup_old_memories(self):
        """Clean up old memory data beyond the memory horizon"""
        cutoff_date = datetime.utcnow() - self.memory_horizon
        
        # Clean up old reasoning patterns with low success rates
        old_patterns = ReasoningPattern.query.filter(
            ReasoningPattern.last_updated < cutoff_date,
            ReasoningPattern.success_rate < 0.3
        ).all()
        
        for pattern in old_patterns:
            db.session.delete(pattern)
        
        # Clean up old user profiles with no recent activity
        old_profiles = UserProfile.query.filter(
            UserProfile.last_active < cutoff_date
        ).all()
        
        for profile in old_profiles:
            db.session.delete(profile)
        
        db.session.commit()
        
        if old_patterns or old_profiles:
            logging.info(f"Cleaned up {len(old_patterns)} old patterns and {len(old_profiles)} old profiles")


# Global instance
memory_system = HRMMemorySystem()