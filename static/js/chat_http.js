/**
 * HTTP-based Chat Client - Works with Gunicorn sync workers
 * Uses AJAX and long polling instead of WebSockets
 */
class HTTPChatManager {
    constructor(sessionId) {
        this.sessionId = sessionId;
        this.isPolling = false;
        this.pollController = null;
        this.waitingForResponse = false;
        this.pollStartTime = null;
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

        // Add button event listeners
        const clearChatBtn = document.getElementById('clearChatBtn');
        const showStatsBtn = document.getElementById('showStatsBtn');
        const historyBtn = document.getElementById('historyBtn');
        const helpBtn = document.getElementById('helpBtn');

        if (clearChatBtn) {
            clearChatBtn.addEventListener('click', () => this.clearChat());
        }
        if (showStatsBtn) {
            showStatsBtn.addEventListener('click', () => this.showDetailedStats());
        }
        if (historyBtn) {
            historyBtn.addEventListener('click', () => this.showHistory());
        }
        if (helpBtn) {
            helpBtn.addEventListener('click', () => this.showHelp());
        }

        // Update sidebar with session info (after initialization)
        setTimeout(() => this.updateSidebar(), 100);
        
        // Start polling for responses
        this.startPolling();
        
        // Add initial message
        this.addMessage('bot', 'Hello! I\'m your HRM chatbot. I use Hierarchical Reasoning Model with ~27M parameters to provide thoughtful responses. How can I help you today?', new Date().toISOString());
    }

    async sendMessage() {
        const message = this.elements.messageInput.value.trim();
        if (!message || this.waitingForResponse) return;

        // Add user message to chat
        this.addMessage('user', message, new Date().toISOString());
        this.elements.messageInput.value = '';
        
        // Update message count (only for user messages)
        this.messageCount++;
        this.updateStats();
        
        // Show HRM processing started
        this.showHRMProcessingStart();
        
        // Show typing indicator and start waiting
        this.showTypingIndicator();
        this.waitingForResponse = true;
        this.pollStartTime = Date.now();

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
            this.waitingForResponse = false;
            this.addMessage('bot', 'Sorry, I encountered an error. Please try again.', new Date().toISOString());
        }
    }

    async startPolling() {
        if (this.isPolling) return;
        this.isPolling = true;
        this.waitingForResponse = false;

        while (this.isPolling) {
            try {
                // Only poll if we're waiting for a response
                if (!this.waitingForResponse) {
                    await this.delay(500);
                    continue;
                }

                this.pollController = new AbortController();
                
                const response = await fetch(`/api/chat/response/${this.sessionId}`, {
                    signal: this.pollController.signal
                });

                if (!response.ok) {
                    if (response.status === 404) {
                        // Session might not exist, stop waiting
                        this.waitingForResponse = false;
                        await this.delay(2000);
                        continue;
                    }
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }

                const result = await response.json();
                
                if (result.status === 'success' && result.response) {
                    this.handleResponse(result.response);
                    this.waitingForResponse = false;
                } else if (result.status === 'no_response') {
                    // No response yet, but stop aggressive polling after 30 seconds
                    if (this.pollStartTime && Date.now() - this.pollStartTime > 30000) {
                        this.waitingForResponse = false;
                        this.hideTypingIndicator();
                    }
                }

                await this.delay(500); // Faster polling interval for better responsiveness

            } catch (error) {
                if (error.name === 'AbortError') {
                    // Poll was cancelled, this is normal
                    break;
                }
                console.error('Polling error:', error);
                this.waitingForResponse = false;
                this.hideTypingIndicator();
                await this.delay(3000);
            }
        }
    }

    handleResponse(responseData) {
        console.log('Received response:', responseData);
        this.hideTypingIndicator();
        
        if (responseData.type === 'bot_response') {
            const conversationId = responseData.conversation_id || null;
            this.addMessage('bot', responseData.message, new Date(responseData.timestamp * 1000).toISOString(), conversationId);
            
            // Display HRM processing feedback
            if (responseData.reasoning_trace) {
                console.log('Displaying HRM processing with', responseData.reasoning_trace.length, 'steps');
                this.displayHRMProcessing(responseData);
            } else {
                console.log('No reasoning trace found in response');
            }
            
            // Don't increment messageCount here - only count user messages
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
                ${sender === 'bot' ? `
                    <div class="message-actions mt-2">
                        <button class="btn btn-sm btn-outline-success me-1 feedback-btn" data-feedback="1" data-conversation-id="${conversationId || 'temp'}">
                            <i data-feather="thumbs-up" style="width: 14px; height: 14px;"></i>
                        </button>
                        <button class="btn btn-sm btn-outline-danger feedback-btn" data-feedback="-1" data-conversation-id="${conversationId || 'temp'}">
                            <i data-feather="thumbs-down" style="width: 14px; height: 14px;"></i>
                        </button>
                    </div>
                ` : ''}
            </div>`;

        this.elements.chatMessages.appendChild(messageDiv);
        
        // Auto-scroll to bottom
        this.elements.chatMessages.scrollTop = this.elements.chatMessages.scrollHeight;
        
        // Initialize feather icons
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
        
        // Add event listeners for feedback buttons
        const feedbackButtons = messageDiv.querySelectorAll('.feedback-btn');
        feedbackButtons.forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                const feedback = parseInt(button.getAttribute('data-feedback'));
                const convId = button.getAttribute('data-conversation-id');
                this.submitFeedback(convId, feedback, button);
            });
        });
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

    clearChat() {
        // Clear the chat messages display
        const welcomeMessage = `
            <div class="text-center text-muted py-4">
                <i data-feather="message-circle" style="width: 3rem; height: 3rem;"></i>
                <p class="mt-2">Start a conversation with the HRM Chatbot</p>
            </div>
        `;
        this.elements.chatMessages.innerHTML = welcomeMessage;
        
        // Re-initialize feather icons
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
        
        // Reset counters
        this.messageCount = 0;
        this.feedbackCount = 0;
        this.updateStats();
        
        // Add initial message
        setTimeout(() => {
            this.addMessage('bot', 'Chat cleared! I\'m ready for a fresh conversation. How can I help you today?', new Date().toISOString());
        }, 500);
    }
    
    showDetailedStats() {
        const modal = this.createModal('Detailed Statistics', `
            <div class="row">
                <div class="col-md-6">
                    <h6><i data-feather="activity" class="me-2"></i>Session Stats</h6>
                    <ul class="list-unstyled">
                        <li><strong>Messages Sent:</strong> ${this.messageCount}</li>
                        <li><strong>Feedback Given:</strong> ${this.feedbackCount}</li>
                        <li><strong>Session ID:</strong> ${this.sessionId.substring(0, 12)}...</li>
                        <li><strong>Connection:</strong> <span class="badge bg-success">HTTP Active</span></li>
                    </ul>
                </div>
                <div class="col-md-6">
                    <h6><i data-feather="cpu" class="me-2"></i>HRM Model Stats</h6>
                    <ul class="list-unstyled">
                        <li><strong>Architecture:</strong> Hierarchical Reasoning</li>
                        <li><strong>Parameters:</strong> ~27M (CPU optimized)</li>
                        <li><strong>Reasoning Cycles:</strong> 8 high-level</li>
                        <li><strong>Processing Steps:</strong> 16 per cycle</li>
                        <li><strong>Max Reasoning Depth:</strong> 128 steps</li>
                    </ul>
                </div>
            </div>
            <hr>
            <div class="row">
                <div class="col-12">
                    <h6><i data-feather="shield" class="me-2"></i>Safety & Learning</h6>
                    <ul class="list-unstyled">
                        <li><strong>Content Filtering:</strong> Active (PII, toxic content)</li>
                        <li><strong>Learning Mode:</strong> Continuous from feedback</li>
                        <li><strong>Response Safety:</strong> Multi-layer validation</li>
                        <li><strong>Context Preservation:</strong> 10 message history</li>
                    </ul>
                </div>
            </div>
        `);
        this.showModal(modal);
    }
    
    async showHistory() {
        try {
            // Fetch conversation history from server
            const response = await fetch(`/api/chat/history/${this.sessionId}`);
            let historyData;
            
            if (response.ok) {
                historyData = await response.json();
            } else {
                historyData = { conversations: [], total: 0 };
            }
            
            let historyContent = '';
            if (historyData.conversations && historyData.conversations.length > 0) {
                historyContent = `
                    <div class="mb-3">
                        <small class="text-muted">Found ${historyData.total} conversation(s) in this session</small>
                    </div>
                `;
                
                historyData.conversations.forEach((conv, index) => {
                    const timestamp = new Date(conv.timestamp).toLocaleString();
                    const feedback = conv.feedback_score ? 
                        (conv.feedback_score > 0 ? '<span class="badge bg-success">👍</span>' : '<span class="badge bg-danger">👎</span>') : 
                        '<span class="badge bg-secondary">No feedback</span>';
                    
                    historyContent += `
                        <div class="card mb-2">
                            <div class="card-body py-2">
                                <div class="d-flex justify-content-between align-items-start">
                                    <div class="flex-grow-1">
                                        <strong>You:</strong> ${this.escapeHtml(conv.user_message.substring(0, 100))}${conv.user_message.length > 100 ? '...' : ''}
                                        <br>
                                        <strong>Bot:</strong> ${this.escapeHtml(conv.bot_response.substring(0, 100))}${conv.bot_response.length > 100 ? '...' : ''}
                                    </div>
                                    <div class="ms-2 text-end">
                                        ${feedback}
                                        <br>
                                        <small class="text-muted">${timestamp}</small>
                                    </div>
                                </div>
                            </div>
                        </div>
                    `;
                });
            } else {
                historyContent = `
                    <div class="text-center text-muted py-4">
                        <i data-feather="clock" style="width: 2rem; height: 2rem;"></i>
                        <p class="mt-2">No conversation history found for this session.</p>
                        <p><small>Start chatting to build your history!</small></p>
                    </div>
                `;
            }
            
            const modal = this.createModal('Conversation History', historyContent);
            this.showModal(modal);
            
        } catch (error) {
            console.error('Error fetching history:', error);
            const modal = this.createModal('Conversation History', `
                <div class="text-center text-muted py-4">
                    <i data-feather="alert-circle" style="width: 2rem; height: 2rem;"></i>
                    <p class="mt-2">Unable to load conversation history.</p>
                    <p><small>Error: ${error.message}</small></p>
                </div>
            `);
            this.showModal(modal);
        }
    }
    
    showHelp() {
        const helpContent = `
            <div class="row">
                <div class="col-12">
                    <h6><i data-feather="info" class="me-2"></i>About HRM Chatbot</h6>
                    <p>This chatbot uses a <strong>Hierarchical Reasoning Model (HRM)</strong> that processes information at multiple levels for more thoughtful responses.</p>
                </div>
            </div>
            
            <div class="row">
                <div class="col-md-6">
                    <h6><i data-feather="message-square" class="me-2"></i>How to Chat</h6>
                    <ul class="small">
                        <li><strong>Type naturally</strong> - Ask questions, share thoughts, or start discussions</li>
                        <li><strong>Use feedback</strong> - Give thumbs up/down on responses to help me learn</li>
                        <li><strong>Be specific</strong> - Detailed questions get better answers</li>
                        <li><strong>Context matters</strong> - I remember our conversation history</li>
                    </ul>
                </div>
                <div class="col-md-6">
                    <h6><i data-feather="cpu" class="me-2"></i>Technical Features</h6>
                    <ul class="small">
                        <li><strong>27M parameters</strong> optimized for CPU inference</li>
                        <li><strong>8 reasoning cycles</strong> with 16 steps each</li>
                        <li><strong>Real-time processing</strong> via HTTP polling</li>
                        <li><strong>Safety filtering</strong> for content and PII protection</li>
                    </ul>
                </div>
            </div>
            
            <hr>
            
            <div class="row">
                <div class="col-md-6">
                    <h6><i data-feather="zap" class="me-2"></i>What I Can Help With</h6>
                    <ul class="small">
                        <li>Answer questions and explain concepts</li>
                        <li>Brainstorm ideas and solutions</li>
                        <li>Analyze problems step-by-step</li>
                        <li>Engage in thoughtful discussions</li>
                        <li>Provide multiple perspectives on topics</li>
                    </ul>
                </div>
                <div class="col-md-6">
                    <h6><i data-feather="settings" class="me-2"></i>Available Commands</h6>
                    <ul class="small">
                        <li><strong>Clear Chat</strong> - Start a fresh conversation</li>
                        <li><strong>Stats</strong> - View detailed system information</li>
                        <li><strong>History</strong> - Review past conversations</li>
                        <li><strong>Help</strong> - Show this help information</li>
                    </ul>
                </div>
            </div>
            
            <div class="alert alert-info mt-3">
                <small><i data-feather="info" class="me-2"></i>
                <strong>Tip:</strong> I learn from your feedback! Use the thumbs up/down buttons on my responses to help me improve over time.</small>
            </div>
        `;
        
        const modal = this.createModal('Help & Information', helpContent);
        this.showModal(modal);
    }
    
    createModal(title, content) {
        return `
            <div class="modal fade" tabindex="-1" id="dynamicModal">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">${title}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            ${content}
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
    
    showModal(modalHtml) {
        // Remove existing dynamic modal if any
        const existingModal = document.getElementById('dynamicModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Add modal to DOM
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        
        // Initialize and show modal
        const modal = new bootstrap.Modal(document.getElementById('dynamicModal'));
        modal.show();
        
        // Re-initialize feather icons in the modal
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
        
        // Clean up when modal is hidden
        document.getElementById('dynamicModal').addEventListener('hidden.bs.modal', function() {
            this.remove();
        });
    }
    
    async submitFeedback(conversationId, feedback, buttonElement) {
        try {
            // Disable the feedback buttons to prevent double-clicking
            const parentDiv = buttonElement.closest('.message-actions');
            if (parentDiv) {
                const allButtons = parentDiv.querySelectorAll('.feedback-btn');
                allButtons.forEach(btn => btn.disabled = true);
            }
            
            // Send feedback to server
            const response = await fetch('/api/feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    conversation_id: conversationId,
                    feedback: feedback
                })
            });
            
            if (response.ok) {
                // Update feedback count
                this.feedbackCount++;
                this.updateStats();
                
                // Visual feedback - change button appearance
                if (feedback === 1) {
                    buttonElement.classList.remove('btn-outline-success');
                    buttonElement.classList.add('btn-success');
                } else {
                    buttonElement.classList.remove('btn-outline-danger');
                    buttonElement.classList.add('btn-danger');
                }
                
                // Show success message briefly
                const originalText = buttonElement.innerHTML;
                buttonElement.innerHTML = feedback === 1 ? '✓' : '✗';
                setTimeout(() => {
                    buttonElement.innerHTML = originalText;
                    if (typeof feather !== 'undefined') {
                        feather.replace();
                    }
                }, 1000);
                
            } else {
                // Re-enable buttons on error
                if (parentDiv) {
                    const allButtons = parentDiv.querySelectorAll('.feedback-btn');
                    allButtons.forEach(btn => btn.disabled = false);
                }
                console.error('Failed to submit feedback');
            }
            
        } catch (error) {
            console.error('Error submitting feedback:', error);
            // Re-enable buttons on error
            const parentDiv = buttonElement.closest('.message-actions');
            if (parentDiv) {
                const allButtons = parentDiv.querySelectorAll('.feedback-btn');
                allButtons.forEach(btn => btn.disabled = false);
            }
        }
    }

    showHRMProcessingStart() {
        console.log('Starting HRM processing display');
        const hrmContent = document.getElementById('hrmProcessingContent');
        if (!hrmContent) {
            console.log('HRM content element not found!');
            return;
        }

        hrmContent.innerHTML = `
            <div class="text-center py-2">
                <div class="spinner-border spinner-border-sm text-primary" role="status">
                    <span class="visually-hidden">Processing...</span>
                </div>
                <p class="small mt-2 mb-0 text-primary">HRM analyzing input...</p>
            </div>
        `;
    }

    displayHRMProcessing(responseData) {
        const hrmContent = document.getElementById('hrmProcessingContent');
        if (!hrmContent) return;

        const trace = responseData.reasoning_trace || [];
        const reasoningDepth = responseData.reasoning_depth || 0;
        const finalHighState = responseData.final_high_state || {};
        const finalLowState = responseData.final_low_state || {};

        if (trace.length === 0) {
            hrmContent.innerHTML = `
                <div class="text-center text-muted py-3">
                    <i data-feather="check-circle" class="mb-2 text-success" style="width: 2rem; height: 2rem;"></i>
                    <p class="small mb-0">Processing complete</p>
                </div>
            `;
            feather.replace();
            return;
        }

        let processingHTML = `
            <div class="small">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="text-success"><i data-feather="check-circle" style="width: 12px; height: 12px;"></i> Complete</span>
                    <span class="badge bg-info">${reasoningDepth} steps</span>
                </div>
                
                <div class="progress mb-2" style="height: 4px;">
                    <div class="progress-bar bg-success" role="progressbar" style="width: 100%"></div>
                </div>
                
                <div class="mb-2">
                    <strong>Processing Summary:</strong>
                    <div class="mt-1">
                        <div class="d-flex justify-content-between">
                            <span>High-level cycles:</span>
                            <span class="text-primary">${Math.max(...trace.map(t => t.cycle)) + 1}</span>
                        </div>
                        <div class="d-flex justify-content-between">
                            <span>Low-level steps:</span>
                            <span class="text-primary">${trace.length}</span>
                        </div>
                    </div>
                </div>
                
                <div class="accordion accordion-flush" id="hrmAccordion">
                    <div class="accordion-item">
                        <h2 class="accordion-header">
                            <button class="accordion-button collapsed py-2" type="button" data-bs-toggle="collapse" data-bs-target="#hrmDetails">
                                <small>View Processing Details</small>
                            </button>
                        </h2>
                        <div id="hrmDetails" class="accordion-collapse collapse" data-bs-parent="#hrmAccordion">
                            <div class="accordion-body py-2">
        `;

        // Show last few reasoning steps
        const lastSteps = trace.slice(-3);
        lastSteps.forEach((step, index) => {
            const highPhase = step.high_level?.phase || 'processing';
            const lowPhase = step.low_level?.phase || 'execution';
            
            processingHTML += `
                <div class="border-start border-2 border-primary ps-2 mb-2">
                    <div class="d-flex justify-content-between">
                        <small><strong>Cycle ${step.cycle + 1}, Step ${step.step + 1}</strong></small>
                        <small class="text-muted">Depth: ${step.reasoning_depth}</small>
                    </div>
                    <div class="row">
                        <div class="col-6">
                            <small class="text-muted">High-level:</small>
                            <br><small class="text-primary">${highPhase}</small>
                        </div>
                        <div class="col-6">
                            <small class="text-muted">Low-level:</small>
                            <br><small class="text-primary">${lowPhase}</small>
                        </div>
                    </div>
                </div>
            `;
        });

        processingHTML += `
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="mt-2 pt-2 border-top">
                    <div class="row text-center">
                        <div class="col-6">
                            <div class="text-muted small">Final State</div>
                            <div class="small text-success">${finalHighState.phase || 'complete'}</div>
                        </div>
                        <div class="col-6">
                            <div class="text-muted small">Mode</div>
                            <div class="small text-info">Hierarchical</div>
                        </div>
                    </div>
                </div>
            </div>
        `;

        hrmContent.innerHTML = processingHTML;
        
        // Re-initialize feather icons
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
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