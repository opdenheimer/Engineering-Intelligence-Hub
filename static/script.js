document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chatForm');
    const userInput = document.getElementById('userInput');
    const chatHistory = document.getElementById('chatHistory');
    const sendBtn = document.getElementById('sendBtn');

    // Handle suggestion chips
    document.querySelectorAll('.chip').forEach(chip => {
        chip.addEventListener('click', () => {
            userInput.value = chip.textContent;
            userInput.focus();
            // Optionally auto-submit: chatForm.dispatchEvent(new Event('submit'));
        });
    });

    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const query = userInput.value.trim();
        if (!query) return;

        // 1. Add user message to UI
        appendMessage('user', query);
        userInput.value = '';
        
        // Disable input while waiting
        userInput.disabled = true;
        sendBtn.disabled = true;

        // 2. Add loading indicator
        const loadingId = appendLoadingIndicator();

        try {
            // 3. Send to backend API
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ query })
            });

            if (!response.ok) {
                throw new Error('Network response was not ok');
            }

            const data = await response.json();
            
            // 4. Remove loading indicator and add system response
            removeLoadingIndicator(loadingId);
            appendMessage('system', data.answer, data.sources);
            
        } catch (error) {
            console.error('Error fetching chat response:', error);
            removeLoadingIndicator(loadingId);
            appendMessage('system', 'Sorry, I encountered an error connecting to the backend. Is the FastAPI server running?');
        } finally {
            // Re-enable input
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
            feather.replace(); // Re-initialize icons for new messages
        }
    });

    function appendMessage(role, text, sources = []) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}-message`;
        
        const avatarIcon = role === 'user' ? 'user' : 'cpu';
        
        let sourcesHtml = '';
        if (sources && sources.length > 0) {
            sourcesHtml = '<div style="margin-top: 12px; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 8px;">' + 
                '<span style="font-size: 0.8rem; color: var(--text-muted);">Sources:</span>' +
                sources.map(src => `<a href="#" class="citation"><i data-feather="file-text" style="width: 12px; height: 12px;"></i> ${src}</a>`).join('') +
                '</div>';
        }

        // Extremely simple markdown parsing for code blocks and paragraphs (for demo purposes)
        const formattedText = text.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
                                  .split('\n')
                                  .filter(line => line.trim() !== '' && !line.startsWith('```'))
                                  .map(line => `<p>${line}</p>`)
                                  .join('');
        
        messageDiv.innerHTML = `
            <div class="message-avatar">
                <i data-feather="${avatarIcon}"></i>
            </div>
            <div class="message-content">
                ${formattedText}
                ${sourcesHtml}
            </div>
        `;
        
        chatHistory.appendChild(messageDiv);
        scrollToBottom();
    }

    function appendLoadingIndicator() {
        const id = 'loading-' + Date.now();
        const messageDiv = document.createElement('div');
        messageDiv.className = `message system-message`;
        messageDiv.id = id;
        
        messageDiv.innerHTML = `
            <div class="message-avatar">
                <i data-feather="cpu"></i>
            </div>
            <div class="message-content" style="display: flex; align-items: center;">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        `;
        
        chatHistory.appendChild(messageDiv);
        scrollToBottom();
        feather.replace();
        return id;
    }

    function removeLoadingIndicator(id) {
        const el = document.getElementById(id);
        if (el) {
            el.remove();
        }
    }

    function scrollToBottom() {
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    // Modal and Upload Logic
    const uploadModal = document.getElementById('uploadModal');
    const closeModalBtn = document.getElementById('closeModalBtn');
    const dataSourcesBtn = document.querySelector('.nav-item:nth-child(2)'); // Quick way to grab "Data Sources" link
    const uploadForm = document.getElementById('uploadForm');
    const uploadStatus = document.getElementById('uploadStatus');
    const fileInput = document.getElementById('fileInput');

    dataSourcesBtn.addEventListener('click', (e) => {
        e.preventDefault();
        uploadModal.style.display = 'flex';
    });

    closeModalBtn.addEventListener('click', () => {
        uploadModal.style.display = 'none';
        uploadStatus.textContent = '';
        uploadStatus.className = 'upload-status';
        uploadForm.reset();
    });

    // Close on overlay click
    uploadModal.addEventListener('click', (e) => {
        if (e.target === uploadModal) {
            closeModalBtn.click();
        }
    });

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const file = fileInput.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);

        const uploadBtn = document.getElementById('uploadBtn');
        uploadBtn.disabled = true;
        uploadBtn.textContent = 'Uploading...';
        uploadStatus.textContent = '';
        uploadStatus.className = 'upload-status';

        try {
            const response = await fetch('/api/ingest', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok) {
                uploadStatus.textContent = result.message;
                uploadStatus.className = 'upload-status success';
                setTimeout(() => { closeModalBtn.click(); }, 3000); // Auto close after success
            } else {
                throw new Error(result.detail || 'Upload failed');
            }
        } catch (error) {
            uploadStatus.textContent = error.message;
            uploadStatus.className = 'upload-status error';
        } finally {
            uploadBtn.disabled = false;
            uploadBtn.textContent = 'Upload to Database';
        }
    });

});
