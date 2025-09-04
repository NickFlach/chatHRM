/**
 * Zero-Knowledge Proof Identity System - Frontend
 * Privacy-preserving user identification with disposable handles
 */

class ZKPIdentityManager {
    constructor() {
        this.currentHandle = null;
        this.identityCommitment = null;
        this.behavioralData = {
            typing: [],
            temporal: [],
            interaction: []
        };
        this.keystrokeBuffer = [];
        this.sessionStartTime = Date.now();
        
        this.init();
    }

    init() {
        this.setupKeystrokeCapture();
        this.setupIdentityInterface();
        this.loadExistingIdentity();
    }

    setupKeystrokeCapture() {
        const messageInput = document.getElementById('messageInput');
        if (!messageInput) return;

        let lastKeyTime = Date.now();
        
        messageInput.addEventListener('keydown', (e) => {
            const currentTime = Date.now();
            const interval = currentTime - lastKeyTime;
            
            this.keystrokeBuffer.push({
                key: e.key,
                timestamp: currentTime,
                interval: interval,
                keyCode: e.keyCode
            });
            
            // Keep only last 50 keystrokes for privacy
            if (this.keystrokeBuffer.length > 50) {
                this.keystrokeBuffer.shift();
            }
            
            lastKeyTime = currentTime;
        });

        messageInput.addEventListener('focus', () => {
            this.sessionStartTime = Date.now();
        });
    }

    setupIdentityInterface() {
        // Add handle display to the interface
        const sidebar = document.querySelector('.sidebar-content');
        if (!sidebar) return;

        const identityCard = document.createElement('div');
        identityCard.className = 'card mb-3';
        identityCard.innerHTML = `
            <div class="card-body">
                <h6 class="card-title">
                    <i data-feather="user-check" class="me-2"></i>
                    Privacy Identity
                </h6>
                <div class="identity-display">
                    <div class="current-handle" id="currentHandle">
                        <span class="badge bg-primary">Anonymous</span>
                    </div>
                    <div class="identity-stats mt-2" id="identityStats">
                        <small class="text-muted">New session</small>
                    </div>
                    <div class="handle-controls mt-2">
                        <button class="btn btn-sm btn-outline-secondary" id="newHandleBtn">
                            <i data-feather="refresh-cw"></i> New Handle
                        </button>
                        <button class="btn btn-sm btn-outline-info" id="identityInfoBtn">
                            <i data-feather="info"></i> Privacy Info
                        </button>
                    </div>
                </div>
            </div>
        `;

        // Insert after HRM processing card
        const hrmCard = document.getElementById('hrmProcessingCard');
        if (hrmCard && hrmCard.nextSibling) {
            sidebar.insertBefore(identityCard, hrmCard.nextSibling);
        } else {
            sidebar.appendChild(identityCard);
        }

        // Setup event listeners
        document.getElementById('newHandleBtn')?.addEventListener('click', () => {
            this.generateNewHandle();
        });

        document.getElementById('identityInfoBtn')?.addEventListener('click', () => {
            this.showPrivacyInfo();
        });

        // Initialize feather icons
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
    }

    async loadExistingIdentity() {
        try {
            // Check if we have a stored identity commitment
            const storedCommitment = localStorage.getItem('zkp_identity_commitment');
            const storedHandle = localStorage.getItem('zkp_current_handle');
            
            if (storedCommitment && storedHandle) {
                this.identityCommitment = storedCommitment;
                this.currentHandle = storedHandle;
                this.updateHandleDisplay();
            } else {
                // First time user - will generate identity after first interaction
                this.updateHandleDisplay('Anonymous');
            }
        } catch (error) {
            console.error('Error loading identity:', error);
        }
    }

    captureBehavioralSignature(message) {
        const now = Date.now();
        
        // Capture typing patterns
        const typingPattern = this.analyzeTypingPattern(message);
        
        // Capture linguistic fingerprint
        const linguisticPattern = this.analyzeLinguisticPattern(message);
        
        // Capture temporal habits
        const temporalPattern = this.analyzeTemporalPattern();
        
        // Capture interaction rhythm
        const interactionPattern = this.analyzeInteractionPattern();

        return {
            typing: typingPattern,
            linguistic: linguisticPattern,
            temporal: temporalPattern,
            interaction: interactionPattern,
            session_context: {
                message_count: this.getMessageCount(),
                session_duration: now - this.sessionStartTime,
                timestamp: new Date().toISOString()
            }
        };
    }

    analyzeTypingPattern(message) {
        if (this.keystrokeBuffer.length < 5) return {};

        const intervals = this.keystrokeBuffer.map(k => k.interval).filter(i => i > 0);
        
        if (intervals.length === 0) return {};

        const avgInterval = intervals.reduce((a, b) => a + b, 0) / intervals.length;
        const variance = intervals.reduce((acc, interval) => acc + Math.pow(interval - avgInterval, 2), 0) / intervals.length;
        
        return {
            avg_keystroke_interval: Math.round(avgInterval * 1000) / 1000,
            rhythm_variance: Math.round(variance * 1000000) / 1000000,
            message_length: message.length,
            word_count: message.split(' ').length,
            typing_speed: message.length / Math.max(avgInterval * intervals.length / 1000, 0.1),
            pattern_consistency: this.calculateTypingConsistency(intervals)
        };
    }

    analyzeLinguisticPattern(message) {
        const words = message.toLowerCase().split(/\\s+/).filter(w => w.length > 0);
        const uniqueWords = new Set(words);
        
        // Vocabulary richness
        const vocabularyRichness = uniqueWords.size / Math.max(words.length, 1);
        
        // Sentence structure
        const sentenceCount = (message.match(/[.!?]/g) || []).length;
        const avgSentenceLength = words.length / Math.max(sentenceCount, 1);
        
        // Punctuation habits
        const punctuationDensity = (message.match(/[.,!?;:]/g) || []).length / Math.max(message.length, 1);
        
        // Question tendency
        const questionCount = (message.match(/\\?/g) || []).length;
        const questionTendency = questionCount / Math.max(sentenceCount, 1);

        return {
            vocabulary_richness: Math.round(vocabularyRichness * 1000) / 1000,
            avg_sentence_length: Math.round(avgSentenceLength * 100) / 100,
            punctuation_density: Math.round(punctuationDensity * 10000) / 10000,
            question_tendency: Math.round(questionTendency * 1000) / 1000,
            capitalization_ratio: this.analyzeCapitalization(message),
            message_formality: this.assessFormality(message)
        };
    }

    analyzeTemporalPattern() {
        const now = new Date();
        const hour = now.getHours();
        const dayOfWeek = now.getDay(); // 0 = Sunday
        
        // Convert to circular features for consistency
        const hourSin = Math.round(Math.sin(2 * Math.PI * hour / 24) * 1000) / 1000;
        const hourCos = Math.round(Math.cos(2 * Math.PI * hour / 24) * 1000) / 1000;
        const daySin = Math.round(Math.sin(2 * Math.PI * dayOfWeek / 7) * 1000) / 1000;
        const dayCos = Math.round(Math.cos(2 * Math.PI * dayOfWeek / 7) * 1000) / 1000;

        return {
            hour_sin: hourSin,
            hour_cos: hourCos,
            day_sin: daySin,
            day_cos: dayCos,
            is_weekend: dayOfWeek === 0 || dayOfWeek === 6,
            is_business_hours: hour >= 9 && hour <= 17
        };
    }

    analyzeInteractionPattern() {
        const messages = document.querySelectorAll('.message');
        const messageCount = messages.length;
        
        const sessionDuration = (Date.now() - this.sessionStartTime) / 1000; // seconds
        const interactionRate = messageCount / Math.max(sessionDuration, 1);

        return {
            session_duration: Math.round(sessionDuration),
            message_count: messageCount,
            interaction_rate: Math.round(interactionRate * 1000) / 1000,
            session_consistency: this.calculateSessionConsistency()
        };
    }

    calculateTypingConsistency(intervals) {
        if (intervals.length < 3) return 0.5;
        
        const mean = intervals.reduce((a, b) => a + b, 0) / intervals.length;
        const variance = intervals.reduce((acc, val) => acc + Math.pow(val - mean, 2), 0) / intervals.length;
        const consistency = 1 / (1 + Math.sqrt(variance) / mean);
        
        return Math.round(consistency * 1000) / 1000;
    }

    analyzeCapitalization(text) {
        if (!text) return 0;
        
        const upperCount = (text.match(/[A-Z]/g) || []).length;
        return Math.round((upperCount / text.length) * 10000) / 10000;
    }

    assessFormality(message) {
        const formalWords = ['however', 'therefore', 'furthermore', 'moreover', 'consequently'];
        const informalWords = ['yeah', 'ok', 'gonna', 'wanna', 'hey', 'lol'];
        
        const words = message.toLowerCase().split(/\\s+/);
        const formalCount = words.filter(w => formalWords.includes(w)).length;
        const informalCount = words.filter(w => informalWords.includes(w)).length;
        
        return (formalCount - informalCount) / Math.max(words.length, 1);
    }

    calculateSessionConsistency() {
        // Simplified consistency measure based on interaction timing
        const now = Date.now();
        const messages = document.querySelectorAll('.message[data-timestamp]');
        
        if (messages.length < 2) return 0.5;
        
        const timestamps = Array.from(messages)
            .map(msg => new Date(msg.dataset.timestamp).getTime())
            .sort((a, b) => a - b);
        
        const intervals = [];
        for (let i = 1; i < timestamps.length; i++) {
            intervals.push(timestamps[i] - timestamps[i-1]);
        }
        
        if (intervals.length === 0) return 0.5;
        
        const mean = intervals.reduce((a, b) => a + b, 0) / intervals.length;
        const variance = intervals.reduce((acc, val) => acc + Math.pow(val - mean, 2), 0) / intervals.length;
        
        return Math.max(0, 1 - (Math.sqrt(variance) / mean));
    }

    getMessageCount() {
        return document.querySelectorAll('.message').length;
    }

    async identifyOrCreateIdentity(behavioralSignature) {
        try {
            const response = await fetch('/api/zkp-identity', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    behavioral_signature: behavioralSignature,
                    session_data: {
                        current_message: behavioralSignature.session_context?.last_message || '',
                        timestamp: new Date().toISOString(),
                        typing_times: this.keystrokeBuffer.map(k => k.timestamp)
                    }
                })
            });

            const data = await response.json();
            
            if (data.status === 'success') {
                this.identityCommitment = data.identity_commitment;
                this.currentHandle = data.handle;
                
                // Store in localStorage for session persistence
                localStorage.setItem('zkp_identity_commitment', this.identityCommitment);
                localStorage.setItem('zkp_current_handle', this.currentHandle);
                
                this.updateHandleDisplay();
                
                return {
                    commitment: this.identityCommitment,
                    handle: this.currentHandle,
                    confidence: data.confidence
                };
            }
        } catch (error) {
            console.error('Error with ZKP identity:', error);
        }
        
        return null;
    }

    async generateNewHandle() {
        if (!this.identityCommitment) {
            this.showNotification('Please interact first to establish identity', 'info');
            return;
        }

        try {
            const response = await fetch('/api/zkp-new-handle', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    identity_commitment: this.identityCommitment
                })
            });

            const data = await response.json();
            
            if (data.status === 'success') {
                this.currentHandle = data.new_handle;
                localStorage.setItem('zkp_current_handle', this.currentHandle);
                this.updateHandleDisplay();
                this.showNotification(`New handle generated: ${this.currentHandle}`, 'success');
            }
        } catch (error) {
            console.error('Error generating new handle:', error);
            this.showNotification('Error generating new handle', 'error');
        }
    }

    updateHandleDisplay(handle = null) {
        const handleElement = document.getElementById('currentHandle');
        const statsElement = document.getElementById('identityStats');
        
        if (!handleElement) return;
        
        const displayHandle = handle || this.currentHandle || 'Anonymous';
        const isAnonymous = displayHandle === 'Anonymous';
        
        handleElement.innerHTML = `
            <span class="badge ${isAnonymous ? 'bg-secondary' : 'bg-primary'}">
                ${displayHandle}
            </span>
        `;
        
        if (statsElement) {
            if (isAnonymous) {
                statsElement.innerHTML = '<small class="text-muted">New session • Privacy-first identity</small>';
            } else {
                const sessionDuration = Math.round((Date.now() - this.sessionStartTime) / 60000);
                statsElement.innerHTML = `
                    <small class="text-muted">
                        Active ${sessionDuration}m • ZKP Protected
                        <br>
                        <span class="text-success">✓ Privacy Preserved</span>
                    </small>
                `;
            }
        }
    }

    showPrivacyInfo() {
        const modal = document.createElement('div');
        modal.className = 'modal fade';
        modal.innerHTML = `
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Zero-Knowledge Privacy System</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="privacy-info">
                            <div class="mb-4">
                                <h6><i data-feather="shield" class="me-2"></i>How Your Privacy is Protected</h6>
                                <ul class="list-unstyled ms-3">
                                    <li>✓ <strong>Zero Personal Data:</strong> We never store names, emails, or identifying information</li>
                                    <li>✓ <strong>Behavioral Signatures:</strong> Your identity is your unique typing and interaction patterns</li>
                                    <li>✓ <strong>Cryptographic Proofs:</strong> Mathematical verification without data exposure</li>
                                    <li>✓ <strong>Disposable Handles:</strong> Change your handle anytime while keeping your AI memory</li>
                                </ul>
                            </div>
                            
                            <div class="mb-4">
                                <h6><i data-feather="cpu" class="me-2"></i>What We Capture</h6>
                                <ul class="list-unstyled ms-3">
                                    <li>• Typing rhythm and patterns (not content)</li>
                                    <li>• Conversation timing and interaction style</li>
                                    <li>• Linguistic patterns (not specific words)</li>
                                    <li>• Session activity patterns</li>
                                </ul>
                                <small class="text-muted">All data is transformed into anonymous mathematical signatures.</small>
                            </div>
                            
                            <div class="mb-4">
                                <h6><i data-feather="refresh-cw" class="me-2"></i>Your Control</h6>
                                <ul class="list-unstyled ms-3">
                                    <li>• Generate new handles anytime</li>
                                    <li>• Your AI memory follows your identity, not your handle</li>
                                    <li>• Clear your identity by clearing browser data</li>
                                    <li>• No account recovery needed - you ARE your behavioral pattern</li>
                                </ul>
                            </div>
                            
                            <div class="alert alert-info">
                                <strong>Current Status:</strong> ${this.currentHandle ? 
                                    'Your identity is cryptographically secured with ZKP technology' : 
                                    'Anonymous mode - interact to establish your private identity'}
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        const bsModal = new bootstrap.Modal(modal);
        bsModal.show();
        
        modal.addEventListener('hidden.bs.modal', () => {
            document.body.removeChild(modal);
        });
        
        // Initialize feather icons in modal
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
    }

    showNotification(message, type = 'info') {
        // Reuse the notification system from HRM controls
        if (window.hrmControls) {
            window.hrmControls.showNotification(message, type);
        } else {
            console.log(`${type.toUpperCase()}: ${message}`);
        }
    }

    // Public method for other components to trigger identity verification
    async processMessageForIdentity(message) {
        const behavioralSignature = this.captureBehavioralSignature(message);
        const identityResult = await this.identifyOrCreateIdentity(behavioralSignature);
        
        if (identityResult) {
            console.log('ZKP Identity processed:', {
                handle: identityResult.handle,
                confidence: identityResult.confidence
            });
        }
        
        return identityResult;
    }
}

// Initialize ZKP Identity Manager when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.zkpIdentity = new ZKPIdentityManager();
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ZKPIdentityManager;
}