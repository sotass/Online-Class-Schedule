function mountCubeWave(canvas) {
    if (!canvas) return;

    const panel = canvas.closest(".cube-panel");
    const ctx = canvas.getContext("2d");
    if (!panel || !ctx) return;

    const copy = {
        kk: {
            heading: "Оқу семестрін жоспарла",
            steps: ["Қажетті пәнді тап", "Пәнге тіркел", "Апталық кестеңді көр"]
        },
        ru: {
            heading: "Спланируй учебный семестр",
            steps: ["Найди нужный курс", "Запишись на курс", "Посмотри своё расписание"]
        },
        en: {
            heading: "Plan your semester",
            steps: ["Find a course", "Enroll in a course", "See your weekly schedule"]
        }
    }[document.documentElement.lang] || {
        heading: "Plan your semester",
        steps: ["Find a course", "Enroll in a course", "See your weekly schedule"]
    };

    panel.classList.add("schedule-story");
    panel.querySelector(".cube-caption").innerHTML = `
        <div class="story-copy">
            <span class="story-brand"><img src="assets/kbtu-logo.png" alt="KBTU"> Online Class Schedule</span>
            <h2 id="cube-title">${copy.heading}</h2>
            <p class="story-action" aria-hidden="true"><span></span><i></i></p>
        </div>
        <ol class="story-steps">
            ${copy.steps.map(step => `<li>${step}</li>`).join("")}
        </ol>
    `;

    if (!document.getElementById("schedule-story-style")) {
        const css = document.createElement("style");
        css.id = "schedule-story-style";
        css.textContent = `
            #cube-panel.schedule-story {
                min-height: max(520px, 76svh);
                display: grid;
                align-items: stretch;
                background: #000;
                border-top: 1px solid #252b31;
            }
            .schedule-story .cube-caption {
                display: grid;
                grid-template-columns: minmax(0, 1.5fr) minmax(195px, .65fr);
                align-items: center;
                gap: clamp(28px, 7vw, 110px);
                padding: clamp(38px, 8vw, 120px);
                width: min(100%, 1600px);
                margin: auto;
            }
            .schedule-story .story-brand {
                display: block;
                margin-bottom: 30px;
                color: #fff;
                font: 600 clamp(11px, 1.1vw, 14px)/1.4 ui-monospace, monospace;
            }
            .story-brand span { color: #fff; }
            .schedule-story #cube-title {
                max-width: 13ch;
                font-size: clamp(2.7rem, 6.3vw, 6.2rem);
                line-height: .98;
                letter-spacing: -.06em;
                text-wrap: balance;
            }
            .schedule-story .story-action {
                min-height: 2.5em;
                margin-top: 22px;
                color: #fff;
                font-size: clamp(1.45rem, 3.4vw, 3rem);
                font-weight: 600;
                line-height: 1.2;
                letter-spacing: -.04em;
            }
            .story-action i {
                display: inline-block;
                width: 2px;
                height: .78em;
                margin-left: .14em;
                background: currentColor;
                animation: story-caret 1.15s steps(2, jump-none) infinite;
            }
            .story-steps {
                list-style: none;
                counter-reset: story-step;
                padding: 0;
                margin: 0;
                border-top: 1px solid #333;
            }
            .story-steps li {
                counter-increment: story-step;
                display: grid;
                grid-template-columns: 3ch 1fr;
                gap: 12px;
                align-items: baseline;
                padding: 17px 0;
                border-bottom: 1px solid #333;
                color: #aaa;
                font-size: clamp(.9rem, 1.3vw, 1.15rem);
                transition: color 220ms ease;
            }
            .story-steps li::before {
                content: counter(story-step, decimal-leading-zero);
                font: .75em ui-monospace, monospace;
            }
            .story-steps .is-current { color: #fff; }
            @keyframes story-caret { 50% { opacity: 0; } }
            @media (max-width: 700px) {
                .schedule-story .cube-caption { grid-template-columns: 1fr; padding: 45px 24px; }
            }
            @media (prefers-reduced-motion: reduce) {
                .story-action i { animation: none; }
                .story-steps li { transition: none; }
            }
        `;
        document.head.append(css);
    }

    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const action = panel.querySelector(".story-action span");
    const steps = [...panel.querySelectorAll(".story-steps li")];
    const words = copy.steps.map(text => Array.from(text));
    const beat = 3.9;
    const grid = 18;
    const lifetime = 760;
    const trail = [];
    let width = 0;
    let height = 0;
    let frame = 0;
    let visible = false;
    let start = 0;
    let activeStep = -1;
    let previousCell = null;

    function paint(now) {
        const seconds = motion.matches ? 0 : Math.max(0, now - start) / 1000;
        const index = Math.floor(seconds / beat) % words.length;
        const phase = seconds % beat;
        const letters = words[index];
        const amount = motion.matches ? letters.length : Math.max(0, Math.min(
            letters.length, Math.floor(phase * 24) + 1, Math.ceil((beat - phase) * 36)
        ));
        const text = letters.slice(0, amount).join("");
        if (action.textContent !== text) action.textContent = text;
        if (index !== activeStep) {
            steps.forEach((step, i) => step.classList.toggle("is-current", i === index));
            activeStep = index;
        }

        ctx.clearRect(0, 0, width, height);
        ctx.strokeStyle = "rgba(255, 255, 255, .075)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let x = grid; x < width; x += grid) {
            ctx.moveTo(x + .5, 0);
            ctx.lineTo(x + .5, height);
        }
        for (let y = grid; y < height; y += grid) {
            ctx.moveTo(0, y + .5);
            ctx.lineTo(width, y + .5);
        }
        ctx.stroke();

        while (trail.length && now - trail[0].time >= lifetime) trail.shift();
        for (const cell of trail) {
            const opacity = 1 - (now - cell.time) / lifetime;
            ctx.fillStyle = `rgba(255, 255, 255, ${opacity * opacity * .78})`;
            ctx.fillRect(cell.x * grid + 1, cell.y * grid + 1, grid - 2, grid - 2);
        }
    }

    function tick(now) {
        paint(now);
        frame = requestAnimationFrame(tick);
    }

    function sync() {
        cancelAnimationFrame(frame);
        frame = 0;
        trail.length = 0;
        previousCell = null;
        start = performance.now();
        paint(start);
        if (visible && !motion.matches) frame = requestAnimationFrame(tick);
    }

    function resize() {
        ({ width, height } = canvas.getBoundingClientRect());
        const scale = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
        ctx.setTransform(scale, 0, 0, scale, 0, 0);
        paint(performance.now());
    }

    function track(event) {
        if (motion.matches || !visible) return;
        const rect = canvas.getBoundingClientRect();
        const x = Math.floor((event.clientX - rect.left) / grid);
        const y = Math.floor((event.clientY - rect.top) / grid);
        if (previousCell?.x === x && previousCell?.y === y) return;

        const from = previousCell || { x, y };
        const segments = Math.max(Math.abs(x - from.x), Math.abs(y - from.y), 1);
        const time = performance.now();

        for (let i = 1; i <= segments; i++) {
            trail.push({
                x: Math.round(from.x + (x - from.x) * i / segments),
                y: Math.round(from.y + (y - from.y) * i / segments),
                time
            });
        }

        if (trail.length > 100) trail.splice(0, trail.length - 100);
        previousCell = { x, y };
    }

    function resetPointer() { previousCell = null; }

    panel.addEventListener("pointermove", track);
    panel.addEventListener("pointerdown", track);
    panel.addEventListener("pointerleave", resetPointer);
    panel.addEventListener("pointerup", resetPointer);
    panel.addEventListener("pointercancel", resetPointer);
    motion.addEventListener("change", sync);

    const sizes = new ResizeObserver(resize);
    const views = new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        sync();
    });
    const removal = new MutationObserver(() => {
        if (panel.isConnected) return;
        cancelAnimationFrame(frame);
        sizes.disconnect();
        views.disconnect();
        removal.disconnect();
        motion.removeEventListener("change", sync);
    });

    start = performance.now();
    sizes.observe(canvas);
    views.observe(panel);
    removal.observe(document.getElementById("app"), { childList: true });
    resize();
}
