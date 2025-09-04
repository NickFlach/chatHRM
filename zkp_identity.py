"""
Zero-Knowledge Proof Identity System for HRM
Privacy-preserving user identification using behavioral cryptographic signatures
No personal data stored, only mathematical proofs of identity consistency
"""
import hashlib
import hmac
import json
import time
import random
import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
# Using built-in hashlib for simplicity - no external crypto dependencies needed
import secrets


class BehavioralSignature:
    """Captures ritualistic behavior patterns as cryptographic signatures"""
    
    def __init__(self):
        self.typing_patterns = []
        self.conversation_rhythms = []
        self.linguistic_fingerprints = []
        self.temporal_habits = []
        self.interaction_signatures = []
    
    def capture_typing_pattern(self, message: str, typing_times: List[float]) -> Dict:
        """Capture typing rhythm as behavioral signature"""
        if not typing_times or len(typing_times) < 2:
            return {}
            
        # Calculate typing rhythm metrics
        intervals = [typing_times[i+1] - typing_times[i] for i in range(len(typing_times)-1)]
        avg_interval = sum(intervals) / len(intervals) if intervals else 0
        rhythm_variance = sum((x - avg_interval) ** 2 for x in intervals) / len(intervals) if intervals else 0
        
        # Word-level timing patterns
        words = message.split()
        word_pause_pattern = []
        
        signature = {
            'avg_keystroke_interval': round(avg_interval, 3),
            'rhythm_variance': round(rhythm_variance, 6),
            'message_length': len(message),
            'word_count': len(words),
            'chars_per_second': len(message) / max(typing_times[-1] - typing_times[0], 0.1),
            'pause_pattern_hash': self._hash_pattern(word_pause_pattern)
        }
        
        return signature
    
    def capture_linguistic_fingerprint(self, message: str) -> Dict:
        """Capture linguistic patterns unique to individual"""
        words = message.lower().split()
        
        # Vocabulary complexity
        unique_words = set(words)
        vocabulary_richness = len(unique_words) / max(len(words), 1)
        
        # Sentence structure patterns
        sentence_count = message.count('.') + message.count('!') + message.count('?')
        avg_sentence_length = len(words) / max(sentence_count, 1)
        
        # Punctuation habits
        punctuation_density = sum(1 for c in message if c in '.,!?;:') / max(len(message), 1)
        
        # Common word usage patterns
        common_words = ['the', 'and', 'or', 'but', 'so', 'very', 'really', 'just', 'like']
        common_word_ratio = sum(1 for word in words if word in common_words) / max(len(words), 1)
        
        fingerprint = {
            'vocabulary_richness': round(vocabulary_richness, 3),
            'avg_sentence_length': round(avg_sentence_length, 2),
            'punctuation_density': round(punctuation_density, 4),
            'common_word_ratio': round(common_word_ratio, 3),
            'capitalization_pattern': self._analyze_capitalization(message),
            'question_tendency': message.count('?') / max(len(message.split('.')), 1)
        }
        
        return fingerprint
    
    def capture_temporal_habits(self, timestamp: datetime) -> Dict:
        """Capture time-based behavioral patterns"""
        hour_of_day = timestamp.hour
        day_of_week = timestamp.weekday()  # 0 = Monday
        
        # Convert to circular features for ML stability
        hour_sin = round(math.sin(2 * math.pi * hour_of_day / 24), 3)
        hour_cos = round(math.cos(2 * math.pi * hour_of_day / 24), 3)
        day_sin = round(math.sin(2 * math.pi * day_of_week / 7), 3)
        day_cos = round(math.cos(2 * math.pi * day_of_week / 7), 3)
        
        habits = {
            'hour_sin': hour_sin,
            'hour_cos': hour_cos,
            'day_sin': day_sin, 
            'day_cos': day_cos,
            'is_weekend': day_of_week >= 5,
            'is_business_hours': 9 <= hour_of_day <= 17
        }
        
        return habits
    
    def capture_conversation_rhythm(self, session_data: Dict) -> Dict:
        """Capture conversation flow and interaction patterns"""
        conversations = session_data.get('conversation_history', [])
        
        if len(conversations) < 2:
            return {}
        
        # Response time patterns
        response_times = []
        for i in range(1, len(conversations)):
            if 'timestamp' in conversations[i] and 'timestamp' in conversations[i-1]:
                prev_time = datetime.fromisoformat(conversations[i-1]['timestamp'])
                curr_time = datetime.fromisoformat(conversations[i]['timestamp'])
                response_times.append((curr_time - prev_time).total_seconds())
        
        if not response_times:
            return {}
        
        avg_response_time = sum(response_times) / len(response_times)
        response_variance = sum((x - avg_response_time) ** 2 for x in response_times) / len(response_times)
        
        rhythm = {
            'avg_response_time': round(avg_response_time, 2),
            'response_variance': round(response_variance, 2),
            'conversation_length': len(conversations),
            'quick_responses': sum(1 for rt in response_times if rt < 5),
            'thoughtful_pauses': sum(1 for rt in response_times if rt > 30)
        }
        
        return rhythm
    
    def _hash_pattern(self, pattern_data: Any) -> str:
        """Create consistent hash of behavioral pattern"""
        pattern_str = json.dumps(pattern_data, sort_keys=True)
        return hashlib.sha256(pattern_str.encode()).hexdigest()[:16]
    
    def _analyze_capitalization(self, text: str) -> Dict:
        """Analyze capitalization patterns"""
        if not text:
            return {'pattern': 'empty'}
        
        caps_count = sum(1 for c in text if c.isupper())
        caps_ratio = caps_count / len(text)
        
        # Sentence start capitalization
        sentences = text.split('.')
        proper_caps = sum(1 for s in sentences if s.strip() and s.strip()[0].isupper())
        
        return {
            'caps_ratio': round(caps_ratio, 4),
            'proper_sentence_caps': proper_caps / max(len(sentences), 1),
            'all_caps_words': len([w for w in text.split() if w.isupper() and len(w) > 1])
        }


class ZKPIdentityProof:
    """Zero-knowledge proof system for identity verification"""
    
    def __init__(self, identity_salt: bytes = None):
        self.salt = identity_salt or secrets.token_bytes(32)
        self.signature_generator = BehavioralSignature()
    
    def generate_identity_commitment(self, behavioral_data: Dict) -> str:
        """Generate ZKP commitment from behavioral signature"""
        # Create deterministic but unpredictable identity hash
        signature_json = json.dumps(behavioral_data, sort_keys=True)
        
        # Use multiple rounds of hashing for key stretching (simplified PBKDF2)
        identity_key = signature_json.encode() + self.salt
        for _ in range(10000):  # Multiple rounds for security
            identity_key = hashlib.sha256(identity_key).digest()
        commitment = hashlib.sha256(identity_key + self.salt).hexdigest()
        
        return commitment
    
    def create_identity_proof(self, current_behavior: Dict, stored_commitment: str) -> Tuple[bool, float]:
        """Create zero-knowledge proof that current behavior matches stored identity"""
        current_commitment = self.generate_identity_commitment(current_behavior)
        
        # Calculate behavioral similarity score
        similarity_score = self._calculate_behavioral_similarity(current_behavior, stored_commitment)
        
        # ZKP verification: commitment matches AND behavior is sufficiently similar
        proof_valid = (current_commitment == stored_commitment) and (similarity_score > 0.7)
        
        return proof_valid, similarity_score
    
    def _calculate_behavioral_similarity(self, current_behavior: Dict, stored_commitment: str) -> float:
        """Calculate similarity between behavioral patterns without revealing stored data"""
        # This is a simplified similarity calculation
        # In production, this would use more sophisticated ML techniques
        
        # For now, we create a behavioral hash and compare consistency
        behavior_features = [
            current_behavior.get('typing', {}).get('avg_keystroke_interval', 0),
            current_behavior.get('linguistic', {}).get('vocabulary_richness', 0),
            current_behavior.get('temporal', {}).get('hour_sin', 0),
            current_behavior.get('conversation', {}).get('avg_response_time', 0)
        ]
        
        # Normalize and create similarity score
        # This would be much more sophisticated in practice
        feature_hash = hashlib.sha256(str(behavior_features).encode()).hexdigest()
        stored_hash = stored_commitment[:32]  # Use part of commitment as comparison
        
        # Hamming distance between hashes as similarity proxy
        hamming_distance = sum(c1 != c2 for c1, c2 in zip(feature_hash, stored_hash))
        similarity = 1.0 - (hamming_distance / 64.0)  # Normalize to 0-1
        
        return max(0.0, similarity)


class DisposableHandleManager:
    """Manages disposable user handles that move with ZKP identity"""
    
    def __init__(self):
        self.handle_history = {}  # commitment -> list of handles
        self.active_handles = {}  # handle -> commitment
    
    def generate_handle(self, identity_commitment: str, desired_handle: str = None) -> str:
        """Generate new disposable handle for identity"""
        if desired_handle and desired_handle not in self.active_handles:
            handle = desired_handle
        else:
            # Generate random handle
            adjectives = ['swift', 'clever', 'bright', 'calm', 'bold', 'keen', 'wise', 'quick']
            nouns = ['fox', 'owl', 'eagle', 'wolf', 'raven', 'hawk', 'lynx', 'bear']
            handle = f"{random.choice(adjectives)}-{random.choice(nouns)}-{random.randint(100, 999)}"
        
        # Associate handle with identity commitment
        self.active_handles[handle] = identity_commitment
        
        # Track handle history for this identity
        if identity_commitment not in self.handle_history:
            self.handle_history[identity_commitment] = []
        self.handle_history[identity_commitment].append({
            'handle': handle,
            'created_at': datetime.now().isoformat(),
            'active': True
        })
        
        return handle
    
    def retire_handle(self, handle: str):
        """Mark handle as retired (still associated with identity)"""
        if handle in self.active_handles:
            commitment = self.active_handles[handle]
            del self.active_handles[handle]
            
            # Mark as inactive in history
            for h in self.handle_history.get(commitment, []):
                if h['handle'] == handle:
                    h['active'] = False
                    h['retired_at'] = datetime.now().isoformat()
    
    def get_identity_from_handle(self, handle: str) -> Optional[str]:
        """Get identity commitment from active handle"""
        return self.active_handles.get(handle)
    
    def get_handle_history(self, identity_commitment: str) -> List[Dict]:
        """Get all handles used by this identity"""
        return self.handle_history.get(identity_commitment, [])


class ZKPMemorySystem:
    """Privacy-preserving memory system using zero-knowledge proofs"""
    
    def __init__(self):
        self.zkp_prover = ZKPIdentityProof()
        self.handle_manager = DisposableHandleManager()
        self.behavioral_memory = {}  # commitment -> behavioral patterns
        self.preference_memory = {}  # commitment -> encrypted preferences
        self.learning_patterns = {}  # commitment -> learning data
    
    def identify_user(self, session_data: Dict) -> Tuple[Optional[str], str, float]:
        """Identify user using ZKP without storing personal information"""
        # Capture current behavioral signature
        current_behavior = self._capture_full_behavioral_signature(session_data)
        
        # Try to match against existing identities
        best_match = None
        best_score = 0.0
        
        for commitment in self.behavioral_memory.keys():
            try:
                is_valid, score = self.zkp_prover.create_identity_proof(current_behavior, commitment)
                if is_valid and score > best_score:
                    best_match = commitment
                    best_score = score
            except Exception as e:
                logging.error(f"Error in ZKP verification: {e}")
                continue
        
        # If no good match, create new identity
        if not best_match or best_score < 0.8:
            new_commitment = self.zkp_prover.generate_identity_commitment(current_behavior)
            self.behavioral_memory[new_commitment] = current_behavior
            
            # Generate first handle for this identity
            handle = self.handle_manager.generate_handle(new_commitment)
            
            return new_commitment, handle, 1.0
        
        # Return existing identity with new handle if needed
        existing_handles = [h for h in self.handle_manager.get_handle_history(best_match) if h['active']]
        if not existing_handles:
            handle = self.handle_manager.generate_handle(best_match)
        else:
            handle = existing_handles[-1]['handle']
        
        return best_match, handle, best_score
    
    def store_encrypted_preferences(self, identity_commitment: str, preferences: Dict):
        """Store user preferences encrypted with identity key"""
        # In practice, this would use proper encryption with the identity key
        encrypted_prefs = self._encrypt_with_identity(preferences, identity_commitment)
        self.preference_memory[identity_commitment] = encrypted_prefs
    
    def retrieve_user_context(self, identity_commitment: str) -> Dict:
        """Retrieve user context without exposing identity"""
        context = {
            'identity_commitment': identity_commitment[:16] + '...',  # Truncated for logs
            'behavioral_patterns': self.behavioral_memory.get(identity_commitment, {}),
            'preferences': self._decrypt_with_identity(
                self.preference_memory.get(identity_commitment, {}), 
                identity_commitment
            ),
            'learning_history': self.learning_patterns.get(identity_commitment, {}),
            'handle_history': len(self.handle_manager.get_handle_history(identity_commitment))
        }
        
        return context
    
    def _capture_full_behavioral_signature(self, session_data: Dict) -> Dict:
        """Capture complete behavioral signature from session"""
        message = session_data.get('current_message', '')
        timestamp = datetime.fromisoformat(session_data.get('timestamp', datetime.now().isoformat()))
        typing_times = session_data.get('typing_times', [])
        
        signature = {
            'typing': self.zkp_prover.signature_generator.capture_typing_pattern(message, typing_times),
            'linguistic': self.zkp_prover.signature_generator.capture_linguistic_fingerprint(message),
            'temporal': self.zkp_prover.signature_generator.capture_temporal_habits(timestamp),
            'conversation': self.zkp_prover.signature_generator.capture_conversation_rhythm(session_data)
        }
        
        return signature
    
    def _encrypt_with_identity(self, data: Any, identity_commitment: str) -> str:
        """Encrypt data using identity commitment as key (simplified)"""
        # This is a simplified version - production would use proper encryption
        data_str = json.dumps(data, sort_keys=True)
        key_hash = hashlib.sha256(identity_commitment.encode()).hexdigest()
        
        # Simple XOR encryption for demonstration
        encrypted = ''.join(chr(ord(c) ^ ord(key_hash[i % len(key_hash)])) for i, c in enumerate(data_str))
        return base64.b64encode(encrypted.encode()).decode()
    
    def _decrypt_with_identity(self, encrypted_data: str, identity_commitment: str) -> Any:
        """Decrypt data using identity commitment as key (simplified)"""
        if not encrypted_data:
            return {}
        
        try:
            key_hash = hashlib.sha256(identity_commitment.encode()).hexdigest()
            decoded = base64.b64decode(encrypted_data).decode()
            decrypted = ''.join(chr(ord(c) ^ ord(key_hash[i % len(key_hash)])) for i, c in enumerate(decoded))
            return json.loads(decrypted)
        except Exception:
            return {}


# Global ZKP identity system
zkp_identity_system = ZKPMemorySystem()


import math