# HRM Chatbot

## Overview

This is a Flask-based web application implementing a Hierarchical Reasoning Model (HRM) chatbot. The system features a custom neural architecture inspired by research papers, designed for CPU-optimized inference without GPU requirements. The chatbot includes real-time communication, safety filtering, conversation management, and adaptive learning capabilities through user feedback.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Architecture
- **Flask Web Framework**: Core web application with SQLAlchemy ORM for database operations
- **Real-time Communication**: Flask-SocketIO for WebSocket-based chat functionality
- **Custom Neural Model**: HierarchicalReasoningModel with two coupled recurrent modules operating at different timescales
- **Safety Layer**: Multi-layered content filtering system preventing harmful content and PII exposure
- **Session Management**: UUID-based session tracking with automatic cleanup and context preservation

### Frontend Architecture
- **Single Page Application**: Bootstrap-based responsive UI with dark theme
- **Real-time Interface**: Socket.IO client for bidirectional communication
- **Modular JavaScript**: ES6 classes for chat management, feedback collection, and statistics display
- **Progressive Enhancement**: Graceful degradation for users without JavaScript

### Database Schema
- **Conversations Table**: Stores chat history with session tracking, feedback scores, and context data
- **LearningExamples Table**: Manages training data from user interactions with quality scoring
- **ModelState Table**: Tracks model versions, parameters, and performance metrics

### Core Components

#### HRM Neural Architecture
- **Dual-Module Design**: High-level reasoning module operating over longer timescales coupled with low-level processing module
- **Hierarchical Processing**: 8 high-level cycles with 16 low-level steps per cycle for complex reasoning tasks
- **CPU Optimization**: ~27M parameter model designed for efficient inference on standard hardware

#### Safety and Moderation
- **Content Filtering**: Regex-based detection of toxic content, violence, and inappropriate topics
- **PII Protection**: Automatic detection and filtering of personal information (SSN, credit cards, emails, phone numbers)
- **Context-Aware Moderation**: Conversation history analysis for escalating problematic patterns

#### Learning System
- **Feedback Integration**: User thumbs up/down ratings automatically create training examples
- **Quality Scoring**: Automated assessment of interaction quality for training data curation
- **Incremental Training**: Continuous model improvement through user interaction data

## External Dependencies

### Core Framework Stack
- **Flask**: Web application framework with SQLAlchemy database integration
- **Flask-SocketIO**: Real-time bidirectional communication
- **PyTorch**: Neural network implementation and training
- **Transformers**: Tokenization and text processing utilities

### Frontend Libraries
- **Bootstrap 5**: UI framework with Replit dark theme
- **Socket.IO Client**: WebSocket communication
- **Feather Icons**: Lightweight icon system

### Database
- **SQLite**: Default local database (configurable via DATABASE_URL environment variable)
- **SQLAlchemy**: ORM with connection pooling and automatic reconnection

### Development and Testing
- **unittest**: Comprehensive test suite for model, safety, and conversation components
- **logging**: Structured logging throughout the application
- **ProxyFix**: Werkzeug middleware for proper header handling in deployed environments

The application is designed to be deployment-ready with environment-based configuration, comprehensive error handling, and scalable architecture patterns suitable for both development and production environments.