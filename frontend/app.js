/**
 * Japanese Learning Chatbot - WebSocket Client
 *
 * This file demonstrates key WebSocket concepts:
 * 1. Connection lifecycle (open, close, error)
 * 2. Bidirectional communication
 * 3. Handling streaming data
 * 4. Reconnection logic
 */

// ============================================
// Configuration
// ============================================

const WS_URL = 'ws://localhost:8000/ws';
const RECONNECT_DELAY = 3000; // 3 seconds

// ============================================
// DOM Elements
// ============================================

const chatContainer = document.getElementById('chat-container');
const presetsContainer = document.getElementById('presets-container');
const inputForm = document.getElementById('input-form');
const messageInput = document.getElementById('message-input');
const sendButton = document.getElementById('send-button');
const statusElement = document.getElementById('status');

// ============================================
// State
// ============================================

let ws = null;                    // WebSocket instance
let currentAssistantMessage = null; // Current streaming message element
let isStreaming = false;          // Are we currently receiving a stream?

// ============================================
// WebSocket Connection Management
// ============================================

/**
 * Initialize WebSocket connection.
 *
 * WebSocket Lifecycle:
 * 1. new WebSocket(url) - Creates connection (state: CONNECTING)
 * 2. onopen fires - Connection established (state: OPEN)
 * 3. onmessage fires - When server sends data
 * 4. onclose fires - Connection closed (state: CLOSED)
 * 5. onerror fires - On any error
 */
function connect() {
    updateStatus('connecting', 'Connecting...');

    // Create new WebSocket connection
    ws = new WebSocket(WS_URL);

    /**
     * Connection opened successfully.
     * The WebSocket is now ready to send/receive data.
     */
    ws.onopen = () => {
        console.log('WebSocket connected');
        updateStatus('connected', 'Connected');
        sendButton.disabled = false;
    };

    /**
     * Message received from server.
     * This is the core of WebSocket - receiving data in real-time.
     *
     * Our protocol defines message types:
     * - stream: A chunk of the AI response
     * - done: Streaming complete
     * - presets: Follow-up question suggestions
     * - error: Something went wrong
     */
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log('Received:', data);

        switch (data.type) {
            case 'stream':
                handleStreamChunk(data.content);
                break;
            case 'done':
                handleStreamDone();
                break;
            case 'presets':
                displayPresets(data.queries);
                break;
            case 'error':
                handleError(data.message);
                break;
        }
    };

    /**
     * Connection closed.
     * This can happen due to:
     * - Server shutdown
     * - Network issues
     * - Explicit close() call
     *
     * We implement auto-reconnect for better UX.
     */
    ws.onclose = (event) => {
        console.log('WebSocket closed:', event.code, event.reason);
        updateStatus('disconnected', 'Disconnected');
        sendButton.disabled = true;

        // Auto-reconnect after delay
        setTimeout(connect, RECONNECT_DELAY);
    };

    /**
     * Error occurred.
     * Usually followed by onclose event.
     */
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateStatus('disconnected', 'Error');
    };
}

/**
 * Send a message to the server.
 *
 * WebSocket.send() can take:
 * - String (text)
 * - Blob (binary)
 * - ArrayBuffer (binary)
 *
 * We use JSON for structured messages.
 */
function sendMessage(content) {
    if (ws?.readyState !== WebSocket.OPEN) {
        console.error('WebSocket not connected');
        return;
    }

    // Send JSON message to server
    const message = {
        type: 'message',
        content: content
    };

    ws.send(JSON.stringify(message));
    console.log('Sent:', message);
}

// ============================================
// Message Handling
// ============================================

/**
 * Handle incoming stream chunk.
 * This creates the "typing" effect by appending text as it arrives.
 */
function handleStreamChunk(content) {
    if (!isStreaming) {
        // First chunk - create message element
        isStreaming = true;
        currentAssistantMessage = createMessageElement('assistant', '');
        currentAssistantMessage.classList.add('streaming');
        chatContainer.appendChild(currentAssistantMessage);
        clearWelcomeMessage();
    }

    // Append chunk to current message
    currentAssistantMessage.textContent += content;

    // Auto-scroll to bottom
    scrollToBottom();
}

/**
 * Handle stream completion.
 * Remove streaming indicator and prepare for next message.
 */
function handleStreamDone() {
    if (currentAssistantMessage) {
        currentAssistantMessage.classList.remove('streaming');
    }
    isStreaming = false;
    currentAssistantMessage = null;
    sendButton.disabled = false;
    messageInput.disabled = false;
}

/**
 * Display preset follow-up questions as clickable buttons.
 */
function displayPresets(queries) {
    presetsContainer.innerHTML = '';

    queries.forEach(query => {
        const button = document.createElement('button');
        button.className = 'preset-button';
        button.textContent = query;
        button.onclick = () => {
            messageInput.value = query;
            inputForm.dispatchEvent(new Event('submit'));
        };
        presetsContainer.appendChild(button);
    });
}

/**
 * Handle error message from server.
 */
function handleError(message) {
    const errorElement = createMessageElement('assistant error', message);
    chatContainer.appendChild(errorElement);
    scrollToBottom();
    handleStreamDone();
}

// ============================================
// UI Helpers
// ============================================

/**
 * Create a message element.
 */
function createMessageElement(className, content) {
    const div = document.createElement('div');
    div.className = `message ${className}`;
    div.textContent = content;
    return div;
}

/**
 * Update connection status display.
 */
function updateStatus(state, text) {
    statusElement.className = `status ${state}`;
    statusElement.querySelector('.status-text').textContent = text;
}

/**
 * Scroll chat to bottom.
 */
function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

/**
 * Remove welcome message if present.
 */
function clearWelcomeMessage() {
    const welcome = chatContainer.querySelector('.welcome-message');
    if (welcome) {
        welcome.remove();
    }
}

// ============================================
// Event Handlers
// ============================================

inputForm.addEventListener('submit', (e) => {
    e.preventDefault();

    const content = messageInput.value.trim();
    if (!content) return;

    // Add user message to chat
    const userMessage = createMessageElement('user', content);
    chatContainer.appendChild(userMessage);
    clearWelcomeMessage();
    scrollToBottom();

    // Clear input and presets
    messageInput.value = '';
    presetsContainer.innerHTML = '';

    // Disable input while streaming
    sendButton.disabled = true;
    messageInput.disabled = true;

    // Send to server
    sendMessage(content);
});

// Allow Enter to submit (Shift+Enter for newline would need textarea)
messageInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        inputForm.dispatchEvent(new Event('submit'));
    }
});

// ============================================
// Initialize
// ============================================

// Start WebSocket connection when page loads
connect();
