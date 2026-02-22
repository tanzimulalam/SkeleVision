/**
 * SkeleVision — Home Page Animations
 * Neural network particle canvas + intro animations
 */

(function() {
    const canvas = document.getElementById('home-canvas');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    let w, h, nodes, animId;

    // ---- Config ----
    const NODE_COUNT = 60;
    const MAX_DIST = 130;
    const NODE_SPEED = 0.35;

    // ---- Resize ----
    function resize() {
        w = canvas.width = window.innerWidth;
        h = canvas.height = window.innerHeight;
    }

    // ---- Node class ----
    function createNode() {
        return {
            x: Math.random() * w,
            y: Math.random() * h,
            vx: (Math.random() - 0.5) * NODE_SPEED,
            vy: (Math.random() - 0.5) * NODE_SPEED,
            r: Math.random() * 2 + 1,
            // Color variation: violet / cyan / green
            hue: Math.random() < 0.5 ? (Math.random() < 0.5 ? 270 : 185) : 160,
        };
    }

    function initNodes() {
        nodes = [];
        for (let i = 0; i < NODE_COUNT; i++) nodes.push(createNode());
    }

    // ---- Draw ----
    function draw() {
        ctx.clearRect(0, 0, w, h);

        // Update positions
        for (const n of nodes) {
            n.x += n.vx;
            n.y += n.vy;
            if (n.x < 0 || n.x > w) n.vx *= -1;
            if (n.y < 0 || n.y > h) n.vy *= -1;
        }

        // Draw connections
        for (let i = 0; i < nodes.length; i++) {
            for (let j = i + 1; j < nodes.length; j++) {
                const dx = nodes[i].x - nodes[j].x;
                const dy = nodes[i].y - nodes[j].y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < MAX_DIST) {
                    const alpha = (1 - dist / MAX_DIST) * 0.18;
                    ctx.beginPath();
                    ctx.moveTo(nodes[i].x, nodes[i].y);
                    ctx.lineTo(nodes[j].x, nodes[j].y);
                    ctx.strokeStyle = `hsla(${nodes[i].hue}, 80%, 70%, ${alpha})`;
                    ctx.lineWidth = 1;
                    ctx.stroke();
                }
            }
        }

        // Draw nodes
        for (const n of nodes) {
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
            ctx.fillStyle = `hsla(${n.hue}, 80%, 75%, 0.5)`;
            ctx.fill();
        }

        animId = requestAnimationFrame(draw);
    }

    // ---- Init ----
    resize();
    initNodes();
    draw();

    window.addEventListener('resize', () => {
        resize();
        initNodes();
    });

    // ---- CTA button particle burst ----
    const btn = document.getElementById('start-btn');
    if (btn) {
        btn.addEventListener('click', function(e) {
            spawnBurst(e.clientX, e.clientY);
            // Short delay then navigate
            setTimeout(() => { window.location.href = '/scanner'; }, 400);
        });

        // Prevent the onclick in HTML from navigating immediately
        btn.removeAttribute('onclick');
    }

    function spawnBurst(cx, cy) {
        const BURST = 24;
        for (let i = 0; i < BURST; i++) {
            const angle = (i / BURST) * Math.PI * 2;
            const speed = Math.random() * 4 + 1.5;
            const bNode = {
                x: cx, y: cy,
                vx: Math.cos(angle) * speed,
                vy: Math.sin(angle) * speed,
                r: Math.random() * 3 + 1,
                hue: 270 + Math.random() * 90, // violet to cyan
                life: 1,
                decay: 0.02 + Math.random() * 0.02
            };
            animateBurst(bNode);
        }
    }

    function animateBurst(b) {
        function step() {
            b.x += b.vx;
            b.y += b.vy;
            b.vy += 0.08; // gravity
            b.life -= b.decay;
            if (b.life <= 0) return;

            ctx.beginPath();
            ctx.arc(b.x, b.y, b.r * b.life, 0, Math.PI * 2);
            ctx.fillStyle = `hsla(${b.hue}, 90%, 70%, ${b.life})`;
            ctx.fill();

            requestAnimationFrame(step);
        }
        step();
    }

})();
