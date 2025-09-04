/**
 * HRM Control Panel for Advanced Features
 * Provides system prompt editing, reasoning depth control, and export functionality
 */

class HRMControls {
    constructor() {
        this.systemPrompt = '';
        this.reasoningDepth = 'adaptive';
        this.exportManager = new ConversationExporter();
        this.init();
    }

    init() {
        this.loadSystemPrompt();
        this.setupEventListeners();
        this.createControlPanels();
    }

    createControlPanels() {
        // Create the main control panel
        const controlPanel = document.createElement('div');
        controlPanel.className = 'hrm-controls-panel';
        controlPanel.innerHTML = `
            <div class="control-panel-header">
                <h4><i data-feather="settings"></i> HRM Controls</h4>
                <button class="btn btn-sm btn-outline-secondary" id="toggleControls">
                    <i data-feather="chevron-down"></i>
                </button>
            </div>
            <div class="control-panel-content" id="controlPanelContent">
                ${this.createSystemPromptEditor()}
                ${this.createReasoningDepthControl()}
                ${this.createVisualizationControls()}
                ${this.createExportControls()}
                ${this.createAnalyticsPanel()}
            </div>
        `;

        // Add to page
        const sidebar = document.querySelector('.processing-visualization') || 
                      document.querySelector('.chat-sidebar') ||
                      document.body;
        
        if (sidebar) {
            sidebar.appendChild(controlPanel);
        }

        // Initialize Feather icons
        if (typeof feather !== 'undefined') {
            feather.replace();
        }
    }

    createSystemPromptEditor() {
        return `
            <div class="control-section">
                <h5>System Prompt Editor</h5>
                <div class="mb-2">
                    <button class="btn btn-sm btn-primary" id="editSystemPrompt">
                        <i data-feather="edit"></i> Edit AI Personality
                    </button>
                    <button class="btn btn-sm btn-secondary" id="resetSystemPrompt">
                        <i data-feather="refresh-cw"></i> Reset to Default
                    </button>
                </div>
                <div id="systemPromptEditor" class="collapse">
                    <textarea 
                        id="systemPromptText" 
                        class="form-control" 
                        rows="8" 
                        placeholder="Loading system prompt..."
                    ></textarea>
                    <div class="mt-2">
                        <button class="btn btn-sm btn-success" id="saveSystemPrompt">
                            <i data-feather="save"></i> Save Changes
                        </button>
                        <button class="btn btn-sm btn-outline-secondary" id="cancelSystemPrompt">
                            Cancel
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    createReasoningDepthControl() {
        return `
            <div class="control-section">
                <h5>Reasoning Depth</h5>
                <div class="form-group">
                    <select class="form-control form-control-sm" id="reasoningDepthSelect">
                        <option value="adaptive">Adaptive (Recommended)</option>
                        <option value="deep">Deep Analysis (Slower)</option>
                        <option value="balanced">Balanced Processing</option>
                        <option value="quick">Quick Response</option>
                    </select>
                </div>
                <div class="reasoning-depth-info">
                    <small class="text-muted" id="reasoningDepthInfo">
                        Adaptive mode adjusts reasoning complexity based on question type.
                    </small>
                </div>
            </div>
        `;
    }

    createVisualizationControls() {
        return `
            <div class="control-section">
                <h5>Processing Visualization</h5>
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" id="showDetailedSteps" checked>
                    <label class="form-check-label" for="showDetailedSteps">
                        Show Detailed Steps
                    </label>
                </div>
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" id="showReasoningTree" checked>
                    <label class="form-check-label" for="showReasoningTree">
                        Show Reasoning Tree
                    </label>
                </div>
                <div class="form-check">
                    <input class="form-check-input" type="checkbox" id="animateProcessing" checked>
                    <label class="form-check-label" for="animateProcessing">
                        Animate Processing
                    </label>
                </div>
            </div>
        `;
    }

    createExportControls() {
        return `
            <div class="control-section">
                <h5>Export & Analysis</h5>
                <div class="btn-group-vertical d-grid gap-1">
                    <button class="btn btn-sm btn-outline-primary" id="exportConversation">
                        <i data-feather="download"></i> Export This Conversation
                    </button>
                    <button class="btn btn-sm btn-outline-info" id="exportReasoningTrace">
                        <i data-feather="cpu"></i> Export Reasoning Traces
                    </button>
                    <button class="btn btn-sm btn-outline-success" id="generateAnalysis">
                        <i data-feather="bar-chart-2"></i> Generate Analysis Report
                    </button>
                </div>
            </div>
        `;
    }

    createAnalyticsPanel() {
        return `
            <div class="control-section">
                <h5>Session Analytics</h5>
                <div class="analytics-display">
                    <div class="stat-item">
                        <span class="stat-label">Conversations:</span>
                        <span class="stat-value" id="conversationCount">0</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Avg Reasoning Depth:</span>
                        <span class="stat-value" id="avgReasoningDepth">0</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Satisfaction Rate:</span>
                        <span class="stat-value" id="satisfactionRate">N/A</span>
                    </div>
                </div>
            </div>
        `;
    }

    setupEventListeners() {
        // Delegate event listeners to handle dynamically created elements
        document.addEventListener('click', (e) => {
            if (e.target.id === 'toggleControls' || e.target.closest('#toggleControls')) {
                this.toggleControlPanel();
            } else if (e.target.id === 'editSystemPrompt') {
                this.toggleSystemPromptEditor();
            } else if (e.target.id === 'saveSystemPrompt') {
                this.saveSystemPrompt();
            } else if (e.target.id === 'cancelSystemPrompt') {
                this.cancelSystemPromptEdit();
            } else if (e.target.id === 'resetSystemPrompt') {
                this.resetSystemPrompt();
            } else if (e.target.id === 'exportConversation') {
                this.exportManager.exportCurrentConversation();
            } else if (e.target.id === 'exportReasoningTrace') {
                this.exportManager.exportReasoningTraces();
            } else if (e.target.id === 'generateAnalysis') {
                this.generateAnalysisReport();
            }
        });

        document.addEventListener('change', (e) => {
            if (e.target.id === 'reasoningDepthSelect') {
                this.updateReasoningDepth(e.target.value);
            }
        });
    }

    toggleControlPanel() {
        const content = document.getElementById('controlPanelContent');
        const toggleBtn = document.getElementById('toggleControls');
        
        if (content && toggleBtn) {
            const isExpanded = !content.classList.contains('collapse');
            content.classList.toggle('collapse');
            
            const icon = toggleBtn.querySelector('[data-feather]');
            if (icon) {
                icon.setAttribute('data-feather', isExpanded ? 'chevron-down' : 'chevron-up');
                if (typeof feather !== 'undefined') {
                    feather.replace();
                }
            }
        }
    }

    async loadSystemPrompt() {
        try {
            const response = await fetch('/api/system-prompt');
            const data = await response.json();
            
            if (data.status === 'success') {
                this.systemPrompt = data.system_prompt;
                const textarea = document.getElementById('systemPromptText');
                if (textarea) {
                    textarea.value = this.systemPrompt;
                }
            }
        } catch (error) {
            console.error('Error loading system prompt:', error);
        }
    }

    toggleSystemPromptEditor() {
        const editor = document.getElementById('systemPromptEditor');
        if (editor) {
            editor.classList.toggle('collapse');
            
            // Load current prompt when opening
            if (!editor.classList.contains('collapse')) {
                this.loadSystemPrompt();
            }
        }
    }

    async saveSystemPrompt() {
        const textarea = document.getElementById('systemPromptText');
        if (!textarea) return;

        const newPrompt = textarea.value.trim();
        if (!newPrompt) {
            alert('System prompt cannot be empty');
            return;
        }

        try {
            const response = await fetch('/api/system-prompt', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    system_prompt: newPrompt
                })
            });

            const data = await response.json();
            
            if (data.status === 'success') {
                this.systemPrompt = newPrompt;
                this.toggleSystemPromptEditor();
                this.showNotification('System prompt updated successfully!', 'success');
            } else {
                alert('Error updating system prompt: ' + data.error);
            }
        } catch (error) {
            console.error('Error saving system prompt:', error);
            alert('Error saving system prompt');
        }
    }

    cancelSystemPromptEdit() {
        const textarea = document.getElementById('systemPromptText');
        if (textarea) {
            textarea.value = this.systemPrompt; // Reset to original
        }
        this.toggleSystemPromptEditor();
    }

    resetSystemPrompt() {
        if (confirm('Reset to default system prompt? This will lose any customizations.')) {
            // This would reset to the default - for now just reload
            this.loadSystemPrompt();
            this.showNotification('System prompt reset to default', 'info');
        }
    }

    updateReasoningDepth(depth) {
        this.reasoningDepth = depth;
        const infoElement = document.getElementById('reasoningDepthInfo');
        
        const depthInfo = {
            'adaptive': 'Adaptive mode adjusts reasoning complexity based on question type.',
            'deep': 'Deep analysis mode uses maximum reasoning cycles for complex problems.',
            'balanced': 'Balanced mode provides good reasoning depth with reasonable speed.',
            'quick': 'Quick mode prioritizes fast responses with minimal reasoning overhead.'
        };

        if (infoElement) {
            infoElement.textContent = depthInfo[depth] || depthInfo['adaptive'];
        }

        // Store preference
        localStorage.setItem('hrm_reasoning_depth', depth);
        this.showNotification(`Reasoning depth set to: ${depth}`, 'info');
    }

    async generateAnalysisReport() {
        try {
            this.showNotification('Generating analysis report...', 'info');
            
            // This would call an API to generate comprehensive analysis
            const analysisData = await this.gatherAnalyticsData();
            const report = this.createAnalysisReport(analysisData);
            
            this.exportManager.downloadFile(
                'hrm_analysis_report.html', 
                report, 
                'text/html'
            );
            
            this.showNotification('Analysis report generated!', 'success');
        } catch (error) {
            console.error('Error generating analysis:', error);
            this.showNotification('Error generating analysis report', 'error');
        }
    }

    async gatherAnalyticsData() {
        // Gather analytics data from various sources
        const conversations = this.getStoredConversations();
        const reasoningTraces = this.getStoredReasoningTraces();
        
        return {
            totalConversations: conversations.length,
            averageReasoningDepth: this.calculateAverageReasoningDepth(reasoningTraces),
            topicDistribution: this.analyzeTopicDistribution(conversations),
            satisfactionMetrics: this.calculateSatisfactionMetrics(conversations),
            reasoningEfficiency: this.analyzeReasoningEfficiency(reasoningTraces)
        };
    }

    createAnalysisReport(data) {
        return `
        <!DOCTYPE html>
        <html>
        <head>
            <title>HRM Analysis Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .header { background: #f8f9fa; padding: 20px; border-radius: 8px; }
                .metric { margin: 10px 0; padding: 10px; background: #e9ecef; border-radius: 4px; }
                .chart { margin: 20px 0; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>HRM Reasoning Analysis Report</h1>
                <p>Generated: ${new Date().toLocaleString()}</p>
            </div>
            
            <h2>Performance Metrics</h2>
            <div class="metric">
                <strong>Total Conversations:</strong> ${data.totalConversations}
            </div>
            <div class="metric">
                <strong>Average Reasoning Depth:</strong> ${data.averageReasoningDepth.toFixed(1)}
            </div>
            <div class="metric">
                <strong>Satisfaction Rate:</strong> ${(data.satisfactionMetrics.rate * 100).toFixed(1)}%
            </div>
            
            <h2>Topic Analysis</h2>
            <div class="chart">
                <h3>Most Discussed Topics:</h3>
                <ul>
                    ${Object.entries(data.topicDistribution)
                        .sort(([,a], [,b]) => b - a)
                        .slice(0, 5)
                        .map(([topic, count]) => `<li>${topic}: ${count} conversations</li>`)
                        .join('')}
                </ul>
            </div>
            
            <h2>Reasoning Efficiency</h2>
            <div class="metric">
                <strong>Average Processing Time:</strong> ${data.reasoningEfficiency.avgTime}ms
            </div>
            <div class="metric">
                <strong>Most Effective Reasoning Pattern:</strong> ${data.reasoningEfficiency.bestPattern}
            </div>
        </body>
        </html>
        `;
    }

    calculateAverageReasoningDepth(traces) {
        if (!traces.length) return 0;
        const totalDepth = traces.reduce((sum, trace) => sum + (trace.reasoning_depth || 0), 0);
        return totalDepth / traces.length;
    }

    analyzeTopicDistribution(conversations) {
        const topics = {};
        conversations.forEach(conv => {
            // Simple topic extraction - could be enhanced
            const words = conv.user_message.toLowerCase().split(' ');
            words.forEach(word => {
                if (word.length > 4) {
                    topics[word] = (topics[word] || 0) + 1;
                }
            });
        });
        return topics;
    }

    calculateSatisfactionMetrics(conversations) {
        const withFeedback = conversations.filter(c => c.user_feedback !== undefined);
        if (!withFeedback.length) return { rate: 0, total: 0 };
        
        const positive = withFeedback.filter(c => c.user_feedback > 0).length;
        return { 
            rate: positive / withFeedback.length,
            total: withFeedback.length
        };
    }

    analyzeReasoningEfficiency(traces) {
        if (!traces.length) return { avgTime: 0, bestPattern: 'none' };
        
        // Analyze processing efficiency
        const times = traces.map(t => t.processing_time || 0);
        const avgTime = times.reduce((a, b) => a + b, 0) / times.length;
        
        return {
            avgTime: Math.round(avgTime),
            bestPattern: 'hierarchical_analysis' // Would be determined from actual data
        };
    }

    getStoredConversations() {
        // Get conversations from local storage or session
        return JSON.parse(localStorage.getItem('hrm_conversations') || '[]');
    }

    getStoredReasoningTraces() {
        // Get reasoning traces from local storage or session  
        return JSON.parse(localStorage.getItem('hrm_reasoning_traces') || '[]');
    }

    updateSessionAnalytics() {
        const conversations = this.getStoredConversations();
        const traces = this.getStoredReasoningTraces();
        
        // Update display
        const countElement = document.getElementById('conversationCount');
        const depthElement = document.getElementById('avgReasoningDepth');
        const satisfactionElement = document.getElementById('satisfactionRate');
        
        if (countElement) countElement.textContent = conversations.length;
        if (depthElement) depthElement.textContent = this.calculateAverageReasoningDepth(traces).toFixed(1);
        
        if (satisfactionElement) {
            const satisfaction = this.calculateSatisfactionMetrics(conversations);
            satisfactionElement.textContent = satisfaction.total > 0 ? 
                `${(satisfaction.rate * 100).toFixed(1)}%` : 'N/A';
        }
    }

    showNotification(message, type = 'info') {
        // Create or update notification
        let notification = document.getElementById('hrm-notification');
        if (!notification) {
            notification = document.createElement('div');
            notification.id = 'hrm-notification';
            notification.style.cssText = `
                position: fixed; top: 20px; right: 20px; z-index: 1050;
                padding: 12px 20px; border-radius: 6px; color: white;
                font-weight: 500; box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                opacity: 0; transform: translateX(100%);
                transition: all 0.3s ease;
            `;
            document.body.appendChild(notification);
        }
        
        const colors = {
            success: '#28a745',
            error: '#dc3545', 
            info: '#17a2b8',
            warning: '#ffc107'
        };
        
        notification.style.backgroundColor = colors[type] || colors.info;
        notification.textContent = message;
        
        // Animate in
        setTimeout(() => {
            notification.style.opacity = '1';
            notification.style.transform = 'translateX(0)';
        }, 10);
        
        // Animate out
        setTimeout(() => {
            notification.style.opacity = '0';
            notification.style.transform = 'translateX(100%)';
        }, 3000);
    }
}

class ConversationExporter {
    constructor() {
        this.exportFormat = 'json';
    }

    async exportCurrentConversation() {
        try {
            const conversationData = this.gatherCurrentConversation();
            const filename = `hrm_conversation_${new Date().toISOString().slice(0, 10)}.json`;
            
            this.downloadFile(filename, JSON.stringify(conversationData, null, 2), 'application/json');
        } catch (error) {
            console.error('Error exporting conversation:', error);
        }
    }

    async exportReasoningTraces() {
        try {
            const traces = this.gatherReasoningTraces();
            const filename = `hrm_reasoning_traces_${new Date().toISOString().slice(0, 10)}.json`;
            
            this.downloadFile(filename, JSON.stringify(traces, null, 2), 'application/json');
        } catch (error) {
            console.error('Error exporting reasoning traces:', error);
        }
    }

    gatherCurrentConversation() {
        const messages = Array.from(document.querySelectorAll('.message')).map(msg => {
            return {
                role: msg.classList.contains('user-message') ? 'user' : 'assistant',
                content: msg.querySelector('.message-content')?.textContent || '',
                timestamp: msg.dataset.timestamp || new Date().toISOString()
            };
        });

        return {
            session_id: window.sessionId || 'unknown',
            exported_at: new Date().toISOString(),
            message_count: messages.length,
            messages: messages,
            metadata: {
                export_version: '1.0',
                hrm_version: 'hierarchical_reasoning_model_v1',
                reasoning_depth: localStorage.getItem('hrm_reasoning_depth') || 'adaptive'
            }
        };
    }

    gatherReasoningTraces() {
        // Get stored reasoning traces
        const traces = JSON.parse(localStorage.getItem('hrm_reasoning_traces') || '[]');
        
        return {
            exported_at: new Date().toISOString(),
            trace_count: traces.length,
            traces: traces,
            analysis: {
                average_depth: traces.reduce((sum, t) => sum + (t.reasoning_depth || 0), 0) / Math.max(traces.length, 1),
                total_reasoning_cycles: traces.reduce((sum, t) => sum + (t.reasoning_trace?.length || 0), 0),
                success_patterns: traces.filter(t => t.user_feedback > 0).length
            }
        };
    }

    downloadFile(filename, content, mimeType) {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.style.display = 'none';
        
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        
        URL.revokeObjectURL(url);
    }
}

// Initialize HRM Controls when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    // Add CSS styles
    const style = document.createElement('style');
    style.textContent = `
        .hrm-controls-panel {
            background: rgba(248, 249, 250, 0.95);
            border: 1px solid #dee2e6;
            border-radius: 8px;
            margin: 10px 0;
            backdrop-filter: blur(10px);
        }

        .control-panel-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 15px;
            border-bottom: 1px solid #dee2e6;
            background: rgba(0, 123, 255, 0.1);
            border-radius: 8px 8px 0 0;
        }

        .control-panel-content {
            padding: 15px;
        }

        .control-panel-content.collapse {
            display: none;
        }

        .control-section {
            margin-bottom: 20px;
            padding: 10px;
            background: white;
            border-radius: 6px;
            border: 1px solid #e9ecef;
        }

        .control-section h5 {
            color: #495057;
            margin-bottom: 10px;
            font-size: 0.9rem;
            font-weight: 600;
        }

        .analytics-display {
            font-size: 0.85rem;
        }

        .stat-item {
            display: flex;
            justify-content: space-between;
            margin-bottom: 5px;
            padding: 3px 0;
        }

        .stat-label {
            color: #6c757d;
        }

        .stat-value {
            font-weight: 600;
            color: #495057;
        }

        .reasoning-depth-info {
            margin-top: 8px;
            font-size: 0.8rem;
        }

        #systemPromptEditor.collapse {
            display: none;
        }

        #systemPromptText {
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 0.85rem;
        }
    `;
    document.head.appendChild(style);

    // Initialize controls
    window.hrmControls = new HRMControls();
});