/**
 * Modern Touch Gamepad Overlay for RPG Maker MV & MZ
 * Features:
 * - Pointer events for immediate press / release (no release delay on action buttons)
 * - Click, touchmove, pointermove default suppression to prevent synthetic gestures & map clicks
 * - pointercancel and lostpointercapture handlers for robust gesture cancellation
 * - setPointerCapture on elements with window event listeners to prevent stuck buttons
 * - touch-action: none, -webkit-touch-callout: none, and preventDefault() on all interactive control areas
 * - Full multi-touch support via active pointer tracking map (diagonal run + button presses)
 * - RPG Maker MV / MZ Input engine state injection & repeat support (Input._onKeyDown / Input._onKeyUp)
 * - Latest button tracking with multi-button fallback
 * - Frame-safe key release to prevent dropped fast taps
 * - Instant toggle button (1 click) with localStorage persistence
 * - Complete screen pass-through for native touch events when disabled
 * - Safe area insets (notches, punch-holes, Android navigation bar)
 * - Audio .ogg resolution patch for Android
 */
(function() {
    'use strict';

    if (window._touchGamepadLoaded) return;
    window._touchGamepadLoaded = true;

    // Safety fallback: ensure AudioManager always requests .ogg on Android (MV & MZ)
    function patchAudio() {
        if (typeof AudioManager !== 'undefined') {
            AudioManager.audioFileExt = function() { return '.ogg'; };
        }
    }
    patchAudio();
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', patchAudio);
    }
    window.addEventListener('load', patchAudio);

    var KEYS = {
        UP: { code: 38, name: 'up' },
        DOWN: { code: 40, name: 'down' },
        LEFT: { code: 37, name: 'left' },
        RIGHT: { code: 39, name: 'right' },
        A: { code: 90, name: 'ok' },        // Z / Enter / OK
        B: { code: 88, name: 'escape' },    // X / Esc / Cancel
        RUN: { code: 16, name: 'shift' },   // Shift / Dash
        SKIP: { code: 17, name: 'control' } // Control / Fast Forward
    };

    var STORAGE_KEY = 'touch_gamepad_enabled';

    function haptic() {
        if (window.navigator && window.navigator.vibrate) {
            try { window.navigator.vibrate(12); } catch(e) {}
        }
    }

    // Pending key release queue to prevent dropped fast taps (< 16ms)
    var pendingReleases = {};

    function setKey(keyObj, isPressed) {
        if (!keyObj) return;

        // Cancel any pending deferred release for this key
        if (isPressed && pendingReleases[keyObj.name]) {
            if (typeof cancelAnimationFrame === 'function' && pendingReleases[keyObj.name].rafId) {
                cancelAnimationFrame(pendingReleases[keyObj.name].rafId);
            }
            if (pendingReleases[keyObj.name].timerId) {
                clearTimeout(pendingReleases[keyObj.name].timerId);
            }
            delete pendingReleases[keyObj.name];
        }

        // 1. RPG Maker MV / MZ Input engine state & repeat handlers
        if (window.Input) {
            if (isPressed) {
                if (typeof window.Input._onKeyDown === 'function') {
                    try {
                        window.Input._onKeyDown({
                            keyCode: keyObj.code,
                            preventDefault: function() {}
                        });
                    } catch (e) {}
                }
            } else {
                if (typeof window.Input._onKeyUp === 'function') {
                    try {
                        window.Input._onKeyUp({
                            keyCode: keyObj.code,
                            preventDefault: function() {}
                        });
                    } catch (e) {}
                }
            }

            if (window.Input._currentState) {
                window.Input._currentState[keyObj.name] = isPressed;
                if (isPressed) {
                    window.Input._latestButton = keyObj.name;
                } else if (window.Input._latestButton === keyObj.name) {
                    // Fall back to any other currently held button if available
                    var fallbackButton = null;
                    for (var k in window.Input._currentState) {
                        if (k !== keyObj.name && window.Input._currentState[k]) {
                            fallbackButton = k;
                            break;
                        }
                    }
                    window.Input._latestButton = fallbackButton;
                }
            }
        }

        // 2. Dispatch synthetic DOM KeyboardEvent for plugins listening on document/window
        var type = isPressed ? 'keydown' : 'keyup';
        var event;
        try {
            event = new KeyboardEvent(type, {
                keyCode: keyObj.code,
                which: keyObj.code,
                bubbles: true,
                cancelable: true
            });
        } catch (e) {
            event = document.createEvent('Event');
            event.initEvent(type, true, true);
        }

        try {
            Object.defineProperty(event, 'keyCode', { get: function() { return keyObj.code; } });
            Object.defineProperty(event, 'which', { get: function() { return keyObj.code; } });
            Object.defineProperty(event, 'key', { get: function() { return keyObj.name; } });
        } catch (e) {}

        document.dispatchEvent(event);
        window.dispatchEvent(event);
    }

    /**
     * Safely releases a key.
     * If the key was pressed and released within the same animation frame
     * before Input.update() had a chance to sample it (_previousState is still falsy),
     * defers the release by one frame so the RPG Maker engine never drops the tap.
     */
    function releaseKey(keyObj) {
        if (!keyObj) return;

        // Check if Input has processed the pressed state yet
        if (window.Input && window.Input._currentState && window.Input._previousState &&
            window.Input._currentState[keyObj.name] && !window.Input._previousState[keyObj.name]) {

            var releaseEntry = { rafId: null, timerId: null };
            var executeRelease = function() {
                delete pendingReleases[keyObj.name];
                setKey(keyObj, false);
            };

            if (typeof requestAnimationFrame === 'function') {
                releaseEntry.rafId = requestAnimationFrame(function() {
                    executeRelease();
                });
            } else {
                releaseEntry.timerId = setTimeout(executeRelease, 20);
            }
            pendingReleases[keyObj.name] = releaseEntry;
        } else {
            setKey(keyObj, false);
        }
    }

    function createGamepadUI() {
        var overlay = document.createElement('div');
        overlay.id = 'touch-gamepad-overlay';
        overlay.innerHTML =
            '<div class="gamepad-dpad-container" id="gamepad-dpad">' +
                '<div class="dpad-wrapper" id="dpad-wrapper">' +
                    '<svg class="dpad-svg" viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">' +
                        '<!-- White Cross Body with Black Border -->' +
                        '<path id="dpad-base" d="M 84 8 L 116 8 A 22 22 0 0 1 138 30 L 138 42 A 20 20 0 0 0 158 62 L 170 62 A 22 22 0 0 1 192 84 L 192 116 A 22 22 0 0 1 170 138 L 158 138 A 20 20 0 0 0 138 158 L 138 170 A 22 22 0 0 1 116 192 L 84 192 A 22 22 0 0 1 62 170 L 62 158 A 20 20 0 0 0 42 138 L 30 138 A 22 22 0 0 1 8 116 L 8 84 A 22 22 0 0 1 30 62 L 42 62 A 20 20 0 0 0 62 42 L 62 30 A 22 22 0 0 1 84 8 Z" fill="#ffffff" stroke="#111111" stroke-width="12" stroke-linejoin="round" />' +
                        '<!-- Interactive Arm Highlights -->' +
                        '<path id="hl-up" class="dpad-arm-hl" d="M 84 14 L 116 14 A 18 18 0 0 1 132 32 L 132 62 L 68 62 L 68 32 A 18 18 0 0 1 84 14 Z" fill="rgba(76, 175, 80, 0.55)" />' +
                        '<path id="hl-down" class="dpad-arm-hl" d="M 68 138 L 132 138 L 132 168 A 18 18 0 0 1 116 186 L 84 186 A 18 18 0 0 1 68 168 Z" fill="rgba(76, 175, 80, 0.55)" />' +
                        '<path id="hl-left" class="dpad-arm-hl" d="M 32 68 L 62 68 L 62 132 L 32 132 A 18 18 0 0 1 14 116 L 14 84 A 18 18 0 0 1 32 68 Z" fill="rgba(76, 175, 80, 0.55)" />' +
                        '<path id="hl-right" class="dpad-arm-hl" d="M 138 68 L 168 68 A 18 18 0 0 1 186 84 L 186 116 A 18 18 0 0 1 168 132 L 138 132 Z" fill="rgba(76, 175, 80, 0.55)" />' +
                        '<!-- Directional Triangle Arrows -->' +
                        '<path id="arrow-up" class="dpad-arrow-icon" d="M 100 24 L 85 46 L 115 46 Z" fill="#111111" />' +
                        '<path id="arrow-down" class="dpad-arrow-icon" d="M 100 176 L 85 154 L 115 154 Z" fill="#111111" />' +
                        '<path id="arrow-left" class="dpad-arrow-icon" d="M 24 100 L 46 85 L 46 115 Z" fill="#111111" />' +
                        '<path id="arrow-right" class="dpad-arrow-icon" d="M 176 100 L 154 85 L 154 115 Z" fill="#111111" />' +
                    '</svg>' +
                '</div>' +
            '</div>' +
            '<div class="gamepad-actions-container" id="gamepad-actions">' +
                '<div class="gamepad-btn btn-skip" id="btn-skip">' +
                    '<span>SKIP</span>' +
                '</div>' +
                '<div class="gamepad-btn btn-run" id="btn-run">' +
                    '<span>RUN</span>' +
                    '<span class="btn-sub">Shift</span>' +
                '</div>' +
                '<div class="gamepad-btn btn-b" id="btn-b">' +
                    '<span>B</span>' +
                    '<span class="btn-sub">X / Esc</span>' +
                '</div>' +
                '<div class="gamepad-btn btn-a" id="btn-a">' +
                    '<span>A</span>' +
                    '<span class="btn-sub">Z / OK</span>' +
                '</div>' +
            '</div>' +
            '<div class="gamepad-toggle-btn" id="gamepad-toggle" title="Toggle On-Screen Gamepad">🎮</div>';

        document.body.appendChild(overlay);

        // Active multi-touch tracking map: pointerId -> { type, keyObj, btn }
        var activePointers = {};

        // References to DOM elements
        var dpadContainer = document.getElementById('gamepad-dpad');
        var dpadWrapper = document.getElementById('dpad-wrapper');
        var actionsContainer = document.getElementById('gamepad-actions');
        var toggleBtn = document.getElementById('gamepad-toggle');

        var highlights = {
            up: document.getElementById('hl-up'),
            down: document.getElementById('hl-down'),
            left: document.getElementById('hl-left'),
            right: document.getElementById('hl-right')
        };
        var arrows = {
            up: document.getElementById('arrow-up'),
            down: document.getElementById('arrow-down'),
            left: document.getElementById('arrow-left'),
            right: document.getElementById('arrow-right')
        };

        var dpadPointerId = null;
        var activeDirections = { up: false, down: false, left: false, right: false };

        // Cache D-pad center to avoid layout thrashing (getBoundingClientRect) during pointermove
        var dpadCenterX = 0;
        var dpadCenterY = 0;

        function updateDpadCenter() {
            if (dpadContainer) {
                var rect = dpadContainer.getBoundingClientRect();
                dpadCenterX = rect.left + rect.width / 2;
                dpadCenterY = rect.top + rect.height / 2;
            }
        }

        window.addEventListener('resize', updateDpadCenter);
        window.addEventListener('orientationchange', updateDpadCenter);

        function updateDpad(point) {
            if (dpadCenterX === 0 && dpadCenterY === 0) {
                updateDpadCenter();
            }

            var dx = point.clientX - dpadCenterX;
            var dy = point.clientY - dpadCenterY;
            var dist = Math.sqrt(dx * dx + dy * dy);

            var newDirs = { up: false, down: false, left: false, right: false };

            // Deadzone: 14px
            if (dist > 14) {
                var deg = (Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360;
                // 8-directional cross detection:
                if (deg >= 337.5 || deg <= 22.5) {
                    newDirs.right = true;
                } else if (deg > 22.5 && deg < 67.5) {
                    newDirs.right = true;
                    newDirs.down = true;
                } else if (deg >= 67.5 && deg <= 112.5) {
                    newDirs.down = true;
                } else if (deg > 112.5 && deg < 157.5) {
                    newDirs.down = true;
                    newDirs.left = true;
                } else if (deg >= 157.5 && deg <= 202.5) {
                    newDirs.left = true;
                } else if (deg > 202.5 && deg < 247.5) {
                    newDirs.left = true;
                    newDirs.up = true;
                } else if (deg >= 247.5 && deg <= 292.5) {
                    newDirs.up = true;
                } else if (deg > 292.5 && deg < 337.5) {
                    newDirs.up = true;
                    newDirs.right = true;
                }
            }

            // Tilt visual effect
            var rotX = 0, rotY = 0;
            if (newDirs.up) rotX += 8;
            if (newDirs.down) rotX -= 8;
            if (newDirs.left) rotY -= 8;
            if (newDirs.right) rotY += 8;
            dpadWrapper.style.transform = (rotX || rotY) ? 'rotateX(' + rotX + 'deg) rotateY(' + rotY + 'deg)' : 'none';

            // Apply direction changes
            ['up', 'down', 'left', 'right'].forEach(function(dir) {
                if (newDirs[dir] !== activeDirections[dir]) {
                    activeDirections[dir] = newDirs[dir];
                    if (newDirs[dir]) {
                        setKey(KEYS[dir.toUpperCase()], true);
                        highlights[dir].classList.add('active');
                        arrows[dir].classList.add('active');
                        haptic();
                    } else {
                        releaseKey(KEYS[dir.toUpperCase()]);
                        highlights[dir].classList.remove('active');
                        arrows[dir].classList.remove('active');
                    }
                }
            });
        }

        function resetDpad() {
            dpadWrapper.style.transform = 'none';
            ['up', 'down', 'left', 'right'].forEach(function(dir) {
                if (activeDirections[dir]) {
                    activeDirections[dir] = false;
                    releaseKey(KEYS[dir.toUpperCase()]);
                    highlights[dir].classList.remove('active');
                    arrows[dir].classList.remove('active');
                }
            });
            dpadPointerId = null;
        }

        function handleDpadEnd(e) {
            if (dpadPointerId !== null && (e.pointerId === undefined || e.pointerId === dpadPointerId)) {
                if (e.preventDefault) e.preventDefault();
                if (e.stopPropagation) e.stopPropagation();
                try {
                    dpadContainer.releasePointerCapture(dpadPointerId);
                } catch (err) {}
                delete activePointers[dpadPointerId];
                resetDpad();
            }
        }

        dpadContainer.addEventListener('pointerdown', function(e) {
            e.preventDefault();
            e.stopPropagation();
            if (dpadPointerId === null) {
                dpadPointerId = e.pointerId;
                updateDpadCenter();
                try {
                    dpadContainer.setPointerCapture(e.pointerId);
                } catch (err) {}
                activePointers[e.pointerId] = { type: 'dpad' };
                updateDpad(e);
            }
        }, { passive: false });

        dpadContainer.addEventListener('pointermove', function(e) {
            if (e.pointerId === dpadPointerId) {
                e.preventDefault();
                e.stopPropagation();
                updateDpad(e);
            }
        }, { passive: false });

        dpadContainer.addEventListener('pointerup', handleDpadEnd, { passive: false });
        dpadContainer.addEventListener('pointercancel', handleDpadEnd, { passive: false });
        dpadContainer.addEventListener('lostpointercapture', function(e) {
            if (e.pointerId === dpadPointerId) {
                delete activePointers[dpadPointerId];
                resetDpad();
            }
        });

        // Suppress browser gestures & click emulation on D-Pad
        dpadContainer.addEventListener('click', function(e) { e.preventDefault(); e.stopPropagation(); });
        dpadContainer.addEventListener('contextmenu', function(e) { e.preventDefault(); e.stopPropagation(); });
        dpadContainer.addEventListener('touchstart', function(e) { e.preventDefault(); e.stopPropagation(); }, { passive: false });
        dpadContainer.addEventListener('touchmove', function(e) { e.preventDefault(); e.stopPropagation(); }, { passive: false });
        dpadContainer.addEventListener('touchend', function(e) { e.preventDefault(); e.stopPropagation(); }, { passive: false });
        dpadContainer.addEventListener('touchcancel', function(e) { e.preventDefault(); e.stopPropagation(); }, { passive: false });
        dpadContainer.addEventListener('mousedown', function(e) { e.preventDefault(); e.stopPropagation(); });
        dpadContainer.addEventListener('mousemove', function(e) { e.preventDefault(); e.stopPropagation(); });
        dpadContainer.addEventListener('mouseup', function(e) { e.preventDefault(); e.stopPropagation(); });

        // Action Buttons Setup
        function releaseButtonPointer(pointerId) {
            var p = activePointers[pointerId];
            if (!p || p.type !== 'button') return;

            try {
                p.btn.releasePointerCapture(pointerId);
            } catch (err) {}

            delete activePointers[pointerId];

            // Multi-touch safety: check if another active pointer is still on this same button/key
            var btnStillHeld = false;
            var keyStillHeld = false;
            for (var pid in activePointers) {
                if (activePointers.hasOwnProperty(pid)) {
                    var other = activePointers[pid];
                    if (other.type === 'button') {
                        if (other.btn === p.btn) btnStillHeld = true;
                        if (other.keyObj === p.keyObj) keyStillHeld = true;
                    }
                }
            }

            if (!btnStillHeld) {
                p.btn.classList.remove('pressed');
            }
            if (!keyStillHeld) {
                releaseKey(p.keyObj);
            }
        }

        function releaseAllButtons() {
            for (var pid in activePointers) {
                if (activePointers.hasOwnProperty(pid)) {
                    if (activePointers[pid].type === 'button') {
                        releaseButtonPointer(pid);
                    }
                }
            }
        }

        function releaseAllControls() {
            releaseAllButtons();
            resetDpad();
        }

        function setupButton(elementId, keyObj) {
            var btn = document.getElementById(elementId);
            if (!btn) return;

            btn.addEventListener('pointerdown', function(e) {
                e.preventDefault();
                e.stopPropagation();
                try {
                    btn.setPointerCapture(e.pointerId);
                } catch (err) {}
                activePointers[e.pointerId] = {
                    type: 'button',
                    keyObj: keyObj,
                    btn: btn
                };
                btn.classList.add('pressed');
                haptic();
                setKey(keyObj, true);
            }, { passive: false });

            btn.addEventListener('pointermove', function(e) {
                e.preventDefault();
                e.stopPropagation();
            }, { passive: false });

            btn.addEventListener('pointerup', function(e) {
                e.preventDefault();
                e.stopPropagation();
                releaseButtonPointer(e.pointerId);
            }, { passive: false });

            btn.addEventListener('pointercancel', function(e) {
                e.preventDefault();
                e.stopPropagation();
                releaseButtonPointer(e.pointerId);
            }, { passive: false });

            btn.addEventListener('lostpointercapture', function(e) {
                releaseButtonPointer(e.pointerId);
            });

            // Remove click as an event source, prevent default on gestures, mouse, and touches
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
            });
            btn.addEventListener('contextmenu', function(e) {
                e.preventDefault();
                e.stopPropagation();
            });
            btn.addEventListener('touchstart', function(e) {
                e.preventDefault();
                e.stopPropagation();
            }, { passive: false });
            btn.addEventListener('touchmove', function(e) {
                e.preventDefault();
                e.stopPropagation();
            }, { passive: false });
            btn.addEventListener('touchend', function(e) {
                e.preventDefault();
                e.stopPropagation();
            }, { passive: false });
            btn.addEventListener('touchcancel', function(e) {
                e.preventDefault();
                e.stopPropagation();
            }, { passive: false });
            btn.addEventListener('mousedown', function(e) {
                e.preventDefault();
                e.stopPropagation();
            });
            btn.addEventListener('mousemove', function(e) {
                e.preventDefault();
                e.stopPropagation();
            });
            btn.addEventListener('mouseup', function(e) {
                e.preventDefault();
                e.stopPropagation();
            });
        }

        setupButton('btn-a', KEYS.A);
        setupButton('btn-b', KEYS.B);
        setupButton('btn-run', KEYS.RUN);
        setupButton('btn-skip', KEYS.SKIP);

        // Window-level safety listeners for multi-touch tracking and finger slide-off
        window.addEventListener('pointermove', function(e) {
            if (e.pointerId === dpadPointerId) {
                e.preventDefault();
                e.stopPropagation();
                updateDpad(e);
            }
        }, { passive: false });

        window.addEventListener('pointerup', function(e) {
            if (activePointers[e.pointerId]) {
                if (activePointers[e.pointerId].type === 'button') {
                    releaseButtonPointer(e.pointerId);
                } else if (activePointers[e.pointerId].type === 'dpad') {
                    handleDpadEnd(e);
                }
            }
        }, { passive: false });

        window.addEventListener('pointercancel', function(e) {
            if (activePointers[e.pointerId]) {
                if (activePointers[e.pointerId].type === 'button') {
                    releaseButtonPointer(e.pointerId);
                } else if (activePointers[e.pointerId].type === 'dpad') {
                    handleDpadEnd(e);
                }
            }
        }, { passive: false });

        window.addEventListener('blur', function() {
            releaseAllControls();
        });

        // Instant Toggle Button Logic (1-click hide / show with localStorage persistence)
        var isGamepadEnabled = true;
        try {
            var saved = localStorage.getItem(STORAGE_KEY);
            if (saved !== null) {
                isGamepadEnabled = (saved === 'true');
            }
        } catch (e) {}

        function setGamepadVisible(enabled) {
            isGamepadEnabled = enabled;
            try {
                localStorage.setItem(STORAGE_KEY, enabled ? 'true' : 'false');
            } catch (e) {}

            if (enabled) {
                if (dpadContainer) {
                    dpadContainer.style.display = 'block';
                    dpadContainer.style.pointerEvents = 'auto';
                }
                if (actionsContainer) {
                    actionsContainer.style.display = 'block';
                    actionsContainer.style.pointerEvents = 'none';
                }
                if (toggleBtn) {
                    toggleBtn.style.opacity = '0.85';
                    toggleBtn.classList.remove('off');
                }
            } else {
                releaseAllControls();
                if (dpadContainer) {
                    dpadContainer.style.display = 'none';
                    dpadContainer.style.pointerEvents = 'none';
                }
                if (actionsContainer) {
                    actionsContainer.style.display = 'none';
                    actionsContainer.style.pointerEvents = 'none';
                }
                if (toggleBtn) {
                    toggleBtn.style.opacity = '0.35';
                    toggleBtn.classList.add('off');
                }
            }
        }

        toggleBtn.addEventListener('pointerdown', function(e) {
            e.preventDefault();
            e.stopPropagation();
            setGamepadVisible(!isGamepadEnabled);
            haptic();
        }, { passive: false });

        toggleBtn.addEventListener('pointermove', function(e) {
            e.preventDefault();
            e.stopPropagation();
        }, { passive: false });
        toggleBtn.addEventListener('pointerup', function(e) {
            e.preventDefault();
            e.stopPropagation();
        }, { passive: false });
        toggleBtn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
        });
        toggleBtn.addEventListener('contextmenu', function(e) {
            e.preventDefault();
            e.stopPropagation();
        });
        toggleBtn.addEventListener('touchstart', function(e) {
            e.preventDefault();
            e.stopPropagation();
        }, { passive: false });
        toggleBtn.addEventListener('touchmove', function(e) {
            e.preventDefault();
            e.stopPropagation();
        }, { passive: false });
        toggleBtn.addEventListener('touchend', function(e) {
            e.preventDefault();
            e.stopPropagation();
        }, { passive: false });

        // Initialize display state
        setGamepadVisible(isGamepadEnabled);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', createGamepadUI);
    } else {
        createGamepadUI();
    }
})();
