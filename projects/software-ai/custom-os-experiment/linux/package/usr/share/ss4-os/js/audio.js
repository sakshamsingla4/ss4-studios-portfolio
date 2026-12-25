/**
 * SS4 Studios Spatial & Procedural Audio Engine
 * Uses Web Audio API for zero-latency, procedural sci-fi sound effects
 */
class SS4AudioEngine {
    constructor() {
        this.ctx = null;
        this.enabled = true;
        this.masterGain = null;
    }

    init() {
        if (this.ctx) return;
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        this.ctx = new AudioContext();
        this.masterGain = this.ctx.createGain();
        this.masterGain.gain.setValueAtTime(0.3, this.ctx.currentTime);
        this.masterGain.connect(this.ctx.destination);
    }

    ensureContext() {
        if (!this.ctx) this.init();
        if (this.ctx.state === 'suspended') {
            this.ctx.resume();
        }
    }

    toggleSound() {
        this.enabled = !this.enabled;
        return this.enabled;
    }

    // High-tech click / tick
    playClick(pan = 0) {
        if (!this.enabled) return;
        this.ensureContext();
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        const panner = this.ctx.createStereoPanner ? this.ctx.createStereoPanner() : null;

        osc.type = 'sine';
        osc.frequency.setValueAtTime(1800, now);
        osc.frequency.exponentialRampToValueAtTime(3200, now + 0.03);

        gain.gain.setValueAtTime(0.15, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.04);

        if (panner) {
            panner.pan.value = Math.max(-1, Math.min(1, pan));
            osc.connect(gain);
            gain.connect(panner);
            panner.connect(this.masterGain);
        } else {
            osc.connect(gain);
            gain.connect(this.masterGain);
        }

        osc.start(now);
        osc.stop(now + 0.05);
    }

    // Hover UI chirp
    playHover() {
        if (!this.enabled) return;
        this.ensureContext();
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();

        osc.type = 'triangle';
        osc.frequency.setValueAtTime(800, now);
        osc.frequency.linearRampToValueAtTime(1200, now + 0.02);

        gain.gain.setValueAtTime(0.04, now);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.03);

        osc.connect(gain);
        gain.connect(this.masterGain);
        osc.start(now);
        osc.stop(now + 0.03);
    }

    // Zero-g inertia whoosh during window fling
    playWhoosh(intensity = 1, pan = 0) {
        if (!this.enabled) return;
        this.ensureContext();
        const now = this.ctx.currentTime;
        const duration = Math.min(0.4, 0.15 + intensity * 0.1);
        
        // White noise buffer
        const bufferSize = this.ctx.sampleRate * duration;
        const buffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
        const data = buffer.getChannelData(0);
        for (let i = 0; i < bufferSize; i++) {
            data[i] = Math.random() * 2 - 1;
        }

        const noise = this.ctx.createBufferSource();
        noise.buffer = buffer;

        const filter = this.ctx.createBiquadFilter();
        filter.type = 'bandpass';
        filter.Q.value = 3.0;
        filter.frequency.setValueAtTime(200, now);
        filter.frequency.exponentialRampToValueAtTime(800 + intensity * 400, now + duration * 0.5);
        filter.frequency.exponentialRampToValueAtTime(150, now + duration);

        const gain = this.ctx.createGain();
        gain.gain.setValueAtTime(0.01, now);
        gain.gain.linearRampToValueAtTime(Math.min(0.18, 0.05 + intensity * 0.03), now + duration * 0.3);
        gain.gain.exponentialRampToValueAtTime(0.001, now + duration);

        const panner = this.ctx.createStereoPanner ? this.ctx.createStereoPanner() : null;

        noise.connect(filter);
        filter.connect(gain);

        if (panner) {
            panner.pan.value = Math.max(-1, Math.min(1, pan));
            gain.connect(panner);
            panner.connect(this.masterGain);
        } else {
            gain.connect(this.masterGain);
        }

        noise.start(now);
    }

    // Magnetic lock / snap effect
    playLock() {
        if (!this.enabled) return;
        this.ensureContext();
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();

        osc.type = 'square';
        osc.frequency.setValueAtTime(450, now);
        osc.frequency.exponentialRampToValueAtTime(900, now + 0.05);

        gain.gain.setValueAtTime(0.1, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.08);

        osc.connect(gain);
        gain.connect(this.masterGain);
        osc.start(now);
        osc.stop(now + 0.09);
    }

    // Boundary bounce collision sound
    playBounce(force = 1) {
        if (!this.enabled) return;
        this.ensureContext();
        const now = this.ctx.currentTime;
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();

        osc.type = 'sine';
        osc.frequency.setValueAtTime(180, now);
        osc.frequency.exponentialRampToValueAtTime(60, now + 0.12);

        const vol = Math.min(0.2, 0.05 + force * 0.03);
        gain.gain.setValueAtTime(vol, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.12);

        osc.connect(gain);
        gain.connect(this.masterGain);
        osc.start(now);
        osc.stop(now + 0.13);
    }

    // SS4 Quantum Boot Chord
    playBootSequence() {
        if (!this.enabled) return;
        this.ensureContext();
        const now = this.ctx.currentTime;

        const chords = [130.81, 196.00, 261.63, 392.00, 523.25]; // C3, G3, C4, G4, C5
        chords.forEach((freq, idx) => {
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();
            osc.type = idx % 2 === 0 ? 'sawtooth' : 'sine';
            osc.frequency.setValueAtTime(freq, now + idx * 0.1);

            gain.gain.setValueAtTime(0.0001, now + idx * 0.1);
            gain.gain.exponentialRampToValueAtTime(0.08, now + idx * 0.1 + 0.2);
            gain.gain.exponentialRampToValueAtTime(0.0001, now + 2.5);

            const filter = this.ctx.createBiquadFilter();
            filter.type = 'lowpass';
            filter.frequency.setValueAtTime(1500, now);

            osc.connect(filter);
            filter.connect(gain);
            gain.connect(this.masterGain);

            osc.start(now + idx * 0.1);
            osc.stop(now + 2.6);
        });
    }
}

window.soundEngine = new SS4AudioEngine();
