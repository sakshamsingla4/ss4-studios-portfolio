/**
 * SS4 Studios OS Orchestrator & Hardware Compositor
 * Manages the 120Hz Canvas particle field, top HUD, bottom Dock,
 * and system loop.
 */

// --------------------------------------------------------
// 1. Hardware-Accelerated 120Hz Canvas Background
// --------------------------------------------------------
class BackgroundCompositor {
    constructor(canvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.particles = [];
        this.particleCount = 130;
        this.warpSpeed = 1;
        this.isWarping = false;
        this.mouseX = window.innerWidth / 2;
        this.mouseY = window.innerHeight / 2;

        this.resize();
        this.initParticles();
        window.addEventListener('resize', () => this.resize());
        window.addEventListener('pointermove', (e) => {
            this.mouseX = e.clientX;
            this.mouseY = e.clientY;
        });
    }

    resize() {
        this.canvas.width = window.innerWidth;
        this.canvas.height = window.innerHeight;
    }

    initParticles() {
        this.particles = [];
        for (let i = 0; i < this.particleCount; i++) {
            this.particles.push({
                x: (Math.random() - 0.5) * this.canvas.width * 2,
                y: (Math.random() - 0.5) * this.canvas.height * 2,
                z: Math.random() * 1000 + 100,
                baseZ: Math.random() * 1000 + 100,
                size: Math.random() * 2 + 1,
                color: Math.random() > 0.85 ? '#ffaa00' : '#00f3ff'
            });
        }
    }

    triggerWarp() {
        this.isWarping = true;
        this.warpSpeed = 12;
        if (window.soundEngine) window.soundEngine.playWhoosh(3, 0);

        setTimeout(() => {
            const decay = setInterval(() => {
                this.warpSpeed *= 0.88;
                if (this.warpSpeed <= 1.05) {
                    this.warpSpeed = 1;
                    this.isWarping = false;
                    clearInterval(decay);
                }
            }, 30);
        }, 1200);
    }

    render() {
        const ctx = this.ctx;
        const w = this.canvas.width;
        const h = this.canvas.height;
        const cx = w / 2;
        const cy = h / 2;

        // Trail fade for motion blur in zero-g
        ctx.fillStyle = this.isWarping ? 'rgba(3, 7, 18, 0.35)' : 'rgba(3, 7, 18, 0.7)';
        ctx.fillRect(0, 0, w, h);

        // Subtle holographic perspective grid
        ctx.strokeStyle = 'rgba(0, 243, 255, 0.04)';
        ctx.lineWidth = 1;
        const gridSize = 80;
        const offsetX = (this.mouseX - cx) * 0.03;
        const offsetY = (this.mouseY - cy) * 0.03;

        ctx.beginPath();
        for (let x = offsetX % gridSize; x < w; x += gridSize) {
            ctx.moveTo(x, 0); ctx.lineTo(x, h);
        }
        for (let y = offsetY % gridSize; y < h; y += gridSize) {
            ctx.moveTo(0, y); ctx.lineTo(w, y);
        }
        ctx.stroke();

        // Render zero-g starfield/particles
        for (const p of this.particles) {
            p.z -= 0.8 * this.warpSpeed;
            if (p.z <= 1) {
                p.z = 1000;
                p.x = (Math.random() - 0.5) * w * 2;
                p.y = (Math.random() - 0.5) * h * 2;
            }

            const k = 400 / p.z;
            const px = p.x * k + cx;
            const py = p.y * k + cy;

            if (px < 0 || px >= w || py < 0 || py >= h) continue;

            const rad = Math.max(0.6, (1 - p.z / 1000) * (this.isWarping ? 3 : 2) * p.size);
            ctx.fillStyle = p.color;
            ctx.beginPath();

            if (this.isWarping) {
                // Streak lines
                const prevK = 400 / (p.z + 18 * this.warpSpeed);
                const prevPx = p.x * prevK + cx;
                const prevPy = p.y * prevK + cy;
                ctx.moveTo(px, py);
                ctx.lineTo(prevPx, prevPy);
                ctx.strokeStyle = p.color;
                ctx.lineWidth = rad;
                ctx.stroke();
            } else {
                ctx.arc(px, py, rad, 0, Math.PI * 2);
                ctx.fill();
            }
        }
    }
}

// --------------------------------------------------------
// 2. Main Entrypoint & UI Bindings
// --------------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
    const desktopContainer = document.getElementById('desktop-space');
    const bgCanvas = document.getElementById('bg-canvas');
    
    // Init Window Manager
    window.wm.init(desktopContainer);

    // Init Background Compositor
    const compositor = new BackgroundCompositor(bgCanvas);
    window.triggerWarpEffect = () => compositor.triggerWarp();

    // Main 120Hz Render Loop
    function mainLoop(now) {
        window.physicsEngine.update(now);
        compositor.render();
        updateTopBarMetrics();
        requestAnimationFrame(mainLoop);
    }
    requestAnimationFrame(mainLoop);

    // Update Top Bar Clock & Telemetry
    function updateTopBarMetrics() {
        const timeEl = document.getElementById('hud-time');
        if (timeEl) {
            const d = new Date();
            timeEl.innerText = `${d.toTimeString().split(' ')[0]} UTC+${(d.getTimezoneOffset() / -60)}`;
        }

        const fpsEl = document.getElementById('hud-fps');
        if (fpsEl) {
            fpsEl.innerText = `${window.physicsEngine.fps} FPS`;
        }

        const gEl = document.getElementById('hud-gravity');
        if (gEl) {
            const g = window.physicsEngine.gravity;
            gEl.innerText = g === 0 ? 'ZERO-G' : `${g.toFixed(2)}G`;
        }
    }

    // Dock Button Wiring
    const dockButtons = document.querySelectorAll('.ss4-dock-item');
    dockButtons.forEach(btn => {
        btn.addEventListener('mouseenter', () => {
            if (window.soundEngine) window.soundEngine.playHover();
        });

        btn.addEventListener('click', () => {
            const appName = btn.dataset.app;
            if (window.soundEngine) window.soundEngine.playClick();
            handleAppLaunchOrToggle(appName);
        });
    });

    function handleAppLaunchOrToggle(appName) {
        const win = window.wm.windows.get(appName);
        if (win) {
            if (win.body.isMinimized) {
                window.wm.restoreWindow(appName);
            } else if (window.wm.activeWindowId === appName) {
                window.wm.minimizeWindow(appName);
            } else {
                window.wm.focusWindow(appName);
            }
        } else {
            // Launch app
            switch (appName) {
                case 'terminal': window.SS4Apps.openTerminal(); break;
                case 'telemetry': window.SS4Apps.openTelemetry(); break;
                case 'workspace': window.SS4Apps.openWorkspace(); break;
                case 'deck': window.SS4Apps.openPhysicsDeck(); break;
            }
        }
    }

    // Dock Indicators
    window.updateDockIndicators = () => {
        dockButtons.forEach(btn => {
            const app = btn.dataset.app;
            const dot = btn.querySelector('.dock-indicator');
            if (window.wm.windows.has(app)) {
                dot.classList.add('running');
                const win = window.wm.windows.get(app);
                if (win.body.isMinimized) dot.classList.add('min');
                else dot.classList.remove('min');
            } else {
                dot.classList.remove('running', 'min');
            }
        });
    };

    // Audio Mute Toggle
    const audioBtn = document.getElementById('hud-audio-btn');
    if (audioBtn) {
        audioBtn.addEventListener('click', () => {
            const isEnabled = window.soundEngine.toggleSound();
            audioBtn.innerText = isEnabled ? 'AUDIO: ON' : 'AUDIO: MUTED';
            audioBtn.classList.toggle('muted', !isEnabled);
        });
    }

    // Theme Switcher Quick Toggle
    const themeBtn = document.getElementById('hud-theme-btn');
    const themes = ['cyan', 'amber', 'matrix', 'violet', 'crimson'];
    let themeIdx = 0;
    if (themeBtn) {
        themeBtn.addEventListener('click', () => {
            themeIdx = (themeIdx + 1) % themes.length;
            document.body.dataset.theme = themes[themeIdx];
            themeBtn.innerText = `THEME: ${themes[themeIdx].toUpperCase()}`;
            if (window.soundEngine) window.soundEngine.playLock();
        });
    }

    // Start Bootloader
    window.bootloader.start(() => {
        // Post-boot initial setup: launch initial workspace layout
        const screenW = window.innerWidth;
        const screenH = window.innerHeight;

        window.SS4Apps.openTerminal();
        window.SS4Apps.openTelemetry();
        window.SS4Apps.openPhysicsDeck();

        // Give them pleasant initial offsets
        const t = window.wm.windows.get('terminal');
        const r = window.wm.windows.get('telemetry');
        const d = window.wm.windows.get('deck');

        if (t) { t.body.x = 40; t.body.y = 70; }
        if (r) { r.body.x = Math.max(50, screenW - 570); r.body.y = 70; }
        if (d) { d.body.x = Math.max(50, (screenW - 480) / 2); d.body.y = Math.max(90, screenH - 450); }
    });
});
