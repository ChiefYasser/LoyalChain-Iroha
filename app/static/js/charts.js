/* ============================================================
   LoyalChain — Chart.js Initialization
   ============================================================ */

const CHART_COLORS = {
    primary: "#667eea",
    secondary: "#764ba2",
    success: "#10b981",
    warning: "#f59e0b",
    danger: "#ef4444",
    info: "#3b82f6",
    gradient: null, // Set per-canvas
};

const CATEGORY_COLORS = {
    purchase: "#10b981",
    reward: "#3b82f6",
    transfer: "#f59e0b",
    redemption: "#ef4444",
};

function getGradient(ctx, color1, color2) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, color1 + "40");
    gradient.addColorStop(1, color1 + "05");
    return gradient;
}

/* --- Transaction Volume Chart (Line) --- */
function initVolumeChart(canvasId, apiUrl) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    fetch(apiUrl)
        .then(r => r.json())
        .then(data => {
            new Chart(ctx, {
                type: "line",
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: "Transaction Volume",
                        data: data.totals,
                        borderColor: CHART_COLORS.primary,
                        backgroundColor: getGradient(ctx, CHART_COLORS.primary),
                        fill: true,
                        tension: 0.4,
                        pointRadius: 3,
                        pointHoverRadius: 6,
                        borderWidth: 2,
                    }]
                },
                options: chartOptions("Points Volume"),
            });
        });
}

/* --- Balance History Chart (Area) --- */
function initBalanceChart(canvasId, apiUrl) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    fetch(apiUrl)
        .then(r => r.json())
        .then(data => {
            new Chart(ctx, {
                type: "line",
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: "Balance",
                        data: data.data,
                        borderColor: CHART_COLORS.primary,
                        backgroundColor: getGradient(ctx, CHART_COLORS.primary),
                        fill: true,
                        tension: 0.4,
                        pointRadius: 3,
                        borderWidth: 2,
                    }]
                },
                options: chartOptions("Balance Over Time"),
            });
        });
}

/* --- Category Doughnut Chart --- */
function initCategoryChart(canvasId, apiUrl) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    fetch(apiUrl)
        .then(r => r.json())
        .then(data => {
            const colors = data.labels.map(l => CATEGORY_COLORS[l] || CHART_COLORS.info);
            new Chart(ctx, {
                type: "doughnut",
                data: {
                    labels: data.labels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
                    datasets: [{
                        data: data.data,
                        backgroundColor: colors,
                        borderWidth: 0,
                        hoverOffset: 6,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "70%",
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: { padding: 16, usePointStyle: true, pointStyleWidth: 8 },
                        },
                    },
                },
            });
        });
}

/* --- Top Users Bar Chart --- */
function initTopUsersChart(canvasId, apiUrl) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    fetch(apiUrl)
        .then(r => r.json())
        .then(data => {
            new Chart(ctx, {
                type: "bar",
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: "Total Earned",
                        data: data.data,
                        backgroundColor: CHART_COLORS.primary + "80",
                        borderColor: CHART_COLORS.primary,
                        borderWidth: 1,
                        borderRadius: 6,
                    }]
                },
                options: {
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { grid: { display: false } },
                        y: { grid: { display: false } },
                    },
                },
            });
        });
}

/* --- Shared Chart Options --- */
function chartOptions(title) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { intersect: false, mode: "index" },
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: "#1a1d29",
                titleFont: { size: 13 },
                bodyFont: { size: 12 },
                padding: 12,
                cornerRadius: 8,
            },
        },
        scales: {
            x: {
                grid: { display: false },
                ticks: { maxTicksLimit: 8 },
            },
            y: {
                grid: { color: "rgba(0,0,0,0.05)" },
                beginAtZero: true,
            },
        },
    };
}
