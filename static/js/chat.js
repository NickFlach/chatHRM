class HRMChatbot {
    constructor() {
        this.socket = io();
        this.sessionId = window.initialSessionId || null;
        this.messageCount = 0;
        this.feedbackCount = 0;
        this.currentFeedbackData = null;
        
        this.initializeElements();
        this.setupEventListeners();
        this.setupSocketEvents();
        
        // Start session if needed
        if (!this.sessionId) {
            this.startSession();
        } else {
            this.updateSessionDisplay();
        }
    }
    
    initializeElements() {
        this.elements = {
            chatMessages: document.getElementById('chatMessages'),
            messageInput: document.getElementById('messageInput'),
            messageForm: document.getElementById('messageForm'),
            sendButton: document.getElementById('sendButton'),
            typingIndicator: document.getElementById('typingIndicator'),
            connectionStatus: document.getElementById('connectionStatus'),
            sessionId: document.getElementById('sessionId'),
            messageCount: document.getElementById('messageCount'),
            feedbackCount: document.getElementById('feedbackCount'),
            clearChatBtn: document.getElementById('clearChatBtn'),
            showStatsBtn: document.getElementById('showStatsBtn'),
            historyBtn: document.getElementById('historyBtn'),
            helpBtn: document.getElementById('helpBtn'),
            feedbackModal: new bootstrap.Modal(document.getElementById('feedbackModal')),
            statsModal: new bootstrap.Modal(document.getElementById('statsModal')),
            correctionSection: document.getElementById('correctionSection'),
            correctionText: document.getElementById('correctionText'),
            submitFeedback: document.getElementById('submitFeedback')
        };
    }
    
    setupEventListeners() {
        // Message form
        this.elements.messageForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.sendMessage();
        });
        
        // Clear chat
        this.elements.clearChatBtn.addEventListener('click', () => {
            this.clearChat();
        });
        
        // Show stats
        this.elements.showStatsBtn.addEventListener('click', () => {
            this.showStats();
        });
        
        // History
        this.elements.historyBtn.addEventListener('click', () => {
            this.showHistory();
        });
        
        // Help
        this.elements.helpBtn.addEventListener('click', () => {
            this.showHelp();
        });
        
        // Feedback buttons
        document.querySelectorAll('[data-feedback]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const feedback = parseInt(e.target.closest('button').dataset.feedback);
                this.handleFeedbackSelection(feedback);
            });
        });
        
        // Submit feedback
        this.elements.submitFeedback.addEventListener('click', () => {
            this.submitFeedback();
        });
        
        // Auto-resize input
        this.elements.messageInput.addEventListener('input', () => {
            this.updateCharacterCount();
        });
    }
    
    setupSocketEvents() {
        // Connection events
        this.socket.on('connect', () => {
            this.updateConnectionStatus('connected', 'Connected');
            console.log('Connected to server');
        });
        
        this.socket.on('disconnect', () => {
            this.updateConnectionStatus('disconnected', 'Disconnected');
            console.log('Disconnected from server');
        });
        
        // Session events
        this.socket.on('session_created', (data) => {
            this.sessionId = data.session_id;
            this.updateSessionDisplay();
            if (data.message) {
                this.addMessage('bot', data.message, new Date().toISOString());
            }
        });
        
        // Message events
        this.socket.on('bot_typing', () => {
            this.showTypingIndicator();
        });
        
        this.socket.on('bot_response', (data) => {
            console.log('🔥 Bot response received:', data);
            this.hideTypingIndicator();
            this.addMessage('bot', data.message, data.timestamp, data.conversation_id);
            
            if (data.blocked) {
                this.updateConnectionStatus('blocked', 'Session Restricted');
            }
        });
        
        // Feedback events
        this.socket.on('feedback_received', (data) => {
            this.showNotification('Feedback received! Thank you for helping me learn.', 'success');
            this.feedbackCount++;
            this.updateStats();
        });
        
        // History events
        this.socket.on('conversation_history', (data) => {
            this.displayHistory(data.history);
        });
        
        // Session cleared
        this.socket.on('session_cleared', (data) => {
            this.sessionId = data.new_session_id;
            this.messageCount = 0;
            this.feedbackCount = 0;
            this.elements.chatMessages.innerHTML = `
                <div class="text-center text-muted py-4">
                    <i data-feather="message-circle" style="width: 3rem; height: 3rem;"></i>
                    <p class="mt-2">Start a conversation with the HRM Chatbot</p>
                </div>
            `;
            this.updateSessionDisplay();
            this.updateStats();
            if (data.message) {
                this.addMessage('bot', data.message, new Date().toISOString());
            }
            feather.replace();
        });
        
        // Error handling
        this.socket.on('error', (data) => {
            this.showNotification(data.message || 'An error occurred', 'danger');
            this.hideTypingIndicator();
        });
    }
    
    startSession() {
        this.socket.emit('start_session');
    }
    
    sendMessage() {
        const message = this.elements.messageInput.value.trim();
        
        console.log('🔥 sendMessage called with:', message, 'sessionId:', this.sessionId);
        
        if (!message || !this.sessionId) {
            console.log('❌ Message or session missing');
            return;
        }
        
        // Add user message to chat
        this.addMessage('user', message, new Date().toISOString());
        
        // Send to server
        console.log('🔥 Emitting send_message:', {
            session_id: this.sessionId,
            message: message
        });
        
        this.socket.emit('send_message', {
            session_id: this.sessionId,
            message: message
        });
        
        // Clear input and update stats
        this.elements.messageInput.value = '';
        this.messageCount++;
        this.updateStats();
        
        // Disable send button temporarily
        this.elements.sendButton.disabled = true;
        setTimeout(() => {
            this.elements.sendButton.disabled = false;
            this.elements.messageInput.focus();
        }, 1000);
    }
    
    addMessage(type, content, timestamp, conversationId = null) {
        const messagesContainer = this.elements.chatMessages;
        
        // Remove empty state if present
        const emptyState = messagesContainer.querySelector('.text-center.text-muted');
        if (emptyState) {
            emptyState.remove();
        }
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}-message`;
        
        const timeStr = new Date(timestamp).toLocaleTimeString();
        
        let feedbackButtons = '';
        if (type === 'bot' && conversationId) {
            feedbackButtons = `
                <div class="message-actions mt-2">
                    <button class="btn btn-sm btn-outline-success me-1" onclick="chatbot.showFeedbackModal(${conversationId})">
                        <i data-feather="thumbs-up"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="chatbot.showFeedbackModal(${conversationId})">
                        <i data-feather="thumbs-down"></i>
                    </button>
                </div>
            `;
        }
        
        messageDiv.innerHTML = `
            <div class="message-content">
                <div class="message-text">${this.escapeHtml(content)}</div>
                <small class="message-time text-muted">${timeStr}</small>
                ${feedbackButtons}
            </div>
        `;
        
        messagesContainer.appendChild(messageDiv);
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
        
        // Re-render feather icons
        feather.replace();
    }
    
    showFeedbackModal(conversationId) {
        this.currentFeedbackData = { conversation_id: conversationId };
        this.elements.correctionSection.classList.add('d-none');
        this.elements.correctionText.value = '';
        this.elements.feedbackModal.show();
    }
    
    handleFeedbackSelection(feedback) {
        if (feedback === -1) {
            this.elements.correctionSection.classList.remove('d-none');
        } else {
            this.elements.correctionSection.classList.add('d-none');
        }
        
        this.currentFeedbackData.feedback = feedback;
    }
    
    submitFeedback() {
        if (!this.currentFeedbackData || this.currentFeedbackData.feedback === undefined) {
            this.showNotification('Please select a feedback option', 'warning');
            return;
        }
        
        const feedbackData = {
            conversation_id: this.currentFeedbackData.conversation_id,
            feedback: this.currentFeedbackData.feedback
        };
        
        if (this.currentFeedbackData.feedback === -1) {
            const correction = this.elements.correctionText.value.trim();
            if (correction) {
                feedbackData.correction = correction;
            }
        }
        
        this.socket.emit('feedback', feedbackData);
        this.elements.feedbackModal.hide();
        this.currentFeedbackData = null;
    }
    
    showTypingIndicator() {
        this.elements.typingIndicator.classList.remove('d-none');
        this.elements.chatMessages.scrollTop = this.elements.chatMessages.scrollHeight;
    }
    
    hideTypingIndicator() {
        this.elements.typingIndicator.classList.add('d-none');
    }
    
    clearChat() {
        if (confirm('Are you sure you want to clear this chat session?')) {
            this.socket.emit('clear_session', { session_id: this.sessionId });
        }
    }
    
    showHistory() {
        this.socket.emit('get_history', { 
            session_id: this.sessionId,
            limit: 20
        });
    }
    
    displayHistory(history) {
        // This is a simple implementation - in a real app, you might want a dedicated modal
        let historyText = 'Recent conversation history:\n\n';
        history.forEach(conv => {
            const time = new Date(conv.timestamp).toLocaleString();
            historyText += `[${time}]\nUser: ${conv.user_message}\nBot: ${conv.bot_response}\n\n`;
        });
        
        alert(historyText);
    }
    
    showHelp() {
        const helpText = `
HRM Chatbot Help:

• Type your message and press Enter or click Send
• Provide feedback on responses using the thumbs up/down buttons
• Use the Clear Chat button to start a new session
• The chatbot learns from your feedback to improve responses
• Maximum message length is 500 characters
• The chatbot includes safety filtering for appropriate conversations

About HRM:
The Hierarchical Reasoning Model uses two coupled recurrent modules operating at different timescales to achieve deeper reasoning capabilities while remaining CPU-optimized.
        `;
        
        alert(helpText);
    }
    
    async showStats() {
        try {
            const response = await fetch('/api/stats');
            const stats = await response.json();
            
            const statsContent = `
                <div class="row g-3">
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body text-center">
                                <h5 class="card-title">Active Sessions</h5>
                                <h3 class="text-primary">${stats.active_sessions || 0}</h3>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body text-center">
                                <h5 class="card-title">Total Conversations</h5>
                                <h3 class="text-success">${stats.total_conversations || 0}</h3>
                            </div>
                        </div>
                    </div>
                    <div class="col-12">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">Model Information</h5>
                                <ul class="list-unstyled">
                                    <li><strong>Type:</strong> ${stats.model_type || 'HRM'}</li>
                                    <li><strong>Parameters:</strong> ${stats.model_parameters || '~27M'}</li>
                                    <li><strong>CPU Optimized:</strong> ${stats.cpu_optimized ? 'Yes' : 'No'}</li>
                                    <li><strong>Avg. Conversations/Session:</strong> ${(stats.average_conversations_per_session || 0).toFixed(1)}</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            
            document.getElementById('statsContent').innerHTML = statsContent;
            this.elements.statsModal.show();
        } catch (error) {
            console.error('Error loading stats:', error);
            this.showNotification('Failed to load statistics', 'danger');
        }
    }
    
    updateConnectionStatus(status, text) {
        const statusElement = this.elements.connectionStatus;
        statusElement.className = 'badge';
        
        switch (status) {
            case 'connected':
                statusElement.classList.add('bg-success');
                break;
            case 'disconnected':
                statusElement.classList.add('bg-danger');
                break;
            case 'blocked':
                statusElement.classList.add('bg-warning');
                break;
            default:
                statusElement.classList.add('bg-secondary');
        }
        
        statusElement.textContent = text;
    }
    
    updateSessionDisplay() {
        if (this.sessionId) {
            this.elements.sessionId.textContent = this.sessionId.substring(0, 8) + '...';
        }
    }
    
    updateStats() {
        this.elements.messageCount.textContent = this.messageCount;
        this.elements.feedbackCount.textContent = this.feedbackCount;
    }
    
    updateCharacterCount() {
        const current = this.elements.messageInput.value.length;
        const max = 500;
        
        // You could add a character counter here if needed
        if (current > max * 0.9) {
            this.elements.messageInput.classList.add('border-warning');
        } else {
            this.elements.messageInput.classList.remove('border-warning');
        }
    }
    
    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
        
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize chatbot when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.chatbot = new HRMChatbot();
});
