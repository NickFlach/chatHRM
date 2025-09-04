"""
Domain-Specific Reasoning Modules for HRM
Provides specialized reasoning approaches for different fields
"""
import json
import logging
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod


class DomainSpecialist(ABC):
    """Abstract base class for domain-specific reasoning"""
    
    def __init__(self, domain_name: str):
        self.domain_name = domain_name
        self.expertise_keywords = []
        self.reasoning_patterns = {}
    
    @abstractmethod
    def detect_domain_relevance(self, input_text: str, context: Dict) -> float:
        """Return confidence score (0-1) that this domain is relevant"""
        pass
    
    @abstractmethod
    def get_specialized_reasoning_approach(self, input_text: str, context: Dict) -> Dict:
        """Return domain-specific reasoning configuration"""
        pass
    
    @abstractmethod
    def enhance_response(self, response: str, reasoning_trace: List[Dict]) -> str:
        """Enhance response with domain-specific insights"""
        pass


class ScienceSpecialist(DomainSpecialist):
    """Specialist for scientific reasoning and analysis"""
    
    def __init__(self):
        super().__init__("science")
        self.expertise_keywords = [
            'hypothesis', 'experiment', 'theory', 'research', 'data', 'analysis',
            'physics', 'chemistry', 'biology', 'mathematics', 'statistics',
            'evidence', 'methodology', 'conclusion', 'peer-review', 'empirical'
        ]
        self.reasoning_patterns = {
            'hypothesis_formation': {
                'steps': ['observation', 'question', 'hypothesis', 'prediction'],
                'confidence_threshold': 0.7
            },
            'experimental_design': {
                'steps': ['variables', 'control', 'measurement', 'analysis'],
                'confidence_threshold': 0.8
            },
            'data_analysis': {
                'steps': ['collection', 'visualization', 'statistics', 'interpretation'],
                'confidence_threshold': 0.6
            }
        }
    
    def detect_domain_relevance(self, input_text: str, context: Dict) -> float:
        text_lower = input_text.lower()
        keyword_matches = sum(1 for keyword in self.expertise_keywords 
                             if keyword in text_lower)
        
        # Base score from keyword density
        base_score = min(keyword_matches / 3.0, 1.0)
        
        # Boost if user has science interests in long-term memory
        if 'long_term_memory' in context:
            interests = context['long_term_memory'].get('long_term_interests', [])
            if 'science' in interests or 'research' in interests:
                base_score = min(base_score + 0.2, 1.0)
        
        return base_score
    
    def get_specialized_reasoning_approach(self, input_text: str, context: Dict) -> Dict:
        approach = {
            'domain': self.domain_name,
            'reasoning_style': 'empirical_analysis',
            'high_level_focus': [
                'Evidence evaluation',
                'Hypothesis formation', 
                'Logical consistency',
                'Methodological rigor'
            ],
            'low_level_focus': [
                'Data accuracy',
                'Statistical validity',
                'Experimental controls',
                'Reproducibility factors'
            ],
            'processing_emphasis': {
                'analytical_depth': 0.8,
                'creative_exploration': 0.3,
                'practical_application': 0.6,
                'theoretical_framework': 0.9
            }
        }
        
        # Detect specific scientific reasoning pattern needed
        text_lower = input_text.lower()
        if any(word in text_lower for word in ['hypothesis', 'predict', 'theory']):
            approach['specific_pattern'] = 'hypothesis_formation'
        elif any(word in text_lower for word in ['experiment', 'test', 'measure']):
            approach['specific_pattern'] = 'experimental_design'
        elif any(word in text_lower for word in ['data', 'result', 'analyze']):
            approach['specific_pattern'] = 'data_analysis'
        
        return approach
    
    def enhance_response(self, response: str, reasoning_trace: List[Dict]) -> str:
        # Add scientific credibility markers
        enhanced = response
        
        # Add confidence indicators based on evidence strength
        evidence_indicators = [
            "Based on current scientific understanding",
            "The evidence suggests",
            "Research indicates that",
            "Studies have shown"
        ]
        
        # Add methodological awareness
        if 'uncertainty' not in response.lower():
            enhanced += "\n\nNote: Scientific understanding evolves with new evidence and research."
        
        return enhanced


class PhilosophySpecialist(DomainSpecialist):
    """Specialist for philosophical reasoning and analysis"""
    
    def __init__(self):
        super().__init__("philosophy")
        self.expertise_keywords = [
            'consciousness', 'existence', 'meaning', 'ethics', 'moral', 'justice',
            'truth', 'knowledge', 'belief', 'reality', 'metaphysics', 'epistemology',
            'logic', 'argument', 'premise', 'conclusion', 'validity', 'soundness'
        ]
        self.reasoning_patterns = {
            'ethical_analysis': {
                'frameworks': ['utilitarian', 'deontological', 'virtue_ethics'],
                'considerations': ['consequences', 'duties', 'character']
            },
            'epistemological_inquiry': {
                'approaches': ['empiricism', 'rationalism', 'pragmatism'],
                'questions': ['how_do_we_know', 'what_is_knowledge', 'certainty_limits']
            },
            'metaphysical_exploration': {
                'domains': ['reality_nature', 'causation', 'free_will', 'identity'],
                'methods': ['logical_analysis', 'thought_experiments', 'conceptual_clarification']
            }
        }
    
    def detect_domain_relevance(self, input_text: str, context: Dict) -> float:
        text_lower = input_text.lower()
        
        # Check for philosophical keywords
        keyword_score = sum(1 for keyword in self.expertise_keywords 
                           if keyword in text_lower) / len(self.expertise_keywords)
        
        # Check for philosophical question patterns
        philosophical_patterns = [
            'what is', 'why should', 'is it right', 'what makes',
            'do we have', 'can we know', 'what does it mean'
        ]
        pattern_score = sum(1 for pattern in philosophical_patterns 
                           if pattern in text_lower) * 0.2
        
        base_score = min(keyword_score * 3 + pattern_score, 1.0)
        
        # Boost for philosophy interest in user profile
        if 'long_term_memory' in context:
            interests = context['long_term_memory'].get('long_term_interests', [])
            if 'philosophy' in interests:
                base_score = min(base_score + 0.25, 1.0)
        
        return base_score
    
    def get_specialized_reasoning_approach(self, input_text: str, context: Dict) -> Dict:
        approach = {
            'domain': self.domain_name,
            'reasoning_style': 'dialectical_analysis',
            'high_level_focus': [
                'Conceptual clarification',
                'Argument structure',
                'Multiple perspectives',
                'Logical consistency'
            ],
            'low_level_focus': [
                'Premise validity',
                'Logical connections',
                'Counter-arguments',
                'Definitional precision'
            ],
            'processing_emphasis': {
                'analytical_depth': 0.9,
                'creative_exploration': 0.7,
                'practical_application': 0.4,
                'theoretical_framework': 1.0
            }
        }
        
        # Determine specific philosophical area
        text_lower = input_text.lower()
        if any(word in text_lower for word in ['right', 'wrong', 'should', 'ought', 'moral']):
            approach['specific_pattern'] = 'ethical_analysis'
        elif any(word in text_lower for word in ['know', 'truth', 'believe', 'certain']):
            approach['specific_pattern'] = 'epistemological_inquiry'
        elif any(word in text_lower for word in ['exist', 'real', 'nature', 'being']):
            approach['specific_pattern'] = 'metaphysical_exploration'
        
        return approach
    
    def enhance_response(self, response: str, reasoning_trace: List[Dict]) -> str:
        # Add philosophical depth markers
        enhanced = response
        
        # Ensure multiple perspectives are acknowledged
        if 'however' not in response.lower() and 'alternatively' not in response.lower():
            enhanced += "\n\nIt's worth considering alternative viewpoints on this question."
        
        # Add philosophical humility
        enhanced += "\n\nPhilosophical questions often resist definitive answers, inviting continued reflection and discussion."
        
        return enhanced


class CreativitySpecialist(DomainSpecialist):
    """Specialist for creative and innovative reasoning"""
    
    def __init__(self):
        super().__init__("creativity")
        self.expertise_keywords = [
            'creative', 'innovative', 'original', 'imagine', 'brainstorm',
            'design', 'art', 'inspiration', 'novel', 'unique', 'invention',
            'artistic', 'aesthetic', 'beauty', 'style', 'expression'
        ]
        self.reasoning_patterns = {
            'divergent_thinking': {
                'techniques': ['association', 'analogies', 'random_connections'],
                'goals': ['quantity', 'variety', 'originality']
            },
            'convergent_refinement': {
                'techniques': ['evaluation', 'synthesis', 'optimization'],
                'goals': ['quality', 'feasibility', 'elegance']
            },
            'iterative_creation': {
                'phases': ['ideation', 'prototyping', 'refinement', 'presentation'],
                'feedback_loops': ['self_critique', 'external_input', 'revision']
            }
        }
    
    def detect_domain_relevance(self, input_text: str, context: Dict) -> float:
        text_lower = input_text.lower()
        
        # Check for creativity keywords
        keyword_score = sum(1 for keyword in self.expertise_keywords 
                           if keyword in text_lower) / 5.0  # More lenient threshold
        
        # Check for creative request patterns
        creative_requests = [
            'come up with', 'think of', 'create', 'design', 'make something',
            'new idea', 'different way', 'alternative approach', 'brainstorm'
        ]
        request_score = sum(1 for request in creative_requests 
                           if request in text_lower) * 0.3
        
        base_score = min(keyword_score + request_score, 1.0)
        
        # Boost for creativity interest
        if 'long_term_memory' in context:
            interests = context['long_term_memory'].get('long_term_interests', [])
            if 'creativity' in interests or 'art' in interests:
                base_score = min(base_score + 0.3, 1.0)
        
        return base_score
    
    def get_specialized_reasoning_approach(self, input_text: str, context: Dict) -> Dict:
        approach = {
            'domain': self.domain_name,
            'reasoning_style': 'creative_synthesis',
            'high_level_focus': [
                'Novel combinations',
                'Unexpected connections',
                'Alternative perspectives',
                'Imaginative solutions'
            ],
            'low_level_focus': [
                'Associative links',
                'Pattern breaking',
                'Constraint relaxation',
                'Metaphorical thinking'
            ],
            'processing_emphasis': {
                'analytical_depth': 0.4,
                'creative_exploration': 1.0,
                'practical_application': 0.7,
                'theoretical_framework': 0.5
            }
        }
        
        # Determine creative approach needed
        text_lower = input_text.lower()
        if 'many' in text_lower or 'different' in text_lower or 'various' in text_lower:
            approach['specific_pattern'] = 'divergent_thinking'
        elif 'best' in text_lower or 'choose' in text_lower or 'refine' in text_lower:
            approach['specific_pattern'] = 'convergent_refinement'
        else:
            approach['specific_pattern'] = 'iterative_creation'
        
        return approach
    
    def enhance_response(self, response: str, reasoning_trace: List[Dict]) -> str:
        # Add creative encouragement
        enhanced = response
        
        # Encourage further exploration
        creative_endings = [
            "Feel free to build on these ideas and make them your own!",
            "These are just starting points—let your imagination take them further!",
            "Consider combining different elements to create something uniquely yours.",
            "What unexpected connections might you discover by exploring these concepts?"
        ]
        
        import random
        enhanced += "\n\n" + random.choice(creative_endings)
        
        return enhanced


class DomainSpecializationSystem:
    """Manages domain-specific reasoning specialists"""
    
    def __init__(self):
        self.specialists = {
            'science': ScienceSpecialist(),
            'philosophy': PhilosophySpecialist(), 
            'creativity': CreativitySpecialist()
        }
        self.confidence_threshold = 0.3
    
    def analyze_domain_relevance(self, input_text: str, context: Dict) -> Dict[str, float]:
        """Analyze which domains are relevant for this input"""
        relevance_scores = {}
        
        for domain_name, specialist in self.specialists.items():
            score = specialist.detect_domain_relevance(input_text, context)
            if score >= self.confidence_threshold:
                relevance_scores[domain_name] = score
        
        return relevance_scores
    
    def get_best_specialist(self, input_text: str, context: Dict) -> Optional[DomainSpecialist]:
        """Get the most relevant domain specialist"""
        relevance_scores = self.analyze_domain_relevance(input_text, context)
        
        if not relevance_scores:
            return None
        
        best_domain = max(relevance_scores.keys(), key=lambda k: relevance_scores[k])
        return self.specialists[best_domain]
    
    def get_specialized_reasoning_config(self, input_text: str, context: Dict) -> Optional[Dict]:
        """Get specialized reasoning configuration if applicable"""
        specialist = self.get_best_specialist(input_text, context)
        
        if specialist:
            config = specialist.get_specialized_reasoning_approach(input_text, context)
            config['specialist_confidence'] = self.analyze_domain_relevance(input_text, context)[specialist.domain_name]
            return config
        
        return None
    
    def enhance_response_with_specialization(self, response: str, reasoning_trace: List[Dict], 
                                           input_text: str, context: Dict) -> str:
        """Enhance response using domain specialization"""
        specialist = self.get_best_specialist(input_text, context)
        
        if specialist:
            enhanced_response = specialist.enhance_response(response, reasoning_trace)
            logging.info(f"Enhanced response using {specialist.domain_name} specialist")
            return enhanced_response
        
        return response
    
    def get_domain_insights(self, input_text: str, context: Dict) -> Dict:
        """Get insights about domain applicability"""
        relevance_scores = self.analyze_domain_relevance(input_text, context)
        
        insights = {
            'applicable_domains': list(relevance_scores.keys()),
            'domain_scores': relevance_scores,
            'primary_domain': max(relevance_scores.keys(), key=lambda k: relevance_scores[k]) if relevance_scores else None,
            'specialization_available': bool(relevance_scores)
        }
        
        return insights


# Global instance
domain_system = DomainSpecializationSystem()