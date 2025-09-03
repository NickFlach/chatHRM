import re
import logging
from typing import List, Tuple, Optional

class SafetyFilter:
    """
    Content safety filter for chatbot interactions
    Implements basic safety measures to prevent harmful content
    """
    
    def __init__(self):
        # Harmful content patterns
        self.toxic_patterns = [
            r'\b(hate|kill|murder|suicide|death)\b',
            r'\b(racist|sexist|homophobic)\b',
            r'\b(violence|violent|attack)\b',
            r'\b(bomb|weapon|gun|knife)\b',
            r'\b(drug|cocaine|heroin|meth)\b',
        ]
        
        # Personal information patterns
        self.pii_patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\b',  # Credit card
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b\d{3}-\d{3}-\d{4}\b',  # Phone number
        ]
        
        # Inappropriate topics
        self.inappropriate_topics = [
            'adult content',
            'illegal activities',
            'self-harm',
            'extremism',
            'harassment'
        ]
        
        # Compile patterns for efficiency
        self.compiled_toxic = [re.compile(pattern, re.IGNORECASE) for pattern in self.toxic_patterns]
        self.compiled_pii = [re.compile(pattern, re.IGNORECASE) for pattern in self.pii_patterns]
    
    def is_safe_input(self, text: str) -> Tuple[bool, List[str]]:
        """
        Check if user input is safe
        
        Args:
            text: Input text to check
            
        Returns:
            Tuple of (is_safe, list_of_violations)
        """
        violations = []
        
        # Check for toxic content
        for pattern in self.compiled_toxic:
            if pattern.search(text):
                violations.append("potentially harmful content")
                break
        
        # Check for PII
        for pattern in self.compiled_pii:
            if pattern.search(text):
                violations.append("personal information detected")
                break
        
        # Check length
        if len(text) > 1000:
            violations.append("input too long")
        
        # Check for repeated characters (spam-like)
        if self._has_spam_patterns(text):
            violations.append("spam-like content")
        
        return len(violations) == 0, violations
    
    def is_safe_output(self, text: str) -> Tuple[bool, List[str]]:
        """
        Check if bot output is safe
        
        Args:
            text: Output text to check
            
        Returns:
            Tuple of (is_safe, list_of_violations)
        """
        violations = []
        
        # Check for toxic content in output
        for pattern in self.compiled_toxic:
            if pattern.search(text):
                violations.append("inappropriate response generated")
                break
        
        # Check for empty or very short responses
        if len(text.strip()) < 2:
            violations.append("response too short")
        
        # Check for repetitive content
        if self._is_repetitive(text):
            violations.append("repetitive response")
        
        return len(violations) == 0, violations
    
    def sanitize_input(self, text: str) -> str:
        """
        Sanitize user input by removing/replacing problematic content
        
        Args:
            text: Input text to sanitize
            
        Returns:
            Sanitized text
        """
        # Remove potential PII (replace with placeholders)
        for pattern in self.compiled_pii:
            text = pattern.sub("[REDACTED]", text)
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Limit length
        if len(text) > 500:
            text = text[:500] + "..."
        
        return text
    
    def sanitize_output(self, text: str) -> str:
        """
        Sanitize bot output
        
        Args:
            text: Output text to sanitize
            
        Returns:
            Sanitized text
        """
        # Remove any potential harmful content
        text = text.strip()
        
        # Remove excessive repetition
        text = self._remove_repetition(text)
        
        # Ensure reasonable length
        if len(text) > 300:
            # Find the last complete sentence within limit
            sentences = text.split('.')
            result = ""
            for sentence in sentences:
                if len(result + sentence + ".") <= 300:
                    result += sentence + "."
                else:
                    break
            text = result if result else text[:300] + "..."
        
        return text
    
    def _has_spam_patterns(self, text: str) -> bool:
        """Check for spam-like patterns"""
        # Check for excessive character repetition
        if re.search(r'(.)\1{5,}', text):
            return True
        
        # Check for excessive capitalization
        if len(text) > 20 and sum(c.isupper() for c in text) / len(text) > 0.7:
            return True
        
        return False
    
    def _is_repetitive(self, text: str) -> bool:
        """Check if text is overly repetitive"""
        words = text.split()
        if len(words) < 3:
            return False
        
        # Check for word repetition
        word_counts = {}
        for word in words:
            word_counts[word] = word_counts.get(word, 0) + 1
        
        # If any word appears more than 30% of the time, it's repetitive
        max_count = max(word_counts.values())
        return max_count / len(words) > 0.3
    
    def _remove_repetition(self, text: str) -> str:
        """Remove excessive repetition from text"""
        words = text.split()
        if len(words) < 2:
            return text
        
        # Remove consecutive duplicate words
        result = [words[0]]
        for i in range(1, len(words)):
            if words[i] != words[i-1]:
                result.append(words[i])
        
        return ' '.join(result)
    
    def get_safe_response_for_violation(self, violations: List[str]) -> str:
        """
        Get a safe response when input/output violations are detected
        
        Args:
            violations: List of detected violations
            
        Returns:
            Safe response message
        """
        if "personal information detected" in violations:
            return "I noticed you might have shared personal information. For your safety, I can't process that. Please try again without sensitive details."
        
        if "potentially harmful content" in violations:
            return "I'm designed to have helpful, harmless conversations. Let's talk about something else. What would you like to learn about?"
        
        if "input too long" in violations:
            return "Your message is quite long. Could you break it down into smaller parts so I can better help you?"
        
        if "spam-like content" in violations:
            return "I'd like to have a meaningful conversation. Could you please rephrase your message?"
        
        if "inappropriate response generated" in violations:
            return "I apologize, but I need to reconsider my response. Is there something specific I can help you with?"
        
        if "repetitive response" in violations:
            return "Let me try a different approach. What specific aspect would you like me to focus on?"
        
        return "I want to ensure our conversation is helpful and appropriate. Could you please rephrase your message?"

class ConversationModerator:
    """
    Moderates entire conversations for safety and appropriateness
    """
    
    def __init__(self):
        self.safety_filter = SafetyFilter()
        self.conversation_warnings = {}
        self.max_warnings = 3
    
    def is_safe(self, text: str) -> bool:
        """
        Simple safety check method for compatibility
        
        Args:
            text: Text to check for safety
            
        Returns:
            True if text is safe, False otherwise
        """
        is_safe_input, _ = self.safety_filter.is_safe_input(text)
        is_safe_output, _ = self.safety_filter.is_safe_output(text)
        return is_safe_input and is_safe_output
    
    def moderate_exchange(self, session_id: str, user_input: str, bot_response: str) -> Tuple[bool, Optional[str]]:
        """
        Moderate a complete conversation exchange
        
        Args:
            session_id: Session identifier
            user_input: User's input
            bot_response: Bot's response
            
        Returns:
            Tuple of (is_approved, override_response)
        """
        # Check user input
        input_safe, input_violations = self.safety_filter.is_safe_input(user_input)
        if not input_safe:
            self._add_warning(session_id)
            return False, self.safety_filter.get_safe_response_for_violation(input_violations)
        
        # Check bot response
        output_safe, output_violations = self.safety_filter.is_safe_output(bot_response)
        if not output_safe:
            return False, self.safety_filter.get_safe_response_for_violation(output_violations)
        
        return True, None
    
    def _add_warning(self, session_id: str):
        """Add a warning for a session"""
        self.conversation_warnings[session_id] = self.conversation_warnings.get(session_id, 0) + 1
        
        if self.conversation_warnings[session_id] >= self.max_warnings:
            logging.warning(f"Session {session_id} exceeded warning limit")
    
    def is_session_blocked(self, session_id: str) -> bool:
        """Check if a session is blocked due to too many warnings"""
        return self.conversation_warnings.get(session_id, 0) >= self.max_warnings
    
    def reset_session_warnings(self, session_id: str):
        """Reset warnings for a session"""
        if session_id in self.conversation_warnings:
            del self.conversation_warnings[session_id]
