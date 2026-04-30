/**
 * exam_timer.js
 * ─────────────────────────────────────────────────
 * Manages the exam countdown timer.
 * Auto-submits the exam when time runs out.
 *
 * Requires EXAM_CONFIG to be defined:
 *   - remainingSeconds
 *   - submitUrl
 *   - csrfToken
 */

(function () {
    'use strict';

    if (typeof EXAM_CONFIG === 'undefined') return;

    let remaining = EXAM_CONFIG.remainingSeconds;
    const timerDisplay = document.getElementById('timerDisplay');
    const timerContainer = document.getElementById('examTimer');

    /**
     * Format seconds into HH:MM:SS or MM:SS display
     */
    function formatTime(totalSeconds) {
        const hours = Math.floor(totalSeconds / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        const seconds = totalSeconds % 60;

        const pad = n => String(n).padStart(2, '0');

        if (hours > 0) {
            return `${pad(hours)}:${pad(minutes)}:${pad(seconds)}`;
        }
        return `${pad(minutes)}:${pad(seconds)}`;
    }

    /**
     * Update the timer display and check for expiry
     */
    function tick() {
        if (remaining <= 0) {
            timerDisplay.textContent = '00:00';
            autoSubmitTimeout();
            return;
        }

        timerDisplay.textContent = formatTime(remaining);

        // Visual warnings
        if (remaining <= 60) {
            timerContainer.classList.remove('warning');
            timerContainer.classList.add('danger');
        } else if (remaining <= 300) {
            timerContainer.classList.add('warning');
        }

        remaining--;
    }

    /**
     * Auto-submit the exam when the timer reaches zero
     */
    function autoSubmitTimeout() {
        // Submit via form POST
        const form = document.getElementById('submitForm');
        if (form) {
            // Remove the confirm prompt for auto-submit
            const btn = form.querySelector('button[type="submit"]');
            if (btn) btn.removeAttribute('onclick');
            form.submit();
        }
    }

    // Start the timer
    tick(); // Immediate first tick
    setInterval(tick, 1000);
})();
