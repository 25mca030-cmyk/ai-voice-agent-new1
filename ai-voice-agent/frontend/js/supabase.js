/**
 * Supabase Client & Auth State Handler
 */

class SupabaseAuthManager {
    constructor() {
        this.currentUser = JSON.parse(localStorage.getItem('aura_user')) || {
            id: 'usr_demo_1',
            email: 'admin@auravoice.io',
            name: 'Voice Admin Operator',
            role: 'agent_operator'
        };
        this.supabase = null;
        this.initSupabase();
    }

    initSupabase() {
        const config = JSON.parse(localStorage.getItem('aura_supabase_config') || '{}');
        if (config.url && config.key && window.supabase) {
            try {
                this.supabase = window.supabase.createClient(config.url, config.key);
                console.log("Supabase Client initialized on frontend.");
            } catch (e) {
                console.warn("Supabase init error:", e);
            }
        }
    }

    getUser() {
        return this.currentUser;
    }

    setUser(user) {
        this.currentUser = user;
        localStorage.setItem('aura_user', JSON.stringify(user));
    }

    isLoggedIn() {
        return !!this.currentUser;
    }

    logout() {
        this.currentUser = null;
        localStorage.removeItem('aura_user');
        window.location.reload();
    }
}

window.authManager = new SupabaseAuthManager();
