/**
 * SS4 Studios Window Manager (WM)
 * Manages zero-gravity window life-cycle, pointer inertia tracking,
 * spatial docking, and holographic layering.
 */
class SS4WindowManager {
    constructor() {
        this.windows = new Map();
        this.activeWindowId = null;
        this.topZIndex = 100;
        this.container = null;
        this.pointerTracker = {
            activeBody: null,
            startX: 0,
            startY: 0,
            windowStartX: 0,
            windowStartY: 0,
            history: [] // [{ x, y, time }] for velocity computation
        };

        this.initEventListeners();
    }

    init(containerElement) {
        this.container = containerElement;
    }

    createWindow({ id, title, width = 500, height = 350, x, y, icon = '✦', contentHtml = '' }) {
        if (this.windows.has(id)) {
            this.focusWindow(id);
            const win = this.windows.get(id);
            if (win.body.isMinimized) this.restoreWindow(id);
            return win;
        }

        const screenW = window.innerWidth;
        const screenH = window.innerHeight;

        const posX = x !== undefined ? x : Math.max(40, (screenW - width) / 2 + (Math.random() - 0.5) * 120);
        const posY = y !== undefined ? y : Math.max(60, (screenH - height) / 2 + (Math.random() - 0.5) * 80);

        const winEl = document.createElement('div');
        winEl.className = 'ss4-window active';
        winEl.id = `win-${id}`;
        winEl.style.width = `${width}px`;
        winEl.style.height = `${height}px`;
        winEl.style.zIndex = ++this.topZIndex;

        winEl.innerHTML = `
            <div class="ss4-win-header" data-id="${id}">
                <div class="ss4-win-title-group">
                    <span class="ss4-win-icon">${icon}</span>
                    <span class="ss4-win-title">${title}</span>
                    <span class="ss4-win-coord" id="coord-${id}">POS: [${Math.round(posX)}, ${Math.round(posY)}]</span>
                </div>
                <div class="ss4-win-actions">
                    <button class="ss4-win-btn thrust-btn" title="Micro-Thrust Pulse" data-action="thrust" data-id="${id}">⚡</button>
                    <button class="ss4-win-btn min-btn" title="Minimize" data-action="min" data-id="${id}">_</button>
                    <button class="ss4-win-btn max-btn" title="Maximize" data-action="max" data-id="${id}">□</button>
                    <button class="ss4-win-btn close-btn" title="Close" data-action="close" data-id="${id}">✕</button>
                </div>
            </div>
            <div class="ss4-win-body">
                ${contentHtml}
            </div>
            <div class="ss4-win-corner-accent top-left"></div>
            <div class="ss4-win-corner-accent top-right"></div>
            <div class="ss4-win-corner-accent btm-left"></div>
            <div class="ss4-win-corner-accent btm-right"></div>
        `;

        this.container.appendChild(winEl);

        // Register with Physics Engine
        const body = window.physicsEngine.registerBody(id, winEl, posX, posY, width, height);

        const winData = {
            id,
            title,
            element: winEl,
            body,
            width,
            height,
            icon,
            savedX: posX,
            savedY: posY
        };

        this.windows.set(id, winData);
        this.focusWindow(id);

        if (window.soundEngine) {
            window.soundEngine.playLock();
        }

        this.updateDockState();
        return winData;
    }

    focusWindow(id) {
        if (!this.windows.has(id)) return;
        this.activeWindowId = id;

        this.windows.forEach((win, wId) => {
            if (wId === id) {
                win.element.classList.add('active');
                win.element.style.zIndex = ++this.topZIndex;
            } else {
                win.element.classList.remove('active');
            }
        });
    }

    closeWindow(id) {
        const win = this.windows.get(id);
        if (!win) return;

        if (window.soundEngine) {
            window.soundEngine.playClick();
        }

        win.element.classList.add('closing');
        setTimeout(() => {
            window.physicsEngine.unregisterBody(id);
            if (win.element.parentNode) {
                win.element.parentNode.removeChild(win.element);
            }
            this.windows.delete(id);
            this.updateDockState();
        }, 200);
    }

    minimizeWindow(id) {
        const win = this.windows.get(id);
        if (!win) return;
        win.body.isMinimized = true;
        win.element.classList.add('minimized');
        if (window.soundEngine) {
            window.soundEngine.playWhoosh(0.8, -0.5);
        }
        this.updateDockState();
    }

    restoreWindow(id) {
        const win = this.windows.get(id);
        if (!win) return;
        win.body.isMinimized = false;
        win.element.classList.remove('minimized');
        this.focusWindow(id);
        if (window.soundEngine) {
            window.soundEngine.playLock();
        }
        this.updateDockState();
    }

    toggleMaximize(id) {
        const win = this.windows.get(id);
        if (!win) return;

        const body = win.body;
        if (body.isMaximized) {
            // Restore
            body.isMaximized = false;
            win.element.classList.remove('maximized');
            body.x = win.savedX;
            body.y = win.savedY;
            body.rotation = 0;
            win.element.style.width = `${win.width}px`;
            win.element.style.height = `${win.height}px`;
        } else {
            // Maximize
            win.savedX = body.x;
            win.savedY = body.y;
            body.isMaximized = true;
            win.element.classList.add('maximized');
            body.vx = 0;
            body.vy = 0;
            body.rotation = 0;
            body.x = 10;
            body.y = 48;
            win.element.style.width = `calc(100vw - 20px)`;
            win.element.style.height = `calc(100vh - 120px)`;
            win.element.style.transform = `translate3d(10px, 48px, 0)`;
        }

        if (window.soundEngine) {
            window.soundEngine.playClick();
        }
    }

    pulseThrust(id) {
        const body = window.physicsEngine.getBody(id);
        if (!body) return;
        // Random micro-thrust vector
        const fx = (Math.random() - 0.5) * 35;
        const fy = (Math.random() - 0.5) * 30;
        window.physicsEngine.applyImpulse(id, fx, fy);
    }

    initEventListeners() {
        // Pointer down on header -> Initiate drag with inertia
        document.addEventListener('pointerdown', (e) => {
            const header = e.target.closest('.ss4-win-header');
            const winEl = e.target.closest('.ss4-window');

            if (winEl) {
                const id = winEl.id.replace('win-', '');
                this.focusWindow(id);
            }

            if (header && !e.target.closest('.ss4-win-actions')) {
                const id = header.dataset.id;
                const win = this.windows.get(id);
                if (!win || win.body.isMaximized) return;

                const body = win.body;
                body.isDragging = true;
                body.vx = 0;
                body.vy = 0;

                this.pointerTracker.activeBody = body;
                this.pointerTracker.startX = e.clientX;
                this.pointerTracker.startY = e.clientY;
                this.pointerTracker.windowStartX = body.x;
                this.pointerTracker.windowStartY = body.y;
                this.pointerTracker.history = [{ x: e.clientX, y: e.clientY, time: performance.now() }];

                if (window.soundEngine) {
                    window.soundEngine.playClick();
                }

                header.setPointerCapture(e.pointerId);
            }
        });

        // Pointer move -> update window pos & record history
        document.addEventListener('pointermove', (e) => {
            const body = this.pointerTracker.activeBody;
            if (!body) return;

            const dx = e.clientX - this.pointerTracker.startX;
            const dy = e.clientY - this.pointerTracker.startY;

            body.x = this.pointerTracker.windowStartX + dx;
            body.y = this.pointerTracker.windowStartY + dy;

            // Keep tracking velocity history
            const now = performance.now();
            this.pointerTracker.history.push({ x: e.clientX, y: e.clientY, time: now });
            // Only keep last 80ms of moves
            this.pointerTracker.history = this.pointerTracker.history.filter(p => now - p.time < 100);

            // Update coordinate readout in header
            const coordEl = document.getElementById(`coord-${body.id}`);
            if (coordEl) {
                coordEl.innerText = `POS: [${Math.round(body.x)}, ${Math.round(body.y)}]`;
            }

            window.physicsEngine.renderTransform(body, 0);
        });

        // Pointer up -> compute fling momentum!
        const releasePointer = (e) => {
            const body = this.pointerTracker.activeBody;
            if (!body) return;

            body.isDragging = false;
            const history = this.pointerTracker.history;

            if (history.length >= 2) {
                const oldest = history[0];
                const newest = history[history.length - 1];
                const timeDiff = (newest.time - oldest.time) / 1000;

                if (timeDiff > 0.015) {
                    // Compute release velocity (pixels per frame in physics)
                    const vx = ((newest.x - oldest.x) / timeDiff) * 0.016;
                    const vy = ((newest.y - oldest.y) / timeDiff) * 0.016;

                    body.vx = Math.max(-30, Math.min(30, vx));
                    body.vy = Math.max(-30, Math.min(30, vy));

                    const speed = Math.hypot(body.vx, body.vy);
                    if (speed > 2 && window.soundEngine) {
                        const pan = (body.x / window.innerWidth) * 2 - 1;
                        window.soundEngine.playWhoosh(speed * 0.08, pan);
                    }
                }
            }

            this.pointerTracker.activeBody = null;
            this.pointerTracker.history = [];
        };

        document.addEventListener('pointerup', releasePointer);
        document.addEventListener('pointercancel', releasePointer);

        // Window action buttons
        document.addEventListener('click', (e) => {
            const btn = e.target.closest('.ss4-win-btn');
            if (!btn) return;
            const action = btn.dataset.action;
            const id = btn.dataset.id;

            switch (action) {
                case 'close':
                    this.closeWindow(id);
                    break;
                case 'min':
                    this.minimizeWindow(id);
                    break;
                case 'max':
                    this.toggleMaximize(id);
                    break;
                case 'thrust':
                    this.pulseThrust(id);
                    break;
            }
        });
    }

    updateDockState() {
        if (window.updateDockIndicators) {
            window.updateDockIndicators();
        }
    }
}

window.wm = new SS4WindowManager();
