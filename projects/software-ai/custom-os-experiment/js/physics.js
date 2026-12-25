/**
 * SS4 Studios Zero-Gravity Physics Engine
 * Handles momentum, zero-g floating oscillations, banking rotation,
 * elastic boundary collisions, and orbital drift.
 */
class ZeroGravityPhysics {
    constructor() {
        this.gravity = 0;             // 0 for true Zero-G, configurable via Control Deck
        this.damping = 0.985;         // Zero-G vacuum/air resistance
        this.restitution = 0.65;      // Bounce elasticity
        this.floatAmplitude = 4;      // Micro-levitation amplitude in pixels
        this.floatFrequency = 0.0018; // Micro-levitation speed
        this.bankingFactor = 0.025;   // Tilt angle per unit of horizontal velocity
        this.maxVelocity = 40;        // Velocity clamp
        this.snapToGrid = false;
        this.orbitMode = false;
        this.orbitSpeed = 0.0005;

        this.bodies = [];             // Registered window physics bodies
        this.lastTime = performance.now();
        this.fps = 60;
        this.frameCount = 0;
        this.fpsLastCheck = performance.now();
    }

    registerBody(id, element, initialX, initialY, width, height) {
        const body = {
            id,
            element,
            x: initialX,
            y: initialY,
            vx: (Math.random() - 0.5) * 1.5, // Subtle initial drift
            vy: (Math.random() - 0.5) * 1.5,
            rotation: 0,
            vRot: 0,
            width,
            height,
            isDragging: false,
            floatSeed: Math.random() * 1000,
            dragHistory: [],
            isMaximized: false,
            isMinimized: false
        };
        this.bodies.push(body);
        return body;
    }

    unregisterBody(id) {
        this.bodies = this.bodies.filter(b => b.id !== id);
    }

    getBody(id) {
        return this.bodies.find(b => b.id === id);
    }

    applyImpulse(id, fx, fy) {
        const body = this.getBody(id);
        if (body && !body.isMaximized) {
            body.vx += fx;
            body.vy += fy;
            if (window.soundEngine) {
                const screenX = body.x + body.width / 2;
                const pan = (screenX / window.innerWidth) * 2 - 1;
                window.soundEngine.playWhoosh(Math.hypot(fx, fy) * 0.1, pan);
            }
        }
    }

    update(currentTime) {
        const dt = Math.min((currentTime - this.lastTime) / 1000, 0.1);
        this.lastTime = currentTime;

        // Measure FPS
        this.frameCount++;
        if (currentTime - this.fpsLastCheck >= 500) {
            this.fps = Math.round((this.frameCount * 1000) / (currentTime - this.fpsLastCheck));
            this.frameCount = 0;
            this.fpsLastCheck = currentTime;
        }

        const screenW = window.innerWidth;
        const screenH = window.innerHeight;
        const topBarHeight = 42;
        const dockHeight = 70;

        for (const body of this.bodies) {
            if (body.isMinimized || body.isMaximized) continue;

            if (body.isDragging) {
                // Tracking velocity through pointer move history in window manager
                continue;
            }

            // Orbital mode simulation
            if (this.orbitMode) {
                const cx = screenW / 2;
                const cy = screenH / 2;
                const dx = (body.x + body.width / 2) - cx;
                const dy = (body.y + body.height / 2) - cy;
                const dist = Math.max(80, Math.hypot(dx, dy));
                // Tangential orbital velocity
                const orbitAccX = (-dy / dist) * this.orbitSpeed * 100;
                const orbitAccY = (dx / dist) * this.orbitSpeed * 100;
                body.vx += orbitAccX;
                body.vy += orbitAccY;
            }

            // Apply gravity
            body.vy += this.gravity * 9.8 * dt * 20;

            // Velocity damping (inertia decay)
            body.vx *= this.damping;
            body.vy *= this.damping;

            // Clamp max velocity
            body.vx = Math.max(-this.maxVelocity, Math.min(this.maxVelocity, body.vx));
            body.vy = Math.max(-this.maxVelocity, Math.min(this.maxVelocity, body.vy));

            // Stop ultra-low jitter
            if (Math.abs(body.vx) < 0.01) body.vx = 0;
            if (Math.abs(body.vy) < 0.01) body.vy = 0;

            // Update position
            body.x += body.vx;
            body.y += body.vy;

            // Natural zero-gravity banking tilt based on lateral velocity
            const targetRotation = Math.max(-12, Math.min(12, body.vx * this.bankingFactor * 10));
            body.rotation += (targetRotation - body.rotation) * 0.1;

            // Screen boundary collision checks (Elastic Bounce)
            let bounced = false;
            let impactForce = 0;

            // Left edge
            if (body.x < 10) {
                body.x = 10;
                impactForce = Math.abs(body.vx);
                body.vx = -body.vx * this.restitution;
                bounced = true;
            }
            // Right edge
            if (body.x + body.width > screenW - 10) {
                body.x = screenW - 10 - body.width;
                impactForce = Math.abs(body.vx);
                body.vx = -body.vx * this.restitution;
                bounced = true;
            }
            // Top edge (under top bar)
            if (body.y < topBarHeight + 10) {
                body.y = topBarHeight + 10;
                impactForce = Math.abs(body.vy);
                body.vy = -body.vy * this.restitution;
                bounced = true;
            }
            // Bottom edge (above dock)
            if (body.y + body.height > screenH - dockHeight) {
                body.y = screenH - dockHeight - body.height;
                impactForce = Math.abs(body.vy);
                body.vy = -body.vy * this.restitution;
                bounced = true;
            }

            if (bounced && impactForce > 2.0 && window.soundEngine) {
                window.soundEngine.playBounce(impactForce);
            }

            // Zero-gravity sinusoidal micro-oscillation
            const floatOffset = Math.sin((currentTime * this.floatFrequency) + body.floatSeed) * this.floatAmplitude;

            // Apply transforms to DOM
            this.renderTransform(body, floatOffset);
        }
    }

    renderTransform(body, floatOffset = 0) {
        if (!body.element) return;
        const totalY = body.y + floatOffset;
        body.element.style.transform = `translate3d(${body.x}px, ${totalY}px, 0) rotate(${body.rotation}deg)`;
    }
}

window.physicsEngine = new ZeroGravityPhysics();
