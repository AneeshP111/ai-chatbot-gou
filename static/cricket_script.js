// ==========================================
// THEME TOGGLE & PERSISTENCE
// ==========================================
function toggleDarkMode() {
    const body = document.body;
    const themeButton = document.getElementById('theme-toggle');
    const icon = themeButton.querySelector('i');

    if (body.classList.contains('light-theme')) {
        body.classList.remove('light-theme');
        body.classList.add('dark-theme');
        icon.className = 'fas fa-sun';
        localStorage.setItem('cricket-theme', 'dark');
    } else {
        body.classList.remove('dark-theme');
        body.classList.add('light-theme');
        icon.className = 'fas fa-moon';
        localStorage.setItem('cricket-theme', 'light');
    }
}

// Load theme on startup
window.addEventListener('DOMContentLoaded', () => {
    const savedTheme = localStorage.getItem('cricket-theme');
    const body = document.body;
    const icon = document.querySelector('#theme-toggle i');

    if (savedTheme === 'dark') {
        body.classList.remove('light-theme');
        body.classList.add('dark-theme');
        if (icon) icon.className = 'fas fa-sun';
    } else {
        body.classList.remove('dark-theme');
        body.classList.add('light-theme');
        if (icon) icon.className = 'fas fa-moon';
    }
});

// ==========================================
// MESSAGE RENDERING & NAVIGATION
// ==========================================
function appendMessage(message, sender) {
    const chatBox = document.getElementById('chat-box');
    const messageEl = document.createElement('div');
    messageEl.classList.add('message', sender);

    // Format simple newlines as paragraphs/breaks for better readability
    if (sender === 'bot') {
        // Convert any backticks or code blocks if necessary, but at least parse linebreaks
        const formattedText = message
            .replace(/\n/g, '<br>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>'); // simple bold conversion
        messageEl.innerHTML = formattedText;
    } else {
        messageEl.textContent = message;
    }

    chatBox.appendChild(messageEl);
    chatBox.scrollTop = chatBox.scrollHeight;
}

// ==========================================
// TYPING LOADING STATUS INDICATION
// ==========================================
function showTyping() {
    const chatBox = document.getElementById('chat-box');
    const typingEl = document.createElement('div');
    typingEl.classList.add('message', 'bot');
    typingEl.id = 'typing';
    typingEl.innerHTML = `
        <span class="typing-dot">•</span>
        <span class="typing-dot">•</span>
        <span class="typing-dot">•</span>
        <span style="margin-left: 8px; font-style: italic; font-size: 0.85rem; color: var(--text-muted);">CreaseAI is analyzing...</span>
    `;
    
    // Add dot bouncing style dynamically if not declared
    if (!document.getElementById('typing-dot-style')) {
        const style = document.createElement('style');
        style.id = 'typing-dot-style';
        style.innerHTML = `
            .typing-dot {
                animation: bounce 1.4s infinite both;
                font-size: 1.4rem;
                display: inline-block;
                color: var(--field-green);
                line-height: 1;
            }
            .typing-dot:nth-child(2) { animation-delay: .2s; }
            .typing-dot:nth-child(3) { animation-delay: .4s; }
            @keyframes bounce {
                0%, 80%, 100% { transform: translateY(0); }
                40% { transform: translateY(-6px); }
            }
        `;
        document.head.appendChild(style);
    }

    chatBox.appendChild(typingEl);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function removeTyping() {
    const typingEl = document.getElementById('typing');
    if (typingEl) {
        typingEl.remove();
    }
}

// ==========================================
// API TRANSACTION
// ==========================================
function sendMessage() {
    const input = document.getElementById('msg');
    const message = input.value.trim();

    if (!message) return;

    // Output user input immediately
    appendMessage(message, 'user');
    input.value = '';

    // Trigger loader
    showTyping();

    fetch('/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ message })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('API failure');
        }
        return response.json();
    })
    .then(data => {
        removeTyping();
        const responseText = data.response || "I didn't receive a response. Try asking again!";
        appendMessage(responseText, 'bot');
    })
    .catch(err => {
        removeTyping();
        appendMessage("Network error: Unable to connect to CreaseAI. Please check your internet connection or .env key.", "bot");
        console.error(err);
    });
}

// Quick reply click handler
function quick(text) {
    const input = document.getElementById('msg');
    input.value = text;
    sendMessage();
}
