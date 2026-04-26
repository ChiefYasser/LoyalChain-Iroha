/* ============================================================
   LoyalChain — Main Application JavaScript
   ============================================================ */

document.addEventListener("DOMContentLoaded", function () {
    initThemeToggle();
    initSidebar();
    initAnimatedCounters();
    initFlashAutoDismiss();
});

/* --- Theme Toggle --- */
function initThemeToggle() {
    const toggle = document.getElementById("themeToggle");
    if (!toggle) return;

    const saved = localStorage.getItem("theme") || "light";
    document.documentElement.setAttribute("data-theme", saved);
    updateThemeIcon(toggle, saved);

    toggle.addEventListener("click", function () {
        const current = document.documentElement.getAttribute("data-theme");
        const next = current === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem("theme", next);
        updateThemeIcon(toggle, next);
    });
}

function updateThemeIcon(btn, theme) {
    btn.innerHTML = theme === "dark"
        ? '<i class="bi bi-sun"></i>'
        : '<i class="bi bi-moon"></i>';
}

/* --- Sidebar Toggle (Mobile) --- */
function initSidebar() {
    const toggle = document.getElementById("sidebarToggle");
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    if (!toggle || !sidebar) return;

    toggle.addEventListener("click", function () {
        sidebar.classList.toggle("show");
        if (overlay) overlay.classList.toggle("show");
    });

    if (overlay) {
        overlay.addEventListener("click", function () {
            sidebar.classList.remove("show");
            overlay.classList.remove("show");
        });
    }
}

/* --- Animated Counters --- */
function initAnimatedCounters() {
    document.querySelectorAll("[data-counter]").forEach(function (el) {
        const target = parseInt(el.getAttribute("data-counter"), 10);
        if (isNaN(target)) return;
        animateCounter(el, 0, target, 1200);
    });
}

function animateCounter(el, start, end, duration) {
    const range = end - start;
    if (range === 0) { el.textContent = end.toLocaleString(); return; }

    const startTime = performance.now();

    function step(timestamp) {
        const elapsed = timestamp - startTime;
        const progress = Math.min(elapsed / duration, 1);
        // Ease-out cubic
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.floor(start + range * eased);
        el.textContent = current.toLocaleString();
        if (progress < 1) requestAnimationFrame(step);
    }

    requestAnimationFrame(step);
}

/* --- Flash Auto-Dismiss --- */
function initFlashAutoDismiss() {
    document.querySelectorAll(".flash-message").forEach(function (el) {
        setTimeout(function () {
            el.style.transition = "opacity 0.4s, transform 0.4s";
            el.style.opacity = "0";
            el.style.transform = "translateX(100%)";
            setTimeout(function () { el.remove(); }, 400);
        }, 5000);
    });
}
