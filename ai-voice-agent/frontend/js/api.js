/**
 * Aura AI Voice Agent - REST & WebSocket API Client
 */

const API_BASE = window.location.origin;

const API = {
    // 1. Voice Call Processing (STT -> LLM -> TTS -> Lead)
    async processVoice(audioBlob, conversationId = null, voice = 'nova', language = 'auto') {
        const formData = new FormData();
        formData.append('audio', audioBlob, 'audio_recording.wav');
        if (conversationId) formData.append('conversation_id', conversationId);
        formData.append('voice', voice);
        formData.append('language', language);

        const response = await fetch(`${API_BASE}/api/voice/process`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`Voice processing error: ${response.statusText}`);
        }
        return await response.json();
    },

    // 2. Chat Message Processing
    async sendChatMessage(message, conversationId = null, voice = 'nova', language = 'auto', enableTts = true) {
        const response = await fetch(`${API_BASE}/api/chat/message`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                conversation_id: conversationId,
                voice,
                language,
                enable_tts: enableTts
            })
        });

        if (!response.ok) {
            throw new Error(`Chat error: ${response.statusText}`);
        }
        return await response.json();
    },

    // 3. Leads CRM
    async getLeads() {
        const response = await fetch(`${API_BASE}/api/leads`);
        if (!response.ok) throw new Error('Failed to load leads');
        return await response.json();
    },

    async updateLead(leadId, updates) {
        const response = await fetch(`${API_BASE}/api/leads/${leadId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updates)
        });
        if (!response.ok) throw new Error('Failed to update lead');
        return await response.json();
    },

    async deleteLead(leadId) {
        const response = await fetch(`${API_BASE}/api/leads/${leadId}`, {
            method: 'DELETE'
        });
        if (!response.ok) throw new Error('Failed to delete lead');
        return await response.json();
    },

    getLeadsExportUrl() {
        return `${API_BASE}/api/leads/export/csv`;
    },

    // 4. Conversations & History
    async getConversations() {
        const response = await fetch(`${API_BASE}/api/conversations`);
        if (!response.ok) throw new Error('Failed to load conversations');
        return await response.json();
    },

    async getConversationDetails(convId) {
        const response = await fetch(`${API_BASE}/api/conversations/${convId}`);
        if (!response.ok) throw new Error('Failed to load conversation details');
        return await response.json();
    },

    // 5. Settings & Voices
    async getSettings() {
        const response = await fetch(`${API_BASE}/api/settings`);
        if (!response.ok) throw new Error('Failed to load settings');
        return await response.json();
    },

    async updateSettings(settingsData) {
        const response = await fetch(`${API_BASE}/api/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settingsData)
        });
        if (!response.ok) throw new Error('Failed to update settings');
        return await response.json();
    },

    getVoicePreviewUrl(voice) {
        return `${API_BASE}/api/voice/tts/preview?voice=${encodeURIComponent(voice)}`;
    }
};

window.API = API;
