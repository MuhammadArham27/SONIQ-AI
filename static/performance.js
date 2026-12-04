'use strict';

(() => {

    const initial = () => ({
        low: false,
        slow: 0,
        fast: 0,
        enteredAt: 0
    });

    function fpsStep(previous, fps, now) {
        const next = { ...previous };

        if (!Number.isFinite(fps) || fps <= 0) {
            next.slow = 0;
            next.fast = 0;
            return next;
        }

        if (!next.low) {
            next.slow = fps < 40
                ? next.slow + 1
                : 0;

            if (next.slow >= 2) {
                next.low = true;
                next.enteredAt = now;
                next.slow = 0;
                next.fast = 0;
            }
        } else {
            next.fast = fps >= 55
                ? next.fast + 1
                : 0;

            if (
                next.fast >= 3 &&
                now - next.enteredAt >= 60000
            ) {
                return initial();
            }
        }

        return next;
    }

    function batteryStep(previous, level, charging) {
        if (charging || !Number.isFinite(level)) {
            return false;
        }

        return previous
            ? level < 0.35
            : level <= 0.25;
    }

    function decision(mode, batteryLow, fpsLow) {
        if (mode === 'low') {
            return {
                low: true,
                reason: 'manual'
            };
        }

        if (mode === 'normal') {
            return {
                low: false,
                reason: 'normal'
            };
        }

        if (batteryLow) {
            return {
                low: true,
                reason: 'battery'
            };
        }

        if (fpsLow) {
            return {
                low: true,
                reason: 'low-fps'
            };
        }

        return {
            low: false,
            reason: 'automatic'
        };
    }

    // Export the same production policy for Node tests.

    if (
        typeof module !== 'undefined' &&
        module.exports
    ) {
        module.exports = {
            initial,
            fpsStep,
            batteryStep,
            decision
        };

        return;
    }

    const root = document.documentElement;

    const storageKey = 'soniq.performance.mode';

    const motionPreference = matchMedia(
        '(prefers-reduced-motion: reduce)'
    );

    const validModes = [
        'auto',
        'normal',
        'low'
    ];

    let mode = 'auto';

    try {
        const saved = localStorage.getItem(storageKey);

        if (validModes.includes(saved)) {
            mode = saved;
        }
    } catch (_) {}

    let fpsState = initial();

    let batteryLow = false;

    let battery = null;

    let timer = null;

    let frameId = null;

    let lastFPS = null;

    function eligible() {
        return (
            mode === 'auto' &&
            !batteryLow &&
            !document.hidden &&
            !motionPreference.matches &&
            root.dataset.themeReady === 'true' &&
            root.dataset.themeReduce !== 'true' &&
            root.dataset.themeCalm !== 'true'
        );
    }

    function stopSampling() {
        if (timer !== null) {
            clearTimeout(timer);
            timer = null;
        }

        if (frameId !== null) {
            cancelAnimationFrame(frameId);
            frameId = null;
        }

        fpsState.slow = 0;
        fpsState.fast = 0;
    }

    function schedule() {
        if (
            !eligible() ||
            timer !== null ||
            frameId !== null
        ) {
            return;
        }

        timer = setTimeout(() => {
            timer = null;

            if (eligible()) {
                sampleFrames();
            }

        }, fpsState.low ? 15000 : 8000);
    }

    function sampleFrames() {
        let start = null;
        let frames = 0;

        function tick(timestamp) {
            frameId = null;

            if (!eligible()) {
                stopSampling();
                return;
            }

            if (start === null) {
                start = timestamp;
            } else {
                frames++;
            }

            const elapsed = timestamp - start;

            if (elapsed < 1200) {
                frameId = requestAnimationFrame(tick);
                return;
            }

            lastFPS = frames * 1000 / elapsed;

            root.dataset.performanceFps =
                lastFPS.toFixed(1);

            fpsState = fpsStep(
                fpsState,
                lastFPS,
                performance.now()
            );

            refresh();
        }

        frameId = requestAnimationFrame(tick);
    }

    function syncUI() {
        const select = document.getElementById(
            'performance-mode'
        );

        const status = document.getElementById(
            'performance-status'
        );

        if (select && select.value !== mode) {
            select.value = mode;
        }

        if (!status) {
            return;
        }

        const low =
            root.dataset.performanceLow === 'true';

        const reason =
            root.dataset.performanceReason;

        const names = {
            manual: 'Manual low-power mode',
            battery: 'Low battery',
            'low-fps': 'Low frame rate',
            normal: 'Manual normal mode',
            automatic: 'Automatic performance'
        };

        const parts = [
            low ? 'Low power active' : 'Normal performance',
            names[reason] || reason
        ];

        if (root.dataset.themeReduce === 'true') {
            parts.push('Reduced motion enabled');
        }

        if (lastFPS !== null) {
            parts.push(
                'Last sample: ' +
                lastFPS.toFixed(1) +
                ' FPS'
            );
        }

        if (battery) {
            parts.push(
                'Battery: ' +
                Math.round(battery.level * 100) +
                '%'
            );
        } else {
            parts.push('Battery status unavailable');
        }

        const message = parts.join(' | ');

        if (status.textContent !== message) {
            status.textContent = message;
        }
    }

    function refresh() {
        const result = decision(
            mode,
            batteryLow,
            fpsState.low
        );

        root.dataset.performanceMode = mode;

        root.dataset.performanceLow =
            String(result.low);

        root.dataset.performanceReason =
            result.reason;

        root.dataset.performanceMonitoring =
            String(eligible());

        syncUI();

        if (eligible()) {
            schedule();
        } else {
            stopSampling();
        }
    }

    function setMode(value) {
        if (!validModes.includes(value)) {
            return;
        }

        if (mode !== value) {
            stopSampling();

            fpsState = initial();

            lastFPS = null;

            delete root.dataset.performanceFps;
        }

        mode = value;

        try {
            localStorage.setItem(storageKey, value);
        } catch (_) {}

        refresh();
    }

    function updateBattery() {
        if (!battery) {
            return;
        }

        batteryLow = batteryStep(
            batteryLow,
            battery.level,
            battery.charging
        );

        refresh();
    }

    async function connectBattery() {
        if (typeof navigator.getBattery !== 'function') {
            return;
        }

        try {
            battery = await navigator.getBattery();

            battery.addEventListener(
                'levelchange',
                updateBattery
            );

            battery.addEventListener(
                'chargingchange',
                updateBattery
            );

            updateBattery();

        } catch (_) {
            battery = null;
            batteryLow = false;

            refresh();
        }
    }

    function mountControls() {
        const panel = document.querySelector(
            '.theme-settings'
        );

        if (!panel) {
            return;
        }

        if (panel.querySelector('#performance-mode')) {
            syncUI();
            return;
        }

        const section = document.createElement('section');

        section.className = 'performance-settings';

        const heading = document.createElement('h3');

        heading.textContent = 'Performance management';

        const description = document.createElement('p');

        description.className = 'muted';

        description.textContent =
            'Automatically reduce decorative effects ' +
            'without interrupting music playback.';

        const label = document.createElement('label');

        label.htmlFor = 'performance-mode';

        label.textContent = 'Performance mode';

        const select = document.createElement('select');

        select.id = 'performance-mode';

        const options = [
            ['auto', 'Automatic (recommended)'],
            ['normal', 'Normal performance'],
            ['low', 'Low power']
        ];

        for (const [value, text] of options) {
            const option = document.createElement('option');

            option.value = value;
            option.textContent = text;

            select.append(option);
        }

        select.value = mode;

        select.addEventListener('change', () => {
            setMode(select.value);
        });

        const status = document.createElement('p');

        status.id = 'performance-status';

        status.className = 'muted';

        status.setAttribute('role', 'status');

        label.append(select);

        section.append(
            heading,
            description,
            label,
            status
        );

        panel.append(section);

        syncUI();
    }

    const content = document.getElementById('content');

    if (content) {
        new MutationObserver(mountControls).observe(
            content,
            {
                childList: true,
                subtree: true
            }
        );
    }

    new MutationObserver(refresh).observe(root, {
        attributes: true,
        attributeFilter: [
            'data-theme-ready',
            'data-theme-reduce',
            'data-theme-calm'
        ]
    });

    document.addEventListener(
        'visibilitychange',
        refresh
    );

    motionPreference.addEventListener(
        'change',
        refresh
    );

    refresh();

    mountControls();

    connectBattery();

})();