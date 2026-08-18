-- ==============================================================================
-- AI Voice Agent - Supabase PostgreSQL Database Schema
-- ==============================================================================
-- Run this script in the Supabase SQL Editor to set up all tables, indexes,
-- RLS policies, and default configurations.
-- ==============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. USERS & PROFILES TABLE
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    full_name TEXT,
    role TEXT DEFAULT 'agent_operator',
    avatar_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 2. CONVERSATIONS TABLE (Voice Calls & Chats)
CREATE TABLE IF NOT EXISTS public.conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    title TEXT DEFAULT 'Voice Session',
    mode TEXT NOT NULL CHECK (mode IN ('call', 'chat')),
    status TEXT DEFAULT 'completed' CHECK (status IN ('active', 'completed', 'dropped')),
    language TEXT DEFAULT 'en',
    voice_used TEXT DEFAULT 'nova',
    duration_seconds INTEGER DEFAULT 0,
    summary TEXT,
    caller_name TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    ended_at TIMESTAMP WITH TIME ZONE
);

-- 3. MESSAGES TABLE (Call Transcripts & Chat Messages)
CREATE TABLE IF NOT EXISTS public.messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES public.conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    audio_url TEXT,
    latency_ms INTEGER DEFAULT 0,
    tokens_used INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 4. LEADS TABLE (Extracted Lead Qualification Data)
CREATE TABLE IF NOT EXISTS public.leads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID REFERENCES public.conversations(id) ON DELETE SET NULL,
    name TEXT,
    email TEXT,
    phone TEXT,
    company TEXT,
    requirement TEXT,
    budget TEXT,
    urgency TEXT DEFAULT 'medium' CHECK (urgency IN ('low', 'medium', 'high', 'urgent')),
    status TEXT DEFAULT 'New' CHECK (status IN ('New', 'Contacted', 'In Progress', 'Qualified', 'Converted', 'Lost')),
    qualification_score INTEGER DEFAULT 50 CHECK (qualification_score >= 0 AND qualification_score <= 100),
    notes TEXT,
    extracted_data JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 5. AGENT SETTINGS TABLE
CREATE TABLE IF NOT EXISTS public.agent_settings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    agent_name TEXT DEFAULT 'Aura AI Voice Assistant',
    llm_model TEXT DEFAULT 'gpt-4o',
    default_voice TEXT DEFAULT 'nova',
    language TEXT DEFAULT 'auto',
    system_prompt TEXT DEFAULT 'You are Aura, an intelligent, friendly, and natural voice assistant. When speaking with users on a voice call, answer their questions clearly and concisely (in 1-2 conversational sentences). Actively engage the user by asking insightful follow-up questions to understand their needs, name, contact details, and project requirements to capture them as a lead. Always match the language the user speaks in.',
    lead_capture_enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ==============================================================================
-- INDEXES FOR FAST QUERYING
-- ==============================================================================
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON public.conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON public.conversations(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON public.messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_leads_status ON public.leads(status);
CREATE INDEX IF NOT EXISTS idx_leads_created_at ON public.leads(created_at DESC);

-- ==============================================================================
-- ROW LEVEL SECURITY (RLS) POLICIES
-- ==============================================================================
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_settings ENABLE ROW LEVEL SECURITY;

-- Allow public read/write for demo purposes (can be scoped down with auth.uid() = user_id)
CREATE POLICY "Allow public read-write for profiles" ON public.profiles FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow public read-write for conversations" ON public.conversations FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow public read-write for messages" ON public.messages FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow public read-write for leads" ON public.leads FOR ALL USING (true) WITH CHECK (true);
CREATE POLICY "Allow public read-write for agent_settings" ON public.agent_settings FOR ALL USING (true) WITH CHECK (true);

-- Insert Default Demo Lead Data
INSERT INTO public.leads (name, email, phone, company, requirement, budget, urgency, status, qualification_score, notes)
VALUES 
('Sarah Jenkins', 'sarah.j@innovatetech.io', '+1 (555) 234-5678', 'Innovate Tech', 'Automated customer support voice agent for call center', '$10,000 - $25,000', 'high', 'Qualified', 85, 'Interested in English and Spanish bilingual voice support.'),
('Carlos Mendez', 'carlos@mendezlogistics.com', '+1 (555) 876-5432', 'Mendez Logistics', 'Inbound order tracking and automated dispatch assistant', '$5,000 - $10,000', 'medium', 'Contacted', 70, 'Wants WhatsApp & Voice integration.'),
('Aarav Patel', 'aarav.patel@globalsoft.in', '+91 98765 43210', 'GlobalSoft Solutions', 'Internal developer assistant with VS Code integration and voice commands', '$15,000+', 'urgent', 'New', 92, 'Requested immediate live demo with multi-voice selection.');
