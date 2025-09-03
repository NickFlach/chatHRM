/**
 * HTTP-based Chat Client - Works with Gunicorn sync workers
 * Uses AJAX and long polling instead of WebSockets
 */
class HTTPChatManager {
    constructor(sessionId) {
        this.sessionId = sessionId;
        this.isPolling = false;
        this.pollController = null;
        this.init();
    }

    init() {
        // Get DOM elements
        this.elements = {
            chatMessages: document.getElementById('chatMessages'),
            messageInput: document.getElementById('messageInput'),
            sendButton: document.getElementById('sendButton'),
            typingIndicator: document.getElementById('typingIndicator')
        };

        // Initialize counters
        this.messageCount = 0;
        this.feedbackCount = 0;

        // Add event listeners
        this.elements.sendButton.addEventListener('click', () => this.sendMessage());
        this.elements.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Update sidebar with session info (after initialization)
        setTimeout(() => this.updateSidebar(), 100);
        
        // Start polling for responses
        this.startPolling();
        
        // Add initial message
        this.addMessage('bot', 'Hello! I\'m your HRM chatbot. I use Hierarchical Reasoning Model with ~27M parameters to provide thoughtful responses. How can I help you today?', new Date().toISOString());
    }

    async sendMessage() {
        const message = this.elements.messageInput.value.trim();
        if (!message) return;

        // Add user message to chat
        this.addMessage('user', message, new Date().toISOString());
        this.elements.messageInput.value = '';
        
        // Update message count
        this.messageCount++;
        this.updateStats();
        
        // Show typing indicator
        this.showTypingIndicator();

        try {
            // Send message via HTTP API
            const response = await fetch('/api/chat/send', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    message: message
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const result = await response.json();
            if (result.status === 'error') {
                throw new Error(result.error);
            }

        } catch (error) {
            console.error('Error sending message:', error);
            this.hideTypingIndicator();
            this.addMessage('bot', 'Sorry, I encountered an error. Please try again.', new Date().toISOString());
        }
    }

    async startPolling() {
        if (this.isPolling) return;
        this.isPolling = true;

        while (this.isPolling) {
            try {
                this.pollController = new AbortController();
                
                const response = await fetch(`/api/chat/response/${this.sessionId}`, {
                    signal: this.pollController.signal
                });

                if (!response.ok) {
                    if (response.status === 404) {
                        // Session might not exist, continue polling
                        await this.delay(2000);
                        continue;
                    }
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }

                const result = await response.json();
                
                if (result.status === 'success' && result.response) {
                    this.handleResponse(result.response);
                } else if (result.status === 'no_response') {
                    // No response yet, continue polling
                }

            } catch (error) {
                if (error.name === 'AbortError') {
                    // Poll was cancelled, this is normal
                    break;
                }
                console.error('Polling error:', error);
                await this.delay(3000); // Wait before retrying
            }
        }
    }

    handleResponse(responseData) {
        this.hideTypingIndicator();
        
        if (responseData.type === 'bot_response') {
            this.addMessage('bot', responseData.message, new Date(responseData.timestamp * 1000).toISOString());
            this.messageCount++;
            this.updateStats();
        } else if (responseData.type === 'error') {
            this.addMessage('bot', 'Sorry, I encountered an error processing your message.', new Date().toISOString());
        }
    }

    addMessage(sender, content, timestamp, conversationId = null) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}-message`;

        const time = new Date(timestamp).toLocaleTimeString([], { 
            hour: '2-digit', 
            minute: '2-digit' 
        });

        messageDiv.innerHTML = `
            <div class="message-content">
                <div class="message-text">${this.escapeHtml(content)}</div>
                <div class="message-time">${time}</div>
            </div>
            ${sender === 'bot' && conversationId ? `
            <div class="feedback-buttons" data-conversation-id="${conversationId}">
                <button class="btn btn-sm btn-outline-success feedback-btn" data-feedback="positive" title="Helpful response">
                    <i data-feather="thumbs-up"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger feedback-btn" data-feedback="negative" title="Not helpful">
                    <i data-feather="thumbs-down"></i>
                </button>
            </div>
            ` : ''}
        `;

        this.elements.chatMessages.appendChild(messageDiv);
        
        // Auto-scroll to bottom
        this.elements.chatMessages.scrollTop = this.elements.chatMessages.scrollHeight;
        
        // Initialize feather icons
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
    }

    showTypingIndicator() {
        if (this.elements.typingIndicator) {
            this.elements.typingIndicator.classList.remove('d-none');
            // Auto-scroll to show typing indicator
            setTimeout(() => {
                this.elements.chatMessages.scrollTop = this.elements.chatMessages.scrollHeight;
            }, 100);
        }
    }

    hideTypingIndicator() {
        if (this.elements.typingIndicator) {
            this.elements.typingIndicator.classList.add('d-none');
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    updateSidebar() {
        // Update connection status
        const connectionStatus = document.getElementById('connectionStatus');
        const sessionIdElement = document.getElementById('sessionId');
        
        if (connectionStatus) {
            connectionStatus.textContent = 'Connected';
            connectionStatus.className = 'badge bg-success';
        }
        
        if (sessionIdElement) {
            sessionIdElement.textContent = this.sessionId.substring(0, 8) + '...';
        }
    }
    
    updateStats() {
        const messageCountElement = document.getElementById('messageCount');
        const feedbackCountElement = document.getElementById('feedbackCount');
        
        if (messageCountElement) {
            messageCountElement.textContent = this.messageCount;
        }
        
        if (feedbackCountElement) {
            feedbackCountElement.textContent = this.feedbackCount;
        }
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    destroy() {
        this.isPolling = false;
        if (this.pollController) {
            this.pollController.abort();
        }
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Get session ID from window variable set by template
    const sessionId = window.initialSessionId;
    
    if (sessionId) {
        // Use HTTP-based chat (Gunicorn compatible)
        window.chatManager = new HTTPChatManager(sessionId);
        console.log('✅ HTTP Chat Manager initialized for Gunicorn compatibility');
    } else {
        console.error('❌ No session ID found');
    }
});