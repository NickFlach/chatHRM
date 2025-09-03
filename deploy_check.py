#!/usr/bin/env python3
"""
Deployment readiness checker for HRM Chatbot
Verifies all components are working and ready for production
"""

import sys
import os
import logging
from typing import Dict, List, Tuple

def check_dependencies() -> Tuple[bool, List[str]]:
    """Check if all required dependencies are available"""
    errors = []
    
    try:
        import flask
        import flask_socketio
        import sqlalchemy
        import numpy
        print("✓ Core dependencies available")
    except ImportError as e:
        errors.append(f"Missing dependency: {e}")
    
    # Check optional dependencies
    try:
        import torch
        print("✓ PyTorch available for advanced features")
    except ImportError:
        print("⚠ PyTorch not available (using simplified implementation)")
    
    return len(errors) == 0, errors

def check_database() -> Tuple[bool, List[str]]:
    """Check database connectivity and tables"""
    errors = []
    
    try:
        from app import app, db
        with app.app_context():
            # Test database connection
            with db.engine.connect() as connection:
                connection.execute(db.text('SELECT 1'))
            print("✓ Database connection working")
            
            # Check if tables exist
            from models import Conversation, LearningExample, ModelState
            
            # Test table access
            Conversation.query.count()
            LearningExample.query.count()
            ModelState.query.count()
            print("✓ Database tables accessible")
            
    except Exception as e:
        errors.append(f"Database error: {e}")
    
    return len(errors) == 0, errors

def check_models() -> Tuple[bool, List[str]]:
    """Check if models can be loaded and used"""
    errors = []
    
    try:
        from hrm_model_simple import HRMChatbot
        chatbot = HRMChatbot()
        
        # Test basic functionality
        response = chatbot.chat("Hello")
        if not response or len(response) < 1:
            errors.append("Model not generating responses")
        else:
            print("✓ HRM model working")
            
    except Exception as e:
        errors.append(f"Model error: {e}")
    
    return len(errors) == 0, errors

def check_safety_systems() -> Tuple[bool, List[str]]:
    """Check safety filter and moderation"""
    errors = []
    
    try:
        from safety_filter import ConversationModerator
        moderator = ConversationModerator()
        
        # Test basic safety check
        is_safe = moderator.is_safe("Hello, how are you?")
        if not is_safe:
            errors.append("Safety filter blocking safe content")
        
        # Test PII detection
        pii_safe = moderator.is_safe("My email is test@example.com")
        if pii_safe:
            errors.append("Safety filter not detecting PII")
        
        print("✓ Safety systems working")
        
    except Exception as e:
        errors.append(f"Safety system error: {e}")
    
    return len(errors) == 0, errors

def check_training_system() -> Tuple[bool, List[str]]:
    """Check training and learning capabilities"""
    errors = []
    
    try:
        from training_simple import SimpleTrainer
        trainer = SimpleTrainer()
        
        # Test basic training functionality
        stats = trainer.get_training_stats()
        if not isinstance(stats, dict):
            errors.append("Training system not returning stats")
        
        print("✓ Training system working")
        
    except Exception as e:
        errors.append(f"Training system error: {e}")
    
    return len(errors) == 0, errors

def check_web_interface() -> Tuple[bool, List[str]]:
    """Check web interface components"""
    errors = []
    
    # Check template files
    required_templates = ['templates/chat.html', 'templates/index.html']
    for template in required_templates:
        if not os.path.exists(template):
            errors.append(f"Missing template: {template}")
    
    # Check static files
    if os.path.exists('static'):
        print("✓ Static files directory exists")
    else:
        errors.append("Missing static files directory")
    
    if len(errors) == 0:
        print("✓ Web interface files present")
    
    return len(errors) == 0, errors

def check_configuration() -> Tuple[bool, List[str]]:
    """Check configuration and environment"""
    errors = []
    
    # Check required environment variables
    if not os.environ.get('SESSION_SECRET'):
        errors.append("SESSION_SECRET environment variable not set")
    
    # Check if running in production mode
    if os.environ.get('FLASK_ENV') == 'production':
        print("✓ Production mode detected")
        if not os.environ.get('DATABASE_URL'):
            errors.append("DATABASE_URL should be set for production")
    else:
        print("ℹ Development mode")
    
    return len(errors) == 0, errors

def run_deployment_check() -> bool:
    """Run comprehensive deployment readiness check"""
    print("HRM Chatbot - Deployment Readiness Check")
    print("=" * 50)
    
    checks = [
        ("Dependencies", check_dependencies),
        ("Database", check_database),
        ("AI Models", check_models),
        ("Safety Systems", check_safety_systems),
        ("Training System", check_training_system),
        ("Web Interface", check_web_interface),
        ("Configuration", check_configuration)
    ]
    
    all_passed = True
    total_errors = []
    
    for check_name, check_func in checks:
        print(f"\\nChecking {check_name}...")
        try:
            passed, errors = check_func()
            if passed:
                print(f"✅ {check_name} - PASSED")
            else:
                print(f"❌ {check_name} - FAILED")
                total_errors.extend(errors)
                all_passed = False
        except Exception as e:
            print(f"❌ {check_name} - ERROR: {e}")
            total_errors.append(f"{check_name}: {e}")
            all_passed = False
    
    print("\\n" + "=" * 50)
    if all_passed:
        print("🚀 DEPLOYMENT READY!")
        print("All systems are working correctly.")
        print("You can safely deploy this application.")
    else:
        print("⚠️  DEPLOYMENT ISSUES DETECTED")
        print("\\nErrors to fix:")
        for error in total_errors:
            print(f"  • {error}")
        print("\\nPlease fix these issues before deploying.")
    
    return all_passed

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.WARNING)  # Reduce noise during checks
    
    ready = run_deployment_check()
    sys.exit(0 if ready else 1)