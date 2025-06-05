// Chat Application JavaScript
class ChatApp {
    constructor() {
        this.sessionId = null;
        this.isRecording = false;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.recognition = null;
        
        this.initializeElements();
        this.initializeEventListeners();
        this.initializeSpeechRecognition();
        this.setupKeyboardShortcuts();
        
        console.log('Chat application initialized');
    }
    
    initializeElements() {
        // DOM elements
        this.messageInput = document.getElementById('messageInput');
        this.sendBtn = document.getElementById('sendBtn');
        this.voiceBtn = document.getElementById('voiceBtn');
        this.chatMessages = document.getElementById('chatMessages');
        this.clearChatBtn = document.getElementById('clearChat');
        this.typingIndicator = document.getElementById('typingIndicator');
        this.loadingOverlay = document.getElementById('loadingOverlay');
        this.errorToast = document.getElementById('errorToast');
        this.errorMessage = document.getElementById('errorMessage');
        this.charCount = document.getElementById('charCount');
        this.voiceStatus = document.getElementById('voiceStatus');
        
        // Validate required elements
        const requiredElements = [
            'messageInput', 'sendBtn', 'voiceBtn', 'chatMessages', 
            'clearChatBtn', 'typingIndicator', 'loadingOverlay'
        ];
        
        for (const elementName of requiredElements) {
            if (!this[elementName]) {
                console.error(`Required element not found: ${elementName}`);
            }
        }
    }
    
    initializeEventListeners() {
        // Send button click
        this.sendBtn?.addEventListener('click', () => this.handleSendMessage());
        
        // Enter key press
        this.messageInput?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.handleSendMessage();
            }
        });
        
        // Voice button click
        this.voiceBtn?.addEventListener('click', () => this.toggleVoiceRecording());
        
        // Clear chat button
        this.clearChatBtn?.addEventListener('click', () => this.clearChat());
        
        // Input character count
        this.messageInput?.addEventListener('input', () => this.updateCharCount());
        
        // Auto-resize input
        this.messageInput?.addEventListener('input', () => this.autoResizeInput());
        
        // Focus input on page load
        window.addEventListener('load', () => {
            setTimeout(() => this.messageInput?.focus(), 100);
        });
    }
    
    initializeSpeechRecognition() {
        // Speech recognition removed for simplified text-only interface
        console.log('Text-only chat interface initialized');
    }
    
    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + Enter to send message
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                this.handleSendMessage();
            }
            
            // Escape to stop voice recording
            if (e.key === 'Escape' && this.isRecording) {
                this.stopVoiceRecording();
            }
            
            // Ctrl/Cmd + L to clear chat
            if ((e.ctrlKey || e.metaKey) && e.key === 'l') {
                e.preventDefault();
                this.clearChat();
            }
        });
    }
    
    async handleSendMessage() {
        const message = this.messageInput?.value?.trim();
        
        if (!message) {
            this.showError('Please enter a message');
            return;
        }
        
        if (message.length > 500) {
            this.showError('Message is too long (max 500 characters)');
            return;
        }
        
        try {
            // Clear input and show user message immediately
            this.messageInput.value = '';
            this.updateCharCount();
            this.addMessage(message, 'user');
            
            // Show typing indicator
            this.showTypingIndicator();
            
            // Send message to backend
            const response = await this.sendMessageToBackend(message);
            
            // Hide typing indicator
            this.hideTypingIndicator();
            
            if (response && response.response) {
                this.addMessage(response.response, 'bot');
                this.sessionId = response.session_id;
                
                // Log analysis results for debugging
                if (response.intent || response.sentiment) {
                    console.log('Message analysis:', {
                        intent: response.intent,
                        sentiment: response.sentiment,
                        offered_price: response.offered_price
                    });
                }
            } else {
                throw new Error('Invalid response from server');
            }
            
        } catch (error) {
            console.error('Error sending message:', error);
            this.hideTypingIndicator();
            this.showError('Failed to send message. Please try again.');
        }
        
        // Focus back to input
        this.messageInput?.focus();
    }
    
    async sendMessageToBackend(message) {
        const payload = {
            message: message,
            session_id: this.sessionId
        };
        
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || `HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    }
    
    toggleVoiceRecording() {
        if (this.isRecording) {
            this.stopVoiceRecording();
        } else {
            this.startVoiceRecording();
        }
    }
    
    startVoiceRecording() {
        if (!this.recognition) {
            this.showError('Speech recognition is not available in your browser');
            return;
        }
        
        try {
            this.isRecording = true;
            this.voiceBtn?.classList.add('recording');
            this.setVoiceStatus('Starting...', 'processing');
            
            // Start speech recognition
            this.recognition.start();
            
        } catch (error) {
            console.error('Error starting voice recording:', error);
            this.handleVoiceError('Failed to start voice recording');
        }
    }
    
    stopVoiceRecording() {
        if (!this.isRecording) return;
        
        this.isRecording = false;
        this.voiceBtn?.classList.remove('recording');
        this.setVoiceStatus('', '');
        
        try {
            if (this.recognition) {
                this.recognition.stop();
            }
        } catch (error) {
            console.error('Error stopping voice recording:', error);
        }
    }
    
    handleVoiceError(errorMessage) {
        console.error('Voice recording error:', errorMessage);
        this.stopVoiceRecording();
        this.showError(errorMessage);
    }
    
    setVoiceStatus(text, className = '') {
        if (this.voiceStatus) {
            this.voiceStatus.textContent = text;
            this.voiceStatus.className = `voice-status ${className}`;
        }
    }
    
    disableVoiceInput() {
        if (this.voiceBtn) {
            this.voiceBtn.disabled = true;
            this.voiceBtn.title = 'Voice input not supported in this browser';
            this.voiceBtn.style.opacity = '0.5';
        }
    }
    
    addMessage(text, sender, isVoice = false) {
        if (!this.chatMessages || !text?.trim()) return;
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        
        const avatar = document.createElement('div');
        avatar.className = 'bot-avatar';
        avatar.innerHTML = sender === 'bot' 
            ? '<i class="fas fa-handshake"></i>' 
            : '<i class="fas fa-user"></i>';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.textContent = text;
        
        if (isVoice && sender === 'user') {
            const metaDiv = document.createElement('div');
            metaDiv.className = 'message-meta';
            metaDiv.innerHTML = '<i class="fas fa-microphone voice-indicator"></i> Voice message';
            contentDiv.appendChild(metaDiv);
        }
        
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(contentDiv);
        
        // Add message with animation
        messageDiv.style.opacity = '0';
        messageDiv.style.transform = 'translateY(20px)';
        this.chatMessages.appendChild(messageDiv);
        
        // Animate in
        requestAnimationFrame(() => {
            messageDiv.style.transition = 'all 0.3s ease-out';
            messageDiv.style.opacity = '1';
            messageDiv.style.transform = 'translateY(0)';
        });
        
        // Scroll to bottom
        this.scrollToBottom();
    }
    
    showTypingIndicator() {
        if (this.typingIndicator) {
            this.typingIndicator.style.display = 'flex';
            this.scrollToBottom();
        }
    }
    
    hideTypingIndicator() {
        if (this.typingIndicator) {
            this.typingIndicator.style.display = 'none';
        }
    }
    
    scrollToBottom() {
        if (this.chatMessages) {
            setTimeout(() => {
                this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
            }, 100);
        }
    }
    
    updateCharCount() {
        if (this.messageInput && this.charCount) {
            const length = this.messageInput.value.length;
            this.charCount.textContent = `${length}/500`;
            
            if (length > 450) {
                this.charCount.style.color = 'hsl(var(--red-medium))';
            } else if (length > 400) {
                this.charCount.style.color = 'hsl(var(--orange-medium))';
            } else {
                this.charCount.style.color = 'hsl(var(--gray-400))';
            }
        }
    }
    
    autoResizeInput() {
        if (this.messageInput) {
            this.messageInput.style.height = 'auto';
            this.messageInput.style.height = this.messageInput.scrollHeight + 'px';
        }
    }
    
    clearChat() {
        if (!confirm('Are you sure you want to clear the chat history?')) {
            return;
        }
        
        // Clear session
        this.sessionId = null;
        
        // Remove all messages except welcome message
        const messages = this.chatMessages?.querySelectorAll('.message:not(.welcome-message)');
        messages?.forEach(message => {
            message.style.transition = 'all 0.3s ease-out';
            message.style.opacity = '0';
            message.style.transform = 'translateY(-20px)';
            setTimeout(() => message.remove(), 300);
        });
        
        // Clear input
        if (this.messageInput) {
            this.messageInput.value = '';
            this.updateCharCount();
        }
        
        console.log('Chat cleared');
    }
    
    showError(message) {
        if (this.errorMessage && this.errorToast) {
            this.errorMessage.textContent = message;
            this.errorToast.style.display = 'block';
            
            // Auto-hide after 5 seconds
            setTimeout(() => this.hideErrorToast(), 5000);
        } else {
            // Fallback to alert if toast elements not found
            alert(message);
        }
    }
    
    hideErrorToast() {
        if (this.errorToast) {
            this.errorToast.style.display = 'none';
        }
    }
    
    showLoading() {
        if (this.loadingOverlay) {
            this.loadingOverlay.style.display = 'flex';
        }
    }
    
    hideLoading() {
        if (this.loadingOverlay) {
            this.loadingOverlay.style.display = 'none';
        }
    }
}

// Quick message function for welcome screen buttons
function sendQuickMessage(message) {
    if (window.chatApp && window.chatApp.messageInput) {
        window.chatApp.messageInput.value = message;
        window.chatApp.handleSendMessage();
    }
}

// Global error handler
window.addEventListener('error', (event) => {
    console.error('Global error:', event.error);
    if (window.chatApp) {
        window.chatApp.showError('An unexpected error occurred');
    }
});

// Global function to hide error toast (for close button)
function hideErrorToast() {
    if (window.chatApp) {
        window.chatApp.hideErrorToast();
    }
}

// Initialize chat app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    try {
        window.chatApp = new ChatApp();
        console.log('Chat application ready');
    } catch (error) {
        console.error('Failed to initialize chat application:', error);
        alert('Failed to initialize chat application. Please refresh the page.');
    }
});

// Service Worker registration for offline support (optional)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        // Note: Service worker file would need to be created separately
        // navigator.serviceWorker.register('/sw.js')
        //     .then(registration => console.log('SW registered'))
        //     .catch(error => console.log('SW registration failed'));
    });
}
