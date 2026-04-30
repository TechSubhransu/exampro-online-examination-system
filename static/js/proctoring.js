/**
 * proctoring.js
 * ─────────────────────────────────────────────────
 * Browser-based exam proctoring:
 *   1. Webcam access via getUserMedia
 *   2. Tab switch detection (visibilitychange)
 *   3. Window blur detection
 *   4. Camera disabled detection
 *   5. Warning tracking → auto-submit after 3 warnings
 *
 * Requires EXAM_CONFIG to be defined:
 *   - attemptId
 *   - csrfToken
 *   - reportWarningUrl
 *   - submitUrl
 */

(function () {
    'use strict';

    if (typeof EXAM_CONFIG === 'undefined') return;

    const config = EXAM_CONFIG;
    let warningCount = 0;
    const maxWarnings = 3;
    let isLocked = false;

    const warningDisplay = document.getElementById('warningCount');
    const cameraBox = document.getElementById('cameraBox');
    const webcamFeed = document.getElementById('webcamFeed');
    const lockOverlay = document.getElementById('lockOverlay');

    // ── Webcam Setup ─────────────────────────────────

    async function initWebcam() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                video: { width: 320, height: 240, facingMode: 'user' },
                audio: false,
            });
            webcamFeed.srcObject = stream;
            console.log('[Proctoring] Webcam initialized.');

            // Monitor if stream tracks end (camera disconnected)
            stream.getVideoTracks().forEach(track => {
                track.addEventListener('ended', () => {
                    reportWarning('camera_off', 'Camera was disconnected or disabled.');
                });
            });
        } catch (err) {
            console.error('[Proctoring] Webcam access denied:', err);
            reportWarning('camera_off', 'Webcam access was denied by the user.');
        }
    }

    // ── Warning Reporting ────────────────────────────

    /**
     * Report a proctoring violation to the backend.
     * @param {string} warningType - tab_switch | window_blur | camera_off | face_not_detected
     * @param {string} details - Description of the violation
     */
    async function reportWarning(warningType, details) {
        if (isLocked) return;

        warningCount++;
        warningDisplay.textContent = warningCount;

        // Visual feedback
        showWarningToast(warningType, details);
        cameraBox.classList.add('warning');
        setTimeout(() => cameraBox.classList.remove('warning'), 3000);

        try {
            const response = await fetch(config.reportWarningUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': config.csrfToken,
                },
                body: JSON.stringify({
                    attempt_id: config.attemptId,
                    warning_type: warningType,
                    details: details || '',
                }),
            });

            const data = await response.json();

            if (data.status === 'auto_submitted') {
                lockExam();
            }
        } catch (err) {
            console.error('[Proctoring] Failed to report warning:', err);
        }

        // Client-side check too (in case network fails)
        if (warningCount >= maxWarnings) {
            lockExam();
        }
    }

    // ── Tab Switch Detection ─────────────────────────

    document.addEventListener('visibilitychange', () => {
        if (document.hidden && !isLocked) {
            reportWarning('tab_switch', 'Student switched to another tab.');
        }
    });

    // ── Window Blur Detection ────────────────────────

    window.addEventListener('blur', () => {
        if (!isLocked) {
            reportWarning('window_blur', 'Student switched away from the exam window.');
        }
    });

    // ── Periodic Camera Check ────────────────────────

    let cameraCheckInterval = setInterval(() => {
        if (isLocked) {
            clearInterval(cameraCheckInterval);
            return;
        }

        if (webcamFeed && webcamFeed.srcObject) {
            const tracks = webcamFeed.srcObject.getVideoTracks();
            if (tracks.length === 0 || !tracks[0].enabled || tracks[0].readyState === 'ended') {
                reportWarning('camera_off', 'Camera feed is unavailable.');
            }
        }
    }, 30000); // Check every 30 seconds

    // ── Warning Toast ────────────────────────────────

    function showWarningToast(type, details) {
        const typeLabels = {
            'tab_switch': 'Tab Switch Detected',
            'window_blur': 'Window Focus Lost',
            'camera_off': 'Camera Disabled',
            'face_not_detected': 'Face Not Detected',
        };

        const remaining = maxWarnings - warningCount;
        const toast = document.createElement('div');
        toast.className = 'proctoring-warning-toast';
        toast.innerHTML = `
            <div>
                <i class="bi bi-exclamation-triangle me-2"></i>
                <strong>${typeLabels[type] || 'Warning'}</strong>
            </div>
            <div class="mt-1 small" style="opacity:0.9;">
                ${remaining > 0 ? remaining + ' warning(s) remaining' : 'Exam will be auto-submitted!'}
            </div>
        `;

        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 4000);
    }

    // ── Lock Exam ────────────────────────────────────

    function lockExam() {
        isLocked = true;

        // Stop webcam
        if (webcamFeed && webcamFeed.srcObject) {
            webcamFeed.srcObject.getTracks().forEach(t => t.stop());
        }

        // Show overlay
        if (lockOverlay) {
            lockOverlay.style.display = 'flex';
        }

        // Disable all form inputs
        document.querySelectorAll('input, button, select, textarea').forEach(el => {
            if (!el.closest('#lockOverlay')) {
                el.disabled = true;
            }
        });

        cameraBox.classList.add('danger');
    }

    // ── Save Answer (global function used by template) ──

    window.saveAnswer = async function (questionId, optionId) {
        if (isLocked) return;

        try {
            const response = await fetch(config.saveAnswerUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': config.csrfToken,
                },
                body: JSON.stringify({
                    question_id: questionId,
                    option_id: optionId,
                }),
            });

            const data = await response.json();
            if (data.status === 'saved') {
                // Mark question as answered visually
                const card = document.getElementById(`question-${questionId}`);
                if (card) card.classList.add('answered');
            }
        } catch (err) {
            console.error('[Exam] Failed to save answer:', err);
        }
    };

    // ── Prevent Right-Click & Copy ───────────────────

    document.addEventListener('contextmenu', e => e.preventDefault());
    document.addEventListener('copy', e => e.preventDefault());
    document.addEventListener('cut', e => e.preventDefault());

    // ── Initialize ───────────────────────────────────

    initWebcam();

    console.log('[Proctoring] System initialized. Max warnings:', maxWarnings);
})();
