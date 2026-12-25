/**
 * SS4 Studios Cinematic Startup & Diagnostic Bootloader
 */
class SS4Bootloader {
    constructor() {
        this.bootContainer = null;
        this.bootComplete = false;
    }

    start(onComplete) {
        this.bootContainer = document.getElementById('boot-overlay');
        const logBox = document.getElementById('boot-log');
        const startBtn = document.getElementById('boot-start-btn');
        const skipBtn = document.getElementById('boot-skip-btn');

        const bootLines = [
            "[  0.000000] SS4 QUANTUM BIOS v4.8.2 INITIALIZING...",
            "[  0.041203] DETECTED ARCH: x86_64 / ARM64 HYBRID PLATFORM",
            "[  0.098451] CPU CORE CLOCKS LOCKED @ 4.80 GHz",
            "[  0.154210] CHECKING 32768MB QUANTUM COHERENT RAM... OK",
            "[  0.210492] INITIALIZING VULKAN 120Hz HARDWARE COMPOSITOR... OK",
            "[  0.301984] LOADING ZERO-GRAVITY 6-DOF INERTIAL KERNEL... OK",
            "[  0.412850] CALIBRATING SPATIAL 3D AUDIO SYNTHESIS BUS... OK",
            "[  0.523910] REGISTERING SS4 STUDIOS USERLAND WORKSPACE SUBSYSTEMS...",
            "[  0.640192] ESTABLISHING ORBITAL TELEMETRY LINK... LOCKED",
            "[  0.781200] ZERO-GRAVITY OS READY. ALL SUBSYSTEMS NOMINAL."
        ];

        let index = 0;
        const printNextLine = () => {
            if (this.bootComplete) return;
            if (index < bootLines.length) {
                const line = document.createElement('div');
                line.className = 'boot-text-line';
                line.innerText = bootLines[index];
                logBox.appendChild(line);
                logBox.scrollTop = logBox.scrollHeight;
                index++;
                setTimeout(printNextLine, 120 + Math.random() * 80);
            } else {
                startBtn.classList.remove('hidden');
                startBtn.focus();
            }
        };

        setTimeout(printNextLine, 300);

        const finishBoot = () => {
            if (this.bootComplete) return;
            this.bootComplete = true;

            if (window.soundEngine) {
                window.soundEngine.init();
                window.soundEngine.playBootSequence();
            }

            this.bootContainer.classList.add('fade-out');
            setTimeout(() => {
                this.bootContainer.style.display = 'none';
                if (onComplete) onComplete();
            }, 800);
        };

        startBtn.addEventListener('click', finishBoot);
        skipBtn.addEventListener('click', finishBoot);
        document.addEventListener('keydown', (e) => {
            if (!this.bootComplete && startBtn && !startBtn.classList.contains('hidden')) {
                finishBoot();
            }
        });
    }
}

window.bootloader = new SS4Bootloader();
