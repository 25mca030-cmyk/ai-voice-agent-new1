/**
 * Audio Engine: Web Audio API, Phone Call Synthesizer (Ringtone, Dialing, Connect, Hangup),
 * Canvas Visualizer, Microphone Streamer & TTS Player
 */

class AudioEngine {
    constructor() {
        this.audioContext = null;
        this.analyser = null;
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.stream = null;
        this.isRecording = false;
        this.animationFrameId = null;
        this.currentAudioPlayer = null;
        this.ringtoneInterval = null;
    }

    async initAudioContext() {
        if (!this.audioContext) {
            const AudioContextClass = window.AudioContext || window.webkitAudioContext;
            this.audioContext = new AudioContextClass();
        }
        if (this.audioContext.state === 'suspended') {
            await this.audioContext.resume();
        }
    }

    // =========================================================================
    // PHONE SOUND SYNTHESIZER (Ringtone, Dialing, Connect, Hangup)
    // =========================================================================
    async playRingtone() {
        await this.initAudioContext();
        this.stopRingtone();

        const playBurst = () => {
            if (!this.audioContext) return;
            const now = this.audioContext.currentTime;

            // Dual tone standard phone ring (440Hz + 480Hz)
            const osc1 = this.audioContext.createOscillator();
            const osc2 = this.audioContext.createOscillator();
            const gain = this.audioContext.createGain();

            osc1.frequency.value = 440;
            osc2.frequency.value = 480;

            gain.gain.setValueAtTime(0, now);
            gain.gain.linearRampToValueAtTime(0.18, now + 0.1);
            gain.gain.setValueAtTime(0.18, now + 1.6);
            gain.gain.linearRampToValueAtTime(0, now + 1.8);

            osc1.connect(gain);
            osc2.connect(gain);
            gain.connect(this.audioContext.destination);

            osc1.start(now);
            osc2.start(now);
            osc1.stop(now + 1.8);
            osc2.stop(now + 1.8);
        };

        playBurst();
        this.ringtoneInterval = setInterval(playBurst, 3500);
    }

    stopRingtone() {
        if (this.ringtoneInterval) {
            clearInterval(this.ringtoneInterval);
            this.ringtoneInterval = null;
        }
    }

    async playConnectTone() {
        await this.initAudioContext();
        const now = this.audioContext.currentTime;
        const osc = this.audioContext.createOscillator();
        const gain = this.audioContext.createGain();

        osc.type = 'sine';
        osc.frequency.setValueAtTime(587.33, now); // D5
        osc.frequency.setValueAtTime(880.00, now + 0.12); // A5

        gain.gain.setValueAtTime(0, now);
        gain.gain.linearRampToValueAtTime(0.15, now + 0.05);
        gain.gain.linearRampToValueAtTime(0, now + 0.35);

        osc.connect(gain);
        gain.connect(this.audioContext.destination);

        osc.start(now);
        osc.stop(now + 0.35);
    }

    async playHangupTone() {
        await this.initAudioContext();
        const now = this.audioContext.currentTime;
        const osc = this.audioContext.createOscillator();
        const gain = this.audioContext.createGain();

        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(425, now);

        gain.gain.setValueAtTime(0.15, now);
        gain.gain.setValueAtTime(0, now + 0.2);
        gain.gain.setValueAtTime(0.15, now + 0.35);
        gain.gain.setValueAtTime(0, now + 0.55);

        osc.connect(gain);
        gain.connect(this.audioContext.destination);

        osc.start(now);
        osc.stop(now + 0.6);
    }

    // =========================================================================
    // MICROPHONE & RECORDING
    // =========================================================================
    async startRecording(canvasElement = null) {
        await this.initAudioContext();
        this.audioChunks = [];

        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Set up Analyser for Canvas Visualizer
            const source = this.audioContext.createMediaStreamSource(this.stream);
            this.analyser = this.audioContext.createAnalyser();
            this.analyser.fftSize = 256;
            source.connect(this.analyser);

            if (canvasElement) {
                this.drawVisualizer(canvasElement);
            }

            // Create MediaRecorder
            const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
                ? 'audio/webm;codecs=opus'
                : 'audio/webm';

            this.mediaRecorder = new MediaRecorder(this.stream, { mimeType });

            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data && event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };

            this.mediaRecorder.start(250);
            this.isRecording = true;
            return true;
        } catch (err) {
            console.error("Microphone access denied or error:", err);
            alert("Microphone permission is required for voice calling.");
            return false;
        }
    }

    stopRecording() {
        return new Promise((resolve) => {
            if (!this.mediaRecorder || this.mediaRecorder.state === 'inactive') {
                this.isRecording = false;
                this.stopStream();
                resolve(null);
                return;
            }

            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
                this.audioChunks = [];
                this.isRecording = false;
                this.stopStream();
                if (this.animationFrameId) {
                    cancelAnimationFrame(this.animationFrameId);
                }
                resolve(audioBlob);
            };

            this.mediaRecorder.stop();
        });
    }

    stopStream() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
    }

    // =========================================================================
    // DYNAMIC AUDIO VISUALIZER
    // =========================================================================
    drawVisualizer(canvas) {
        if (!canvas || !this.analyser) return;
        const ctx = canvas.getContext('2d');
        const bufferLength = this.analyser.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);

        const draw = () => {
            if (!this.isRecording) {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                return;
            }
            this.animationFrameId = requestAnimationFrame(draw);
            this.analyser.getByteFrequencyData(dataArray);

            ctx.clearRect(0, 0, canvas.width, canvas.height);
            const barWidth = (canvas.width / bufferLength) * 2.2;
            let barHeight;
            let x = 0;

            for (let i = 0; i < bufferLength; i++) {
                barHeight = (dataArray[i] / 255) * canvas.height * 0.9;

                const gradient = ctx.createLinearGradient(0, canvas.height, 0, 0);
                gradient.addColorStop(0, 'hsl(210, 100%, 56%)');
                gradient.addColorStop(1, 'hsl(280, 90%, 65%)');

                ctx.fillStyle = gradient;
                ctx.beginPath();
                ctx.roundRect(x, canvas.height - barHeight, barWidth - 2, barHeight, [4, 4, 0, 0]);
                ctx.fill();

                x += barWidth;
            }
        };

        draw();
    }

    // =========================================================================
    // SPEECH AUDIO PLAYBACK
    // =========================================================================
    async playAudioBase64(base64Data, fallbackText = null, voice = 'nova', onEndedCallback = null) {
        this.stopPlayback();

        if (base64Data) {
            return new Promise((resolve) => {
                const audio = new Audio(`data:audio/mp3;base64,${base64Data}`);
                this.currentAudioPlayer = audio;

                audio.onended = () => {
                    this.currentAudioPlayer = null;
                    if (onEndedCallback) onEndedCallback();
                    resolve();
                };

                audio.onerror = (e) => {
                    console.warn("Audio playback error, trying browser speech synthesis fallback:", e);
                    this.playBrowserTTS(fallbackText, onEndedCallback);
                    resolve();
                };

                audio.play().catch(err => {
                    console.warn("Audio auto-play blocked, using fallback:", err);
                    this.playBrowserTTS(fallbackText, onEndedCallback);
                    resolve();
                });
            });
        } else if (fallbackText) {
            this.playBrowserTTS(fallbackText, onEndedCallback);
        }
    }

    playBrowserTTS(text, onEndedCallback = null) {
        if (!('speechSynthesis' in window) || !text) {
            if (onEndedCallback) onEndedCallback();
            return;
        }

        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 1.05;
        utterance.pitch = 1.0;

        utterance.onend = () => {
            if (onEndedCallback) onEndedCallback();
        };

        utterance.onerror = () => {
            if (onEndedCallback) onEndedCallback();
        };

        window.speechSynthesis.speak(utterance);
    }

    stopPlayback() {
        this.stopRingtone();
        if (this.currentAudioPlayer) {
            this.currentAudioPlayer.pause();
            this.currentAudioPlayer = null;
        }
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
        }
    }
}

window.audioEngine = new AudioEngine();
