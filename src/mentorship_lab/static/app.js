/**
 * APEX COMMERCE AI - Interactive Frontend Controller
 * Manages conversation turns, state synchronization, payment links, and redirect auto-verification.
 */

class CommerceChatApp {
    constructor() {
        this.sessionIdInput = document.getElementById('sessionIdInput');
        this.chatMessages = document.getElementById('chatMessages');
        this.messageInput = document.getElementById('messageInput');
        this.chatForm = document.getElementById('chatForm');
        this.sendBtn = document.getElementById('sendBtn');
        this.typingIndicator = document.getElementById('typingIndicator');
        this.typingStatus = document.getElementById('typingStatus');
        this.resetSessionBtn = document.getElementById('resetSessionBtn');
        this.copySessionBtn = document.getElementById('copySessionBtn');
        this.refreshStateBtn = document.getElementById('refreshStateBtn');

        // Mobile drawer controls
        this.toggleSidebarBtn = document.getElementById('toggleSidebarBtn');
        this.closeSidebarBtn = document.getElementById('closeSidebarBtn');
        this.sidebarOverlay = document.getElementById('sidebarOverlay');
        this.sidebar = document.getElementById('appSidebar') || document.querySelector('.sidebar');
        this.mobileSessionInput = document.getElementById('mobileSessionInput');
        this.mobileCopySessionBtn = document.getElementById('mobileCopySessionBtn');

        // State metrics
        this.metricSteps = document.getElementById('metricSteps');
        this.metricCart = document.getElementById('metricCart');
        this.metricOrder = document.getElementById('metricOrder');
        this.metricLastTool = document.getElementById('metricLastTool');
        this.metricTxRef = document.getElementById('metricTxRef');

        // Redirect Banner
        this.redirectBanner = document.getElementById('redirectBanner');
        this.bannerTxRef = document.getElementById('bannerTxRef');
        this.autoVerifyBtn = document.getElementById('autoVerifyBtn');
        this.dismissBannerBtn = document.getElementById('dismissBannerBtn');

        this.isProcessing = false;
        this.chatHistory = [];

        this.init();
    }

    init() {
        this.initUniqueSession();
        this.bindEvents();
        this.loadChatHistory();
        this.checkUrlParams();
        this.loadSavedOrder();
        this.fetchSessionState();
    }

    renderEmptyState() {
        this.chatMessages.innerHTML = `
            <div class="empty-state" id="chatEmptyState">
                <div class="empty-state-icon">🛍️</div>
                <h2 class="empty-state-title">Where would you like to start?</h2>
                <p class="empty-state-desc">Ask what we sell, browse phones, headsets & accessories, or track orders.</p>
            </div>
        `;
    }

    initUniqueSession() {
        const urlParams = new URLSearchParams(window.location.search);
        const urlSession = urlParams.get('session_id');

        let savedSession = urlSession || localStorage.getItem('apex_commerce_session');
        if (!savedSession) {
            savedSession = 'sess_' + Math.random().toString(36).substring(2, 9);
        }
        this.setSessionValue(savedSession);

        if (this.sessionIdInput) {
            this.sessionIdInput.addEventListener('change', () => {
                const val = this.sessionIdInput.value.trim();
                if (val) {
                    this.setSessionValue(val);
                    this.loadChatHistory();
                    this.fetchSessionState();
                }
            });
        }

        if (this.mobileSessionInput) {
            this.mobileSessionInput.addEventListener('change', () => {
                const val = this.mobileSessionInput.value.trim();
                if (val) {
                    this.setSessionValue(val);
                    this.loadChatHistory();
                    this.fetchSessionState();
                }
            });
        }
    }

    loadChatHistory() {
        let saved = null;
        try {
            saved = localStorage.getItem('apex_commerce_chat_' + this.sessionId);
            if (!saved) {
                // If coming back from Flutterwave redirect, check last active session
                const lastSession = localStorage.getItem('apex_commerce_last_active_session');
                if (lastSession && lastSession !== this.sessionId) {
                    const fallback = localStorage.getItem('apex_commerce_chat_' + lastSession);
                    if (fallback) {
                        saved = fallback;
                        localStorage.setItem('apex_commerce_chat_' + this.sessionId, fallback);
                    }
                }
            }
        } catch (_) {}

        if (saved) {
            try {
                this.chatHistory = JSON.parse(saved) || [];
                if (this.chatHistory.length > 0) {
                    this.chatMessages.innerHTML = '';
                    this.chatHistory.forEach(msg => {
                        this.renderMessage(msg.role, msg.content, msg.toolCalls || [], false);
                    });
                    this.scrollToBottom();
                    return;
                }
            } catch (e) {
                console.error('Failed to parse chat history', e);
            }
        }
        this.chatHistory = [];
        this.renderEmptyState();
    }

    setSessionValue(val) {
        localStorage.setItem('apex_commerce_session', val);
        if (this.sessionIdInput) this.sessionIdInput.value = val;
        if (this.mobileSessionInput) this.mobileSessionInput.value = val;
    }

    get sessionId() {
        return (this.sessionIdInput && this.sessionIdInput.value.trim()) || 'demo-session';
    }

    toggleMobileSidebar() {
        if (!this.sidebar) return;
        const isOpen = this.sidebar.classList.contains('mobile-open');
        if (isOpen) {
            this.closeMobileSidebar();
        } else {
            this.openMobileSidebar();
        }
    }

    openMobileSidebar() {
        if (!this.sidebar) return;
        this.sidebar.classList.add('mobile-open');
        if (this.sidebarOverlay) this.sidebarOverlay.classList.remove('hidden');
        document.body.classList.add('drawer-open');
    }

    closeMobileSidebar() {
        if (!this.sidebar) return;
        this.sidebar.classList.remove('mobile-open');
        if (this.sidebarOverlay) this.sidebarOverlay.classList.add('hidden');
        document.body.classList.remove('drawer-open');
    }

    bindEvents() {
        // Mobile sidebar drawer triggers
        if (this.toggleSidebarBtn) {
            this.toggleSidebarBtn.addEventListener('click', () => this.toggleMobileSidebar());
        }
        if (this.closeSidebarBtn) {
            this.closeSidebarBtn.addEventListener('click', () => this.closeMobileSidebar());
        }
        if (this.sidebarOverlay) {
            this.sidebarOverlay.addEventListener('click', () => this.closeMobileSidebar());
        }

        // Send on form submit or Enter
        this.chatForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleSend();
        });

        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.handleSend();
            }
        });

        // Auto resize textarea
        this.messageInput.addEventListener('input', () => {
            this.messageInput.style.height = 'auto';
            this.messageInput.style.height = Math.min(this.messageInput.scrollHeight, 120) + 'px';
        });

        // Quick prompt chips
        document.querySelectorAll('.prompt-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                const prompt = chip.getAttribute('data-prompt');
                if (prompt) {
                    this.closeMobileSidebar();
                    this.messageInput.value = prompt;
                    if (window.innerWidth > 768) {
                        this.messageInput.focus();
                    }
                    this.handleSend();
                }
            });
        });

        // Reset Session
        this.resetSessionBtn.addEventListener('click', () => this.resetSession());

        // Copy session ID
        const copyHandler = () => {
            navigator.clipboard.writeText(this.sessionId);
            this.showToast('Session ID copied to clipboard');
        };
        this.copySessionBtn.addEventListener('click', copyHandler);
        if (this.mobileCopySessionBtn) {
            this.mobileCopySessionBtn.addEventListener('click', copyHandler);
        }

        // Refresh state
        this.refreshStateBtn.addEventListener('click', () => this.fetchSessionState());

        // Dismiss banner
        if (this.dismissBannerBtn) {
            this.dismissBannerBtn.addEventListener('click', () => {
                this.redirectBanner.classList.add('hidden');
            });
        }
    }

    /**
     * Check if user was redirected from Flutterwave (/chat?tx_ref=...&payment_status=...)
     */
    checkUrlParams() {
        const params = new URLSearchParams(window.location.search);
        const txRef = params.get('tx_ref');
        const session = params.get('session_id');
        const paymentStatus = params.get('payment_status');

        if (session) {
            this.sessionIdInput.value = session;
            localStorage.setItem('apex_commerce_session', session);
        }

        if (txRef) {
            this.redirectBanner.classList.remove('hidden');
            this.bannerTxRef.textContent = txRef;

            this.autoVerifyBtn.onclick = () => {
                this.redirectBanner.classList.add('hidden');
                this.sendMessage(`Verify payment for transaction reference ${txRef}`);
            };

            // Auto prompt after slight delay for smooth UX
            setTimeout(() => {
                this.showToast(`Returned from Flutterwave (${paymentStatus || 'Payment Done'})`);
                this.sendMessage(`I completed my payment. Please verify tx_ref ${txRef} and confirm my order.`);
            }, 600);

            // Clean URL without reloading
            window.history.replaceState({}, document.title, window.location.pathname);
        }
    }

    async handleSend() {
        const text = this.messageInput.value.trim();
        if (!text || this.isProcessing) return;

        this.messageInput.value = '';
        this.messageInput.style.height = 'auto';
        await this.sendMessage(text);
    }

    async sendMessage(text, reset = false) {
        if (this.isProcessing) return;
        this.isProcessing = true;
        this.sendBtn.disabled = true;

        // Render user message
        this.appendMessage('user', text);

        // Action-aligned contextual typing status indication
        const lower = text.toLowerCase();
        let typingText = 'Agent evaluating commerce tools...';
        const isVerifying = lower.includes('verify') || lower.includes('payment made') || lower.includes('paid') || lower.includes('payment done') || lower.includes('completed payment');
        if (isVerifying) {
            typingText = '⚡ Verifying payment with Flutterwave...';
        } else if (lower.includes('what do you') || lower.includes('what you sell') || lower.includes('what do you sell') || lower.includes('what do you have') || lower.includes('what you have')) {
            typingText = '🛍️ Checking store merchandise...';
        } else if (lower.includes('search') || lower.includes('find') || lower.includes('looking for') || lower.includes('do you have') || lower.includes('phone') || lower.includes('headset') || lower.includes('accessory') || lower.includes('laptop') || lower.includes('product')) {
            typingText = '🔍 Searching product catalog...';
        } else if (lower.includes('buy') || lower.includes('want') || lower.includes('first one') || lower.includes('add') || lower.includes('cart')) {
            typingText = '🛒 Adding product to cart...';
        } else if (lower.includes('checkout') || lower.includes('@')) {
            typingText = '💳 Initiating Flutterwave checkout...';
        }

        this.showTyping(typingText, isVerifying);

        try {
            const response = await fetch('/agent/run', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: text,
                    session_id: this.sessionId,
                    reset: reset
                })
            });

            if (!response.ok) {
                const errData = await response.json().catch(() => ({ detail: 'Server error' }));
                throw new Error(errData.detail || `HTTP ${response.status}`);
            }

            const data = await response.json();
            this.hideTyping();

            // Render assistant message
            this.appendMessage('assistant', data.response, data.tool_calls);

            // Update live state
            this.updateStateMetrics(data);

        } catch (err) {
            this.hideTyping();
            this.appendErrorMessage(`Agent turn failed: ${err.message}`);
        } finally {
            this.isProcessing = false;
            this.sendBtn.disabled = false;
            if (window.innerWidth > 768) {
                this.messageInput.focus();
            }
        }
    }

    appendMessage(role, content, toolCalls = [], save = true) {
        if (save) {
            if (!this.chatHistory) this.chatHistory = [];
            this.chatHistory.push({ role, content, toolCalls });
            try {
                localStorage.setItem('apex_commerce_chat_' + this.sessionId, JSON.stringify(this.chatHistory));
                localStorage.setItem('apex_commerce_last_active_session', this.sessionId);
            } catch (_) {}
        }
        this.renderMessage(role, content, toolCalls, true);
    }

    renderMessage(role, content, toolCalls = [], shouldScroll = true) {
        // Remove empty state or welcome hero if present
        const emptyState = this.chatMessages.querySelector('#chatEmptyState, .empty-state, .welcome-card');
        if (emptyState) {
            emptyState.remove();
        }

        const row = document.createElement('div');
        row.className = `message-row ${role}`;

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.innerHTML = role === 'user' ? '👤' : '🤖';

        const contentWrapper = document.createElement('div');
        contentWrapper.className = 'message-content';

        const bubble = document.createElement('div');
        bubble.className = 'bubble';
        bubble.innerHTML = this.formatMarkdown(content);

        contentWrapper.appendChild(bubble);

        if (role === 'assistant') {
            if (toolCalls && toolCalls.length > 0) {
                const toolsDiv = document.createElement('div');
                toolsDiv.className = 'tool-calls-container';
                toolCalls.forEach(tool => {
                    const chip = document.createElement('span');
                    chip.className = 'tool-chip';
                    chip.innerHTML = `⚙️ ${this.escapeHtml(tool)}`;
                    toolsDiv.appendChild(chip);
                });
                contentWrapper.appendChild(toolsDiv);
            }

            const payInfo = this.extractPaymentInfo(content);
            if (payInfo && payInfo.url) {
                contentWrapper.appendChild(this.createPaymentCard(payInfo));
            }
        }

        row.appendChild(avatar);
        row.appendChild(contentWrapper);

        this.chatMessages.appendChild(row);
        if (shouldScroll) {
            this.scrollToBottom();
        }
    }

    appendErrorMessage(msg) {
        const row = document.createElement('div');
        row.className = 'message-row assistant';
        row.innerHTML = `
            <div class="message-avatar" style="background:#ef4444">⚠️</div>
            <div class="message-content">
                <div class="bubble" style="background: rgba(239,68,68,0.15); border: 1px solid rgba(239,68,68,0.4); color: #fca5a5;">
                    ${this.escapeHtml(msg)}
                </div>
            </div>
        `;
        this.chatMessages.appendChild(row);
        this.scrollToBottom();
    }

    extractPaymentInfo(text) {
        if (!text) return null;
        // Look for URLs containing flutterwave or payment link
        const urlMatch = text.match(/(https?:\/\/[^\s)<>"]+(?:flutterwave|checkout|pay)[^\s)<>"]*)/i);
        // Look for transaction reference TXN-...
        const txMatch = text.match(/TXN-[\w-]+/i);

        let url = urlMatch ? urlMatch[1] : null;
        if (url) {
            url = url.replace(/[.,;:!?\)>]+$/, '');
        }

        if (url || txMatch) {
            return {
                url: url,
                txRef: txMatch ? txMatch[0] : null
            };
        }
        return null;
    }

    createPaymentCard({ url, txRef }) {
        const card = document.createElement('div');
        card.className = 'payment-card';

        const cleanUrl = url ? url.replace(/[.,;:!?\)>]+$/, '') : null;
        let txBadge = txRef ? `<span class="payment-tx-ref">Stored Ref: ${this.escapeHtml(txRef)}</span>` : '';
        let payBtn = cleanUrl ? `
            <a href="${this.escapeHtml(cleanUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-pay btn-sm">
                💳 Pay with Flutterwave Hosted Checkout &rarr;
            </a>
        ` : '';

        card.innerHTML = `
            <div class="payment-card-header">
                <div class="payment-card-badge">
                    <span>💳 Hosted Payment Gateway</span>
                </div>
                ${txBadge}
            </div>
            <p style="font-size: 0.8rem; color: #cbd5e1; margin: 0; line-height: 1.4;">
                Complete your test payment securely via Flutterwave. You will be automatically redirected back to confirm your order, or you can tell the agent <strong>"I have paid"</strong>.
            </p>
            <div class="payment-card-actions">
                ${payBtn}
            </div>
        `;

        return card;
    }

    async resetSession() {
        if (!confirm(`Reset session '${this.sessionId}'? This clears cart and chat state.`)) return;

        try {
            await fetch(`/agent/session/${this.sessionId}`, { method: 'DELETE' });
        } catch (_) {}

        try {
            localStorage.removeItem('apex_commerce_chat_' + this.sessionId);
        } catch (_) {}
        this.chatHistory = [];

        // Generate a new unique session ID on reset
        const newSession = 'sess_' + Math.random().toString(36).substring(2, 9);
        this.setSessionValue(newSession);

        // Clear UI - Restore minimal empty state
        this.renderEmptyState();

        if (this.metricSteps) this.metricSteps.textContent = '0';
        if (this.metricCart) this.metricCart.textContent = '—';
        if (this.metricTxRef) this.metricTxRef.textContent = '—';
        if (this.metricOrder) this.metricOrder.textContent = '—';
        if (this.metricLastTool) this.metricLastTool.textContent = '—';

        localStorage.removeItem('apex_last_order_id');
        const trackChip = document.querySelector('.prompt-chip[data-prompt*="order" i]');
        if (trackChip) {
            trackChip.setAttribute('data-prompt', 'What is the status of my order?');
            const chipSub = trackChip.querySelector('.chip-sub');
            if (chipSub) {
                chipSub.textContent = '"Check order status"';
            }
        }

        this.showToast('Session reset. Chat box is ready.');
    }

    async fetchSessionState() {
        try {
            const res = await fetch(`/agent/session/${this.sessionId}`);
            if (res.ok) {
                const data = await res.json();
                this.updateStateMetrics({
                    step_count: data.step_count || 0,
                    tx_ref: data.tx_ref,
                    state: data
                });

                // Server-side chat restoration fallback if local storage had no history
                if (this.chatHistory.length === 0 && data.messages && Array.isArray(data.messages)) {
                    const restored = [];
                    for (const m of data.messages) {
                        const type = m.type || m.role;
                        const text = m.content || '';
                        if (type === 'human' || type === 'user') {
                            if (text) restored.push({ role: 'user', content: text, toolCalls: [] });
                        } else if (type === 'ai' || type === 'assistant') {
                            const tc = (m.tool_calls || []).map(t => typeof t === 'string' ? t : (t.name || 'tool'));
                            if (text || tc.length > 0) {
                                restored.push({ role: 'assistant', content: text, toolCalls: tc });
                            }
                        }
                    }
                    if (restored.length > 0) {
                        this.chatHistory = restored;
                        try {
                            localStorage.setItem('apex_commerce_chat_' + this.sessionId, JSON.stringify(this.chatHistory));
                        } catch (_) {}
                        this.chatMessages.innerHTML = '';
                        this.chatHistory.forEach(msg => {
                            this.renderMessage(msg.role, msg.content, msg.toolCalls, false);
                        });
                        this.scrollToBottom();
                    }
                }
            }
        } catch (_) {}
    }

    updateStateMetrics(data) {
        if (this.metricSteps && data.step_count !== undefined) {
            this.metricSteps.textContent = data.step_count;
        }

        const state = data.state || {};
        if (state.cart_id) {
            this.metricCart.textContent = state.cart_id;
        }
        if (this.metricTxRef) {
            const tx = state.tx_ref || data.tx_ref;
            this.metricTxRef.textContent = tx ? tx : '—';
        }

        // Save and display confirmed order ID
        const rawOrderId = data.order_id || state.order_id || this.extractOrderId(data.response);
        if (rawOrderId) {
            this.saveOrderId(rawOrderId);
        }

        if (state.last_tool) {
            this.metricLastTool.textContent = state.last_tool;
        } else if (data.tool_calls && data.tool_calls.length) {
            this.metricLastTool.textContent = data.tool_calls[data.tool_calls.length - 1];
        }
    }

    saveOrderId(orderId) {
        if (!orderId) return;
        const cleanId = String(orderId).replace(/^#/, '').trim();
        localStorage.setItem('apex_last_order_id', cleanId);
        if (this.metricOrder) {
            this.metricOrder.textContent = '#' + cleanId;
        }
        // Update Quick Test prompt for Order Tracking with this specific order ID
        const trackChip = document.querySelector('.prompt-chip[data-prompt*="order" i]');
        if (trackChip) {
            trackChip.setAttribute('data-prompt', `What is the status of order #${cleanId}?`);
            const chipSub = trackChip.querySelector('.chip-sub');
            if (chipSub) {
                chipSub.textContent = `"Check order #${cleanId}"`;
            }
        }
    }

    loadSavedOrder() {
        const saved = localStorage.getItem('apex_last_order_id');
        if (saved) {
            this.saveOrderId(saved);
        }
    }

    extractOrderId(text) {
        if (!text) return null;
        const match = text.match(/Order (?:ID:?\s*#?|#)(\d+)/i) || text.match(/\b(ORD-\d{8}-[A-F0-9]+)\b/i);
        return match ? match[1] : null;
    }

    showTyping(text = 'Agent reasoning...', isVerifying = false) {
        this.typingStatus.textContent = text;
        if (isVerifying) {
            this.typingIndicator.classList.add('verifying');
        } else {
            this.typingIndicator.classList.remove('verifying');
        }
        this.typingIndicator.classList.remove('hidden');
        this.scrollToBottom();
    }

    hideTyping() {
        this.typingIndicator.classList.add('hidden');
        this.typingIndicator.classList.remove('verifying');
    }

    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    showToast(message) {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.innerHTML = `<span>✨</span><span>${this.escapeHtml(message)}</span>`;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(10px)';
            toast.style.transition = 'all 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3200);
    }

    formatMarkdown(text) {
        if (!text) return '';
        let cleanText = text;
        if (typeof cleanText === 'string') {
            const trimmed = cleanText.trim();
            if (trimmed.startsWith('[{') && trimmed.includes("'text':")) {
                const matches = [...trimmed.matchAll(/'text':\s*['"]((?:\\.|[^'"])*)['"]/g)];
                if (matches.length > 0) {
                    cleanText = matches.map(m => m[1].replace(/\\n/g, '\n')).join('\n');
                }
            }
        }
        let html = this.escapeHtml(cleanText);

        // Bold **text**
        html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

        // Inline code `code`
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

        // Markdown Links [text](url) - strip trailing dot/punctuation from url inside parens
        html = html.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (match, label, rawUrl) => {
            const cleanUrl = rawUrl.replace(/[.,;:!?\)>]+$/, '');
            return `<a href="${cleanUrl}" target="_blank" rel="noopener noreferrer" class="chat-link">${label}</a>`;
        });

        // Raw URLs - format as clean link and strip trailing punctuation from href
        html = html.replace(/(^|[^">])(https?:\/\/[^\s<]+)/g, (match, prefix, rawUrl) => {
            const cleanUrl = rawUrl.replace(/[.,;:!?\)>]+$/, '');
            const trailingPunc = rawUrl.slice(cleanUrl.length);
            return `${prefix}<a href="${cleanUrl}" target="_blank" rel="noopener noreferrer" class="chat-link">${cleanUrl}</a>${trailingPunc}`;
        });

        // Line breaks
        html = html.replace(/\n\n/g, '</p><p>');
        html = html.replace(/\n/g, '<br>');

        return `<p>${html}</p>`;
    }

    escapeHtml(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }
}

// Instantiate on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    window.chatApp = new CommerceChatApp();
});
