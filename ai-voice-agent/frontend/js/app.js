/**
 * Aura AI Voice Agent - Application Controller
 */

document.addEventListener('DOMContentLoaded', () => {
    // Application State
    const state = {
        currentTab: 'call', // 'call', 'chat', 'dashboard', 'settings'
        callState: 'idle', // 'idle', 'connecting', 'listening', 'thinking', 'speaking'
        currentCallId: null,
        callStartTime: null,
        callTimerInterval: null,
        activeVoice: 'nova',
        activeLanguage: 'auto',
        activeModel: 'gpt-4o',
        isMuted: false,
        chatHistory: [],
        leads: [],
        availableVoices: []
    };

    // DOM Elements
    const navButtons = document.querySelectorAll('.nav-btn');
    const tabViews = document.querySelectorAll('.tab-view');

    // Call View Elements
    const btnStartCall = document.getElementById('btnStartCall');
    const btnEndCall = document.getElementById('btnEndCall');
    const btnMuteCall = document.getElementById('btnMuteCall');
    const btnSendVoiceTurn = document.getElementById('btnSendVoiceTurn');
    const audioOrb = document.getElementById('audioOrb');
    const callStatusLabel = document.getElementById('callStatusLabel');
    const callLiveTranscript = document.getElementById('callLiveTranscript');
    const callDurationText = document.getElementById('callDurationText');
    const visualizerCanvas = document.getElementById('visualizerCanvas');

    // Chat View Elements
    const chatMessagesContainer = document.getElementById('chatMessagesContainer');
    const chatInput = document.getElementById('chatInput');
    const btnSendChat = document.getElementById('btnSendChat');
    const btnChatMic = document.getElementById('btnChatMic');

    // Leads View Elements
    const leadsTableBody = document.getElementById('leadsTableBody');
    const leadSearchInput = document.getElementById('leadSearchInput');
    const btnExportLeads = document.getElementById('btnExportLeads');

    // Dashboard Elements
    const kpiTotalCalls = document.getElementById('kpiTotalCalls');
    const kpiTotalLeads = document.getElementById('kpiTotalLeads');
    const kpiAvgScore = document.getElementById('kpiAvgScore');
    const kpiTalkTime = document.getElementById('kpiTalkTime');

    // Settings Elements
    const voiceCardsContainer = document.getElementById('voiceCardsContainer');
    const selectLanguage = document.getElementById('selectLanguage');
    const selectModel = document.getElementById('selectModel');
    const promptInput = document.getElementById('promptInput');
    const btnSaveSettings = document.getElementById('btnSaveSettings');

    // =========================================================================
    // 1. INITIALIZATION & ROUTING
    // =========================================================================
    async function init() {
        setupNavigation();
        await loadSettings();
        await loadLeads();
        setupCallHandlers();
        setupChatHandlers();
        setupCRMHandlers();
    }

    function setupNavigation() {
        navButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const targetTab = btn.dataset.tab;
                switchTab(targetTab);
            });
        });
    }

    function switchTab(tabId) {
        state.currentTab = tabId;
        navButtons.forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
        tabViews.forEach(v => v.classList.toggle('active', v.id === `view-${tabId}`));

        if (tabId === 'dashboard') {
            refreshDashboardMetrics();
        } else if (tabId === 'leads') {
            renderLeadsTable();
        }
    }

    // =========================================================================
    // 2. LIVE VOICE CALL LOGIC (ChatGPT Voice / Phone Style)
    // =========================================================================
    function setupCallHandlers() {
        btnStartCall.addEventListener('click', startLiveCall);
        btnEndCall.addEventListener('click', endLiveCall);
        btnMuteCall.addEventListener('click', toggleMute);
        btnSendVoiceTurn.addEventListener('click', processVoiceTurn);
    }

    async function startLiveCall() {
        setCallStatus('connecting', 'Dialing & Connecting to Aura...');
        btnStartCall.style.display = 'none';
        btnEndCall.style.display = 'flex';
        btnSendVoiceTurn.style.display = 'flex';
        btnMuteCall.style.display = 'flex';

        state.currentCallId = 'call_' + Date.now();
        state.callStartTime = Date.now();
        startCallTimer();

        // Initial Greeting
        setTimeout(async () => {
            setCallStatus('speaking', 'Aura is speaking...');
            const greeting = "Hello! I am Aura";
            callLiveTranscript.textContent = `Aura: "${greeting}"`;

            await window.audioEngine.playAudioBase64(null, greeting, state.activeVoice, () => {
                // When greeting ends, start listening to user
                beginListeningTurn();
            });
        }, 1200);
    }

    async function beginListeningTurn() {
        if (state.callState === 'idle') return;
        setCallStatus('listening', 'Listening to you... Speak now');
        await window.audioEngine.startRecording(visualizerCanvas);
    }

    async function processVoiceTurn() {
        if (state.callState !== 'listening') return;
        
        setCallStatus('thinking', 'Processing your voice & thinking...');
        const audioBlob = await window.audioEngine.stopRecording();

        if (!audioBlob || audioBlob.size < 100) {
            beginListeningTurn();
            return;
        }

        try {
            const data = await API.processVoice(
                audioBlob,
                state.currentCallId,
                state.activeVoice,
                state.activeLanguage
            );

            // Update transcript ticker
            callLiveTranscript.innerHTML = `<strong>You:</strong> "${escapeHtml(data.transcript)}"<br><strong>Aura:</strong> "${escapeHtml(data.reply)}"`;

            // Check if a new lead was captured
            if (data.lead_detected) {
                showToast(`🎉 New Lead Captured: ${data.lead_info?.name || 'Caller'} (${data.lead_info?.qualification_score || 85}% score)`, 'lead');
                loadLeads();
            }

            // Speak response
            setCallStatus('speaking', 'Aura is replying...');
            await window.audioEngine.playAudioBase64(data.audio_base64, data.reply, state.activeVoice, () => {
                // Resume listening after response finishes
                if (state.callState !== 'idle') {
                    beginListeningTurn();
                }
            });

        } catch (err) {
            console.error("Voice processing error:", err);
            setCallStatus('listening', 'Error processing voice. Retrying listening...');
            setTimeout(beginListeningTurn, 1500);
        }
    }

    function endLiveCall() {
        setCallStatus('idle', 'Call Ended');
        stopCallTimer();
        window.audioEngine.stopRecording();
        window.audioEngine.stopPlayback();

        btnStartCall.style.display = 'flex';
        btnEndCall.style.display = 'none';
        btnSendVoiceTurn.style.display = 'none';
        btnMuteCall.style.display = 'none';

        callLiveTranscript.textContent = "Session completed. Transcripts and any captured leads are saved in the CRM.";
        loadLeads();
    }

    function toggleMute() {
        state.isMuted = !state.isMuted;
        btnMuteCall.classList.toggle('active-muted', state.isMuted);
        btnMuteCall.title = state.isMuted ? 'Unmute Microphone' : 'Mute Microphone';
    }

    function setCallStatus(status, text) {
        state.callState = status;
        callStatusLabel.textContent = text;
        audioOrb.className = `audio-orb ${status}`;
    }

    function startCallTimer() {
        clearInterval(state.callTimerInterval);
        state.callTimerInterval = setInterval(() => {
            const elapsedSeconds = Math.floor((Date.now() - state.callStartTime) / 1000);
            const mins = String(Math.floor(elapsedSeconds / 60)).padStart(2, '0');
            const secs = String(elapsedSeconds % 60).padStart(2, '0');
            callDurationText.textContent = `${mins}:${secs}`;
        }, 1000);
    }

    function stopCallTimer() {
        clearInterval(state.callTimerInterval);
    }

    // =========================================================================
    // 3. CHAT INTERFACE LOGIC (ChatGPT Style with Code Blocks)
    // =========================================================================
    function setupChatHandlers() {
        btnSendChat.addEventListener('click', handleSendChatMessage);
        chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSendChatMessage();
            }
        });

        // Speech-to-Text Mic button in chat
        let isChatRecording = false;
        btnChatMic.addEventListener('click', async () => {
            if (!isChatRecording) {
                const started = await window.audioEngine.startRecording();
                if (started) {
                    isChatRecording = true;
                    btnChatMic.classList.add('recording');
                    chatInput.placeholder = "Listening... Speak your message";
                }
            } else {
                isChatRecording = false;
                btnChatMic.classList.remove('recording');
                chatInput.placeholder = "Transcribing voice...";
                const audioBlob = await window.audioEngine.stopRecording();
                if (audioBlob) {
                    try {
                        const data = await API.processVoice(audioBlob, null, state.activeVoice, state.activeLanguage);
                        chatInput.value = data.transcript;
                    } catch (e) {
                        console.warn("STT error:", e);
                    }
                }
                chatInput.placeholder = "Type your message or request code...";
            }
        });
    }

    async function handleSendChatMessage() {
        const text = chatInput.value.trim();
        if (!text) return;

        chatInput.value = '';
        appendChatMessage('user', text);

        // Show typing indicator
        const typingEl = appendTypingIndicator();

        try {
            const data = await API.sendChatMessage(
                text,
                state.currentCallId,
                state.activeVoice,
                state.activeLanguage,
                true
            );

            typingEl.remove();
            appendChatMessage('assistant', data.reply, data.audio_base64);

            if (data.lead_detected) {
                showToast(`🎉 Lead Captured from Chat: ${data.lead_info?.name || 'User'}`, 'lead');
                loadLeads();
            }

        } catch (err) {
            typingEl.remove();
            appendChatMessage('assistant', "I encountered an error connecting to the service. Please try again.");
        }
    }

    function appendChatMessage(role, content, audioBase64 = null) {
        const bubble = document.createElement('div');
        bubble.className = `message-bubble ${role}`;

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = role === 'user' ? 'U' : 'AI';

        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = formatMarkdownContent(content);

        // Attach Audio Replay Button if audio is available
        if (role === 'assistant') {
            const audioBtn = document.createElement('button');
            audioBtn.className = 'message-audio-btn';
            audioBtn.innerHTML = `
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02zM14 3.23v2.06c2.89.86 5 3.54 5 6.71s-2.11 5.85-5 6.71v2.06c4.01-.91 7-4.49 7-8.77s-2.99-7.86-7-8.77z"/></svg>
                Listen Voice
            `;
            audioBtn.addEventListener('click', () => {
                window.audioEngine.playAudioBase64(audioBase64, content, state.activeVoice);
            });
            contentDiv.appendChild(audioBtn);
        }

        bubble.appendChild(avatar);
        bubble.appendChild(contentDiv);
        chatMessagesContainer.appendChild(bubble);
        chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;

        // Attach Copy Code Listeners
        contentDiv.querySelectorAll('.copy-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const code = btn.closest('.code-block-wrapper').querySelector('code').innerText;
                navigator.clipboard.writeText(code);
                btn.textContent = 'Copied!';
                setTimeout(() => btn.textContent = 'Copy', 2000);
            });
        });
    }

    function appendTypingIndicator() {
        const bubble = document.createElement('div');
        bubble.className = 'message-bubble assistant';
        bubble.innerHTML = `
            <div class="message-avatar">AI</div>
            <div class="message-content" style="color: var(--text-muted); font-style: italic;">
                Aura is thinking...
            </div>
        `;
        chatMessagesContainer.appendChild(bubble);
        chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
        return bubble;
    }

    // Markdown & VS Code Formatter
    function formatMarkdownContent(text) {
        if (!text) return '';
        let escaped = escapeHtml(text);

        // Format Code Blocks ```language ... ```
        escaped = escaped.replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, (match, lang, code) => {
            const language = lang || 'code';
            return `
                <div class="code-block-wrapper">
                    <div class="code-header">
                        <span>${language.toUpperCase()}</span>
                        <button class="copy-btn">Copy</button>
                    </div>
                    <pre><code>${code.trim()}</code></pre>
                </div>
            `;
        });

        // Inline code `code`
        escaped = escaped.replace(/`([^`]+)`/g, '<code style="background: rgba(255,255,255,0.1); padding: 2px 6px; border-radius: 4px; font-family: var(--font-mono); font-size: 0.85em;">$1</code>');

        // Bold **bold**
        escaped = escaped.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

        // Linebreaks
        escaped = escaped.replace(/\n/g, '<br>');

        return escaped;
    }

    // =========================================================================
    // 4. LEADS CRM & DASHBOARD LOGIC
    // =========================================================================
    async function loadLeads() {
        try {
            state.leads = await API.getLeads();
            renderLeadsTable();
            refreshDashboardMetrics();
        } catch (e) {
            console.warn("Could not fetch leads:", e);
        }
    }

    function setupCRMHandlers() {
        leadSearchInput.addEventListener('input', () => {
            renderLeadsTable(leadSearchInput.value.trim().toLowerCase());
        });

        btnExportLeads.addEventListener('click', () => {
            window.location.href = API.getLeadsExportUrl();
        });
    }

    function renderLeadsTable(searchQuery = '') {
        leadsTableBody.innerHTML = '';

        const filtered = state.leads.filter(lead => {
            if (!searchQuery) return true;
            return (
                (lead.name && lead.name.toLowerCase().includes(searchQuery)) ||
                (lead.email && lead.email.toLowerCase().includes(searchQuery)) ||
                (lead.requirement && lead.requirement.toLowerCase().includes(searchQuery)) ||
                (lead.company && lead.company.toLowerCase().includes(searchQuery))
            );
        });

        if (filtered.length === 0) {
            leadsTableBody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-muted); padding: 2rem;">No leads found. Initiate a call to start qualifying leads!</td></tr>`;
            return;
        }

        filtered.forEach(lead => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${escapeHtml(lead.name || 'Anonymous')}</strong></td>
                <td>
                    ${lead.email ? `<div>📧 ${escapeHtml(lead.email)}</div>` : ''}
                    ${lead.phone ? `<div>📞 ${escapeHtml(lead.phone)}</div>` : ''}
                </td>
                <td>${escapeHtml(lead.requirement || 'General inquiry')}</td>
                <td><span style="font-family: var(--font-mono); color: #8cdcfe;">${escapeHtml(lead.budget || 'TBD')}</span></td>
                <td><span class="score-badge">${lead.qualification_score || 50}/100</span></td>
                <td>
                    <select class="status-select" data-id="${lead.id}" style="background: var(--bg-surface-elevated); color: var(--text-main); border: var(--glass-border); border-radius: var(--radius-sm); padding: 4px 8px; font-size: 0.8rem;">
                        <option value="New" ${lead.status === 'New' ? 'selected' : ''}>New</option>
                        <option value="Contacted" ${lead.status === 'Contacted' ? 'selected' : ''}>Contacted</option>
                        <option value="Qualified" ${lead.status === 'Qualified' ? 'selected' : ''}>Qualified</option>
                        <option value="Converted" ${lead.status === 'Converted' ? 'selected' : ''}>Converted</option>
                    </select>
                </td>
                <td>
                    <button class="btn-delete-lead" data-id="${lead.id}" style="background: transparent; border: none; color: var(--danger); cursor: pointer; font-size: 0.8rem;">Delete</button>
                </td>
            `;

            // Status select listener
            tr.querySelector('.status-select').addEventListener('change', async (e) => {
                const newStatus = e.target.value;
                await API.updateLead(lead.id, { status: newStatus });
                showToast(`Lead status updated to ${newStatus}`, 'success');
            });

            // Delete lead listener
            tr.querySelector('.btn-delete-lead').addEventListener('click', async () => {
                if (confirm(`Are you sure you want to delete lead ${lead.name}?`)) {
                    await API.deleteLead(lead.id);
                    await loadLeads();
                    showToast('Lead deleted successfully', 'success');
                }
            });

            leadsTableBody.appendChild(tr);
        });
    }

    function refreshDashboardMetrics() {
        const total = state.leads.length;
        const avgScore = total > 0
            ? Math.round(state.leads.reduce((acc, l) => acc + (l.qualification_score || 50), 0) / total)
            : 0;

        kpiTotalLeads.textContent = total;
        kpiAvgScore.textContent = `${avgScore}%`;
        kpiTotalCalls.textContent = total + 4; // demo count
        kpiTalkTime.textContent = `${(total * 3.4).toFixed(1)}m`;
    }

    // =========================================================================
    // 5. SETTINGS & VOICE SELECTOR LOGIC
    // =========================================================================
    async function loadSettings() {
        try {
            const data = await API.getSettings();
            state.availableVoices = data.available_voices || [];
            renderVoiceCards();

            if (data.settings) {
                state.activeVoice = data.settings.default_voice || 'nova';
                state.activeLanguage = data.settings.language || 'auto';
                promptInput.value = data.settings.system_prompt || '';
            }

            selectLanguage.value = state.activeLanguage;
            selectModel.value = state.activeModel;

        } catch (e) {
            console.warn("Could not load settings:", e);
        }

        btnSaveSettings.addEventListener('click', async () => {
            try {
                await API.updateSettings({
                    agent_name: 'Aura AI Voice Assistant',
                    llm_model: selectModel.value,
                    default_voice: state.activeVoice,
                    language: selectLanguage.value,
                    system_prompt: promptInput.value,
                    lead_capture_enabled: true
                });
                state.activeLanguage = selectLanguage.value;
                state.activeModel = selectModel.value;
                showToast("Settings saved successfully!", "success");
            } catch (err) {
                showToast("Error saving settings.", "danger");
            }
        });
    }

    function renderVoiceCards() {
        voiceCardsContainer.innerHTML = '';
        state.availableVoices.forEach(voice => {
            const card = document.createElement('div');
            card.className = `voice-card ${voice.id === state.activeVoice ? 'selected' : ''}`;
            card.innerHTML = `
                <div class="voice-header">
                    <span class="voice-name">${escapeHtml(voice.name)}</span>
                    <span class="voice-gender-tag ${voice.gender.toLowerCase().includes('female') ? 'female' : 'male'}">${escapeHtml(voice.gender)}</span>
                </div>
                <div class="voice-desc">${escapeHtml(voice.accent)} — ${escapeHtml(voice.description)}</div>
                <button class="btn-test-voice" type="button" data-voice="${voice.id}">
                    ▶ Listen Sample
                </button>
            `;

            // Select Voice
            card.addEventListener('click', (e) => {
                if (e.target.classList.contains('btn-test-voice')) return;
                state.activeVoice = voice.id;
                document.querySelectorAll('.voice-card').forEach(c => c.classList.remove('selected'));
                card.classList.add('selected');
                showToast(`Active voice set to ${voice.name} (${voice.gender})`, 'success');
            });

            // Preview Audio Button
            card.querySelector('.btn-test-voice').addEventListener('click', (e) => {
                e.stopPropagation();
                const audio = new Audio(API.getVoicePreviewUrl(voice.id));
                audio.play().catch(err => {
                    window.audioEngine.playBrowserTTS(`Hello, this is the ${voice.name} voice preview.`);
                });
            });

            voiceCardsContainer.appendChild(card);
        });
    }

    // =========================================================================
    // 6. UTILITIES
    // =========================================================================
    function showToast(message, type = 'success') {
        let container = document.querySelector('.toast-container');
        if (!container) {
            container = document.createElement('div');
            container.className = 'toast-container';
            document.body.appendChild(container);
        }

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;

        container.appendChild(toast);
        setTimeout(() => {
            toast.remove();
        }, 4000);
    }

    function escapeHtml(str) {
        if (!str) return '';
        return str
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // Launch Application
    init();
});
