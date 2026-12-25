/**
 * SS4 Studios Core Applications Suite
 * 1. SS4 Command Core (Terminal)
 * 2. SS4 Telemetry Monitor (Live Radar & Diagnostics)
 * 3. SS4 Workspace (Sci-Fi Code & Project Hub)
 * 4. Zero-G Control Deck (Physics & Compositor Tuner)
 */

const SS4Apps = {
    // ----------------------------------------------------
    // 1. SS4 Command Core (Terminal)
    // ----------------------------------------------------
    openTerminal() {
        const id = 'terminal';
        const html = `
            <div class="terminal-container">
                <div class="terminal-banner">
                    ====================================================<br>
                    SS4 STUDIOS COMMAND CORE v4.8.2 [KERNEL: QUANTUM-RT]<br>
                    ARCH: x86_64 / ARM64 • COMPOSITOR: 120Hz HARDWARE ACCEL<br>
                    Type 'help' for available system commands.<br>
                    ====================================================
                </div>
                <div class="terminal-output" id="term-output"></div>
                <div class="terminal-prompt-line">
                    <span class="prompt-symbol">ss4@zero-g:~$</span>
                    <input type="text" class="terminal-input" id="term-input" autofocus autocomplete="off" spellcheck="false">
                </div>
            </div>
        `;

        const win = window.wm.createWindow({
            id,
            title: 'SS4 COMMAND CORE // TERMINAL',
            width: 580,
            height: 380,
            icon: '❯_',
            contentHtml: html
        });

        setTimeout(() => {
            const input = document.getElementById('term-input');
            const output = document.getElementById('term-output');
            if (!input || input.dataset.bound) return;
            input.dataset.bound = "true";

            input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    const cmd = input.value.trim();
                    input.value = '';
                    if (!cmd) return;

                    const line = document.createElement('div');
                    line.className = 'term-line';
                    line.innerHTML = `<span class="prompt-symbol">ss4@zero-g:~$</span> ${cmd}`;
                    output.appendChild(line);

                    const res = SS4Apps.executeTerminalCommand(cmd);
                    if (res) {
                        const resLine = document.createElement('div');
                        resLine.className = 'term-result';
                        resLine.innerHTML = res;
                        output.appendChild(resLine);
                    }

                    if (window.soundEngine) window.soundEngine.playClick();
                    output.scrollTop = output.scrollHeight;
                }
            });
        }, 50);

        return win;
    },

    executeTerminalCommand(cmdText) {
        const parts = cmdText.split(' ');
        const cmd = parts[0].toLowerCase();
        const args = parts.slice(1);

        switch (cmd) {
            case 'help':
                return `
Available commands:
  • <span class="hl">sysinfo</span>           : Display hardware architecture and kernel status
  • <span class="hl">gravity &lt;val&gt;</span>     : Adjust gravity field (-1.0 to 2.0, default 0)
  • <span class="hl">orbit &lt;on|off&gt;</span>     : Toggle zero-g orbital drift mechanics
  • <span class="hl">theme &lt;name&gt;</span>      : Switch theme (cyan, amber, matrix, violet, crimson)
  • <span class="hl">thrust [val]</span>        : Trigger instantaneous micro-thrust impulse
  • <span class="hl">warp</span>                : Engage hyperspace compositor particle surge
  • <span class="hl">ps</span>                  : List active floating windows & coordinates
  • <span class="hl">launch &lt;app&gt;</span>       : Launch (telemetry, workspace, deck, terminal)
  • <span class="hl">clear</span>               : Purge terminal display buffer
  • <span class="hl">whoami</span>              : Print session security credentials
`;

            case 'sysinfo':
                return `
[SYSTEM TELEMETRY]
OS: SS4 Studios Custom OS (Sci-Fi Edition)
Kernel: Hybrid Microkernel with Lock-Free Compositor Ring
Target Architectures: x86_64, AArch64 (ARM64)
Display Server: Hardware Compositor @ ${window.physicsEngine.fps} FPS
Physics Pipeline: 6-DOF Zero-Gravity Inertial Integrator
Audio Server: Spatial 3D Procedural Synth Pipeline (PipeWire / WebAudio)
Status: OPTIMAL • ZERO-G STABILIZATION ACTIVE
`;

            case 'gravity':
                if (args.length > 0) {
                    const g = parseFloat(args[0]);
                    if (!isNaN(g)) {
                        window.physicsEngine.gravity = g;
                        const slider = document.getElementById('deck-gravity');
                        if (slider) slider.value = g;
                        const label = document.getElementById('deck-gravity-val');
                        if (label) label.innerText = g.toFixed(2);
                        return `Gravity field calibrated to <span class="hl">${g.toFixed(2)} G</span>.`;
                    }
                }
                return `Current gravity: <span class="hl">${window.physicsEngine.gravity.toFixed(2)} G</span>.`;

            case 'orbit':
                if (args[0] === 'on' || args[0] === '1') {
                    window.physicsEngine.orbitMode = true;
                    return `Orbital gravity mode <span class="hl">ENGAGED</span>. Windows now orbit the central node.`;
                } else if (args[0] === 'off' || args[0] === '0') {
                    window.physicsEngine.orbitMode = false;
                    return `Orbital gravity mode <span class="hl">DISENGAGED</span>. Standard inertial drift restored.`;
                }
                return `Usage: orbit on | orbit off (Currently: ${window.physicsEngine.orbitMode ? 'ON' : 'OFF'})`;

            case 'theme':
                if (['cyan', 'amber', 'matrix', 'violet', 'crimson'].includes(args[0])) {
                    document.body.dataset.theme = args[0];
                    return `Color scheme shifted to <span class="hl">${args[0].toUpperCase()}</span>.`;
                }
                return `Available themes: cyan, amber, matrix, violet, crimson.`;

            case 'thrust':
                const force = args[0] ? parseFloat(args[0]) : 25;
                window.physicsEngine.bodies.forEach(b => {
                    window.physicsEngine.applyImpulse(b.id, (Math.random() - 0.5) * force, (Math.random() - 0.5) * force);
                });
                return `Micro-thruster pulse fired across all active bodies (${force} N).`;

            case 'warp':
                if (window.triggerWarpEffect) {
                    window.triggerWarpEffect();
                    return `<span class="hl">WARP PULSE ENGAGED. Accelerating visual field...</span>`;
                }
                return `Compositor warp pipeline ready.`;

            case 'ps':
                let str = `ACTIVE PROCESSES & WINDOW BODIES:<br>`;
                window.physicsEngine.bodies.forEach(b => {
                    str += `  [ID: ${b.id.padEnd(10)}] POS: (${Math.round(b.x)}, ${Math.round(b.y)}) VEL: (${b.vx.toFixed(1)}, ${b.vy.toFixed(1)})<br>`;
                });
                return str;

            case 'launch':
                if (args[0] === 'telemetry') SS4Apps.openTelemetry();
                else if (args[0] === 'workspace') SS4Apps.openWorkspace();
                else if (args[0] === 'deck') SS4Apps.openPhysicsDeck();
                else if (args[0] === 'terminal') SS4Apps.openTerminal();
                else return `Unknown module. Available: telemetry, workspace, deck, terminal`;
                return `Spawning module '${args[0]}' into zero-gravity space.`;

            case 'clear':
                setTimeout(() => {
                    const out = document.getElementById('term-output');
                    if (out) out.innerHTML = '';
                }, 10);
                return null;

            case 'whoami':
                return `OPERATOR: SS4_COMMANDER // CLEARANCE: LEVEL-9 (OVERRIDE)`;

            default:
                return `<span class="err">Command '${cmd}' not recognized. Type 'help' for available directives.</span>`;
        }
    },

    // ----------------------------------------------------
    // 2. SS4 Telemetry Monitor
    // ----------------------------------------------------
    openTelemetry() {
        const id = 'telemetry';
        const html = `
            <div class="telemetry-grid">
                <div class="telemetry-panel">
                    <div class="panel-header">ORBITAL SPACE RADAR</div>
                    <canvas id="radar-canvas" width="220" height="220" class="radar-display"></canvas>
                    <div class="radar-status">TRACKING: <span id="radar-count">0</span> ZERO-G OBJECTS</div>
                </div>
                <div class="telemetry-panel">
                    <div class="panel-header">HARDWARE TELEMETRY & COMPOSITOR</div>
                    <div class="metric-row">
                        <span>FPS (120Hz Target):</span>
                        <span class="metric-val hl" id="fps-readout">--</span>
                    </div>
                    <div class="metric-bar-bg"><div class="metric-bar-fill" id="fps-bar" style="width: 80%;"></div></div>
                    
                    <div class="metric-row">
                        <span>QUANTUM CPU CORE:</span>
                        <span class="metric-val" id="cpu-readout">24%</span>
                    </div>
                    <div class="metric-bar-bg"><div class="metric-bar-fill" id="cpu-bar" style="width: 24%;"></div></div>

                    <div class="metric-row">
                        <span>ZERO-G MEMORY FLUX:</span>
                        <span class="metric-val" id="mem-readout">1.42 GB</span>
                    </div>
                    <div class="metric-bar-bg"><div class="metric-bar-fill" id="mem-bar" style="width: 45%;"></div></div>

                    <div class="metric-row">
                        <span>THERMAL INTEGRITY:</span>
                        <span class="metric-val" id="thermal-readout">38.4 °C</span>
                    </div>
                    <div class="metric-bar-bg"><div class="metric-bar-fill" id="thermal-bar" style="width: 38%;"></div></div>
                </div>
            </div>
        `;

        const win = window.wm.createWindow({
            id,
            title: 'SS4 QUANTUM TELEMETRY // 120Hz RADAR',
            width: 530,
            height: 330,
            icon: '⌖',
            contentHtml: html
        });

        // Initialize radar and metric loop
        setTimeout(() => {
            SS4Apps.startRadarSweep();
        }, 50);

        return win;
    },

    startRadarSweep() {
        const canvas = document.getElementById('radar-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        let angle = 0;

        const draw = () => {
            if (!document.getElementById('radar-canvas')) return;

            const w = canvas.width;
            const h = canvas.height;
            const cx = w / 2;
            const cy = h / 2;
            const r = Math.min(cx, cy) - 10;

            // Clear with slight trail
            ctx.fillStyle = 'rgba(5, 12, 22, 0.25)';
            ctx.fillRect(0, 0, w, h);

            // Concentric rings
            ctx.strokeStyle = 'rgba(0, 243, 255, 0.25)';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.arc(cx, cy, r * 0.33, 0, Math.PI * 2);
            ctx.arc(cx, cy, r * 0.66, 0, Math.PI * 2);
            ctx.arc(cx, cy, r, 0, Math.PI * 2);
            ctx.stroke();

            // Crosshairs
            ctx.beginPath();
            ctx.moveTo(cx, cy - r); ctx.lineTo(cx, cy + r);
            ctx.moveTo(cx - r, cy); ctx.lineTo(cx + r, cy);
            ctx.stroke();

            // Radar sweep line
            angle += 0.04;
            const sweepX = cx + Math.cos(angle) * r;
            const sweepY = cy + Math.sin(angle) * r;

            const grad = ctx.createLinearGradient(cx, cy, sweepX, sweepY);
            grad.addColorStop(0, 'rgba(0, 243, 255, 0.8)');
            grad.addColorStop(1, 'rgba(0, 243, 255, 0.0)');

            ctx.strokeStyle = grad;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(cx, cy);
            ctx.lineTo(sweepX, sweepY);
            ctx.stroke();

            // Plot floating windows onto radar
            const bodies = window.physicsEngine.bodies;
            const countEl = document.getElementById('radar-count');
            if (countEl) countEl.innerText = bodies.length;

            bodies.forEach(b => {
                const normX = (b.x / window.innerWidth) * 2 - 1;
                const normY = (b.y / window.innerHeight) * 2 - 1;
                const radarObjX = cx + normX * (r * 0.85);
                const radarObjY = cy + normY * (r * 0.85);

                ctx.fillStyle = '#00f3ff';
                ctx.shadowColor = '#00f3ff';
                ctx.shadowBlur = 8;
                ctx.beginPath();
                ctx.arc(radarObjX, radarObjY, 3.5, 0, Math.PI * 2);
                ctx.fill();
                ctx.shadowBlur = 0;
            });

            // Update telemetry metrics
            const fpsEl = document.getElementById('fps-readout');
            const fpsBar = document.getElementById('fps-bar');
            if (fpsEl && fpsBar) {
                const fps = window.physicsEngine.fps;
                fpsEl.innerText = `${fps} FPS`;
                fpsBar.style.width = `${Math.min(100, (fps / 120) * 100)}%`;
            }

            requestAnimationFrame(draw);
        };

        requestAnimationFrame(draw);
    },

    // ----------------------------------------------------
    // 3. SS4 Workspace (Code Hub)
    // ----------------------------------------------------
    openWorkspace() {
        const id = 'workspace';
        const html = `
            <div class="workspace-container">
                <div class="workspace-tabs">
                    <button class="ws-tab active" data-file="kernel">quantum_kernel.rs</button>
                    <button class="ws-tab" data-file="physics">zero_gravity_physics.c</button>
                    <button class="ws-tab" data-file="shader">hologram_120hz.glsl</button>
                    <button class="ws-run-btn" id="ws-compile-btn">⚡ COMPILE & LINK</button>
                </div>
                <div class="workspace-editor-wrap">
                    <textarea class="workspace-editor" id="ws-code-area" spellcheck="false"></textarea>
                </div>
                <div class="workspace-console" id="ws-console">
                    [SS4 TOOLCHAIN READY] Target: x86_64-unknown-none / aarch64-ss4-kernel
                </div>
            </div>
        `;

        const win = window.wm.createWindow({
            id,
            title: 'SS4 WORKSPACE // SYSTEMS DEV HUB',
            width: 620,
            height: 400,
            icon: '⚡',
            contentHtml: html
        });

        const files = {
            kernel: `// SS4 Studios Custom OS - Quantum Microkernel
#![no_std]
#![no_main]

use core::sync::atomic::{AtomicU64, Ordering};

pub struct ZeroGravityCompositorRing {
    pub frame_budget_us: u32, // 8333us for 120Hz
    pub orbital_active: bool,
}

#[no_mangle]
pub extern "C" fn _start() -> ! {
    ss4_telemetry::init_spatial_bus();
    ss4_display::configure_drm_120hz_vulkan();
    
    loop {
        // Zero-G Physics Tick
        ss4_physics::integrate_forces(0.0083);
        ss4_compositor::swap_buffers();
    }
}`,
            physics: `/* SS4 Studios Zero-G Inertial Dynamics Matrix */
#include <ss4/physics.h>
#include <math.h>

void ss4_integrate_zero_g(RigidBody* body, float dt, float damping) {
    body->x += body->vx * dt;
    body->y += body->vy * dt;
    
    // Inertial velocity decay in vacuum
    body->vx *= damping;
    body->vy *= damping;
    
    // Elastic bounds reflection
    if (body->x < 0 || body->x > SCREEN_WIDTH) {
        body->vx = -body->vx * 0.72f;
        ss4_audio_emit_spatial_bounce(body->x, body->y);
    }
}`,
            shader: `// SS4 Holographic Chromatic Aberration & Scanlines
#version 450
layout(location = 0) in vec2 fragCoord;
layout(location = 0) out vec4 fragColor;

uniform float u_time;
uniform sampler2D u_compositor_buffer;

void main() {
    vec2 uv = fragCoord;
    float scanline = sin(uv.y * 700.0 + u_time * 5.0) * 0.04;
    
    // Holographic chromatic shift
    float r = texture(u_compositor_buffer, uv + vec2(0.0015, 0.0)).r;
    float g = texture(u_compositor_buffer, uv).g;
    float b = texture(u_compositor_buffer, uv - vec2(0.0015, 0.0)).b;
    
    fragColor = vec4(r, g, b, 1.0) - scanline;
}`
        };

        setTimeout(() => {
            const editor = document.getElementById('ws-code-area');
            const cons = document.getElementById('ws-console');
            const runBtn = document.getElementById('ws-compile-btn');
            if (editor) editor.value = files.kernel;

            document.querySelectorAll('.ws-tab').forEach(tab => {
                tab.addEventListener('click', (e) => {
                    document.querySelectorAll('.ws-tab').forEach(t => t.classList.remove('active'));
                    e.target.classList.add('active');
                    const file = e.target.dataset.file;
                    if (editor && files[file]) editor.value = files[file];
                    if (window.soundEngine) window.soundEngine.playClick();
                });
            });

            if (runBtn) {
                runBtn.addEventListener('click', () => {
                    if (window.soundEngine) window.soundEngine.playBootSequence();
                    cons.innerHTML = `<span class="hl">> [BUILDING]: Compiling AST for target AArch64/x86_64...</span><br>> Compiling LLVM bitcode...<br>> Linking Zero-Gravity Compositor & Physics Core...<br><span style="color:#00ffaa;">✓ [SUCCESS]: Binary linked in 32ms. Compositor synced @ 120Hz.</span>`;
                });
            }
        }, 50);

        return win;
    },

    // ----------------------------------------------------
    // 4. Zero-G Control Deck (Physics Tuner)
    // ----------------------------------------------------
    openPhysicsDeck() {
        const id = 'deck';
        const p = window.physicsEngine;
        const html = `
            <div class="deck-container">
                <div class="deck-row">
                    <label>Gravity Vector (G):</label>
                    <input type="range" id="deck-gravity" min="-1" max="2" step="0.05" value="${p.gravity}">
                    <span id="deck-gravity-val" class="deck-val">${p.gravity.toFixed(2)}</span>
                </div>
                <div class="deck-row">
                    <label>Inertia Damping (Air/Vacuum):</label>
                    <input type="range" id="deck-damping" min="0.92" max="0.999" step="0.001" value="${p.damping}">
                    <span id="deck-damping-val" class="deck-val">${p.damping.toFixed(3)}</span>
                </div>
                <div class="deck-row">
                    <label>Boundary Restitution (Bounce):</label>
                    <input type="range" id="deck-bounce" min="0.2" max="1.1" step="0.05" value="${p.restitution}">
                    <span id="deck-bounce-val" class="deck-val">${p.restitution.toFixed(2)}</span>
                </div>
                <div class="deck-row">
                    <label>Micro-Levitation Amplitude:</label>
                    <input type="range" id="deck-amp" min="0" max="15" step="1" value="${p.floatAmplitude}">
                    <span id="deck-amp-val" class="deck-val">${p.floatAmplitude}px</span>
                </div>
                <div class="deck-row">
                    <label>Zero-G Banking Tilt:</label>
                    <input type="range" id="deck-bank" min="0" max="0.08" step="0.005" value="${p.bankingFactor}">
                    <span id="deck-bank-val" class="deck-val">${p.bankingFactor.toFixed(3)}</span>
                </div>
                <div class="deck-button-grid">
                    <button class="deck-action-btn" id="deck-orbit-btn">ORBIT MODE: ${p.orbitMode ? 'ON' : 'OFF'}</button>
                    <button class="deck-action-btn" id="deck-burst-btn">⚡ ZERO-G IMPULSE BLAST</button>
                    <button class="deck-action-btn" id="deck-reset-btn">↺ RESET TO DEFAULT ZERO-G</button>
                </div>
            </div>
        `;

        const win = window.wm.createWindow({
            id,
            title: 'SS4 ZERO-G CONTROL DECK // PHYSICS TUNER',
            width: 480,
            height: 360,
            icon: '⚙',
            contentHtml: html
        });

        setTimeout(() => {
            const bindSlider = (id, prop, labelId, fmt) => {
                const el = document.getElementById(id);
                const lbl = document.getElementById(labelId);
                if (!el) return;
                el.addEventListener('input', (e) => {
                    const val = parseFloat(e.target.value);
                    window.physicsEngine[prop] = val;
                    if (lbl) lbl.innerText = fmt(val);
                });
            };

            bindSlider('deck-gravity', 'gravity', 'deck-gravity-val', v => v.toFixed(2));
            bindSlider('deck-damping', 'damping', 'deck-damping-val', v => v.toFixed(3));
            bindSlider('deck-bounce', 'restitution', 'deck-bounce-val', v => v.toFixed(2));
            bindSlider('deck-amp', 'floatAmplitude', 'deck-amp-val', v => `${v}px`);
            bindSlider('deck-bank', 'bankingFactor', 'deck-bank-val', v => v.toFixed(3));

            const orbitBtn = document.getElementById('deck-orbit-btn');
            if (orbitBtn) {
                orbitBtn.addEventListener('click', () => {
                    window.physicsEngine.orbitMode = !window.physicsEngine.orbitMode;
                    orbitBtn.innerText = `ORBIT MODE: ${window.physicsEngine.orbitMode ? 'ON' : 'OFF'}`;
                    if (window.soundEngine) window.soundEngine.playLock();
                });
            }

            const burstBtn = document.getElementById('deck-burst-btn');
            if (burstBtn) {
                burstBtn.addEventListener('click', () => {
                    window.physicsEngine.bodies.forEach(b => {
                        window.physicsEngine.applyImpulse(b.id, (Math.random() - 0.5) * 35, (Math.random() - 0.5) * 35);
                    });
                });
            }

            const resetBtn = document.getElementById('deck-reset-btn');
            if (resetBtn) {
                resetBtn.addEventListener('click', () => {
                    window.physicsEngine.gravity = 0;
                    window.physicsEngine.damping = 0.985;
                    window.physicsEngine.restitution = 0.65;
                    window.physicsEngine.floatAmplitude = 4;
                    window.physicsEngine.bankingFactor = 0.025;
                    window.physicsEngine.orbitMode = false;
                    SS4Apps.openPhysicsDeck(); // Re-render values
                    if (window.soundEngine) window.soundEngine.playLock();
                });
            }
        }, 50);

        return win;
    }
};

window.SS4Apps = SS4Apps;
