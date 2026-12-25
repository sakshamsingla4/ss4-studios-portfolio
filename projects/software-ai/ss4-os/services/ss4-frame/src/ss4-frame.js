// =============================================================================
// ss4-frame.js: Lightweight Reactive HUD Widget Engine for SS4 OS
// Copyright (c) 2026 SS4 Studios. All rights reserved.
// =============================================================================

class SS4Frame {
    constructor(containerId, options = {}) {
        this.container = document.getElementById(containerId);
        this.realm = options.realm || 'nexus';
        this.reducedEffects = options.reducedEffects || false;
    }

    renderHUDCard(title, value, unit, icon) {
        return `
            <div class="ss4-card ss4-realm-${this.realm}">
                <div class="ss4-card-header">
                    <span class="ss4-card-icon">${icon}</span>
                    <span class="ss4-card-title">${title}</span>
                </div>
                <div class="ss4-card-body">
                    <span class="ss4-card-value">${value}</span>
                    <span class="ss4-card-unit">${unit}</span>
                </div>
                <div class="ss4-progress-bar">
                    <div class="ss4-progress-fill" style="width: ${Math.min(value, 100)}%;"></div>
                </div>
            </div>
        `;
    }
}
window.SS4Frame = SS4Frame;
