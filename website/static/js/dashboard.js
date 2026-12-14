/* Dashboard charts (Chart.js) fed by /api/v1/dashboard/stats/ */
(() => {
  "use strict";
  const { $, $$, api } = window.NCR;
  if (!window.Chart) return;
  Chart.defaults.font.family = "'Plus Jakarta Sans', system-ui, sans-serif";
  Chart.defaults.color = "#5E6B67";
  const C = { deep: "#0A3B35", mod: "#2A6151", gold: "#D8C2A4", laurel: "#AAB7AA", goldInk: "#9C7B4F", sand: "#E9DCC6" };
  const short = (labels) => labels.map((d) => new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short" }));

  const line = (el, labels, sets) => new Chart(el, {
    type: "line",
    data: { labels: short(labels), datasets: sets.map((s) => ({ tension: .35, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, fill: s.fill || false, ...s })) },
    options: { responsive: true, maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
      plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
      scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 8 } }, y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#EEE9DD" } } } },
  });
  const bar = (el, rows, horizontal = false) => new Chart(el, {
    type: "bar",
    data: { labels: rows.map((r) => r.label), datasets: [{ data: rows.map((r) => r.n), backgroundColor: C.mod, borderRadius: 6, maxBarThickness: 28 }] },
    options: { indexAxis: horizontal ? "y" : "x", responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false }, beginAtZero: true, ticks: { precision: 0 } }, y: { grid: { display: false }, beginAtZero: true, ticks: { precision: 0 } } } },
  });
  const donut = (el, rows) => new Chart(el, {
    type: "doughnut",
    data: { labels: rows.map((r) => r.label), datasets: [{ data: rows.map((r) => r.n), backgroundColor: [C.deep, C.mod, C.gold, C.laurel, C.goldInk, C.sand, "#5E6B67", "#1F3D5C"], borderWidth: 0 }] },
    options: { cutout: "62%", responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "right", labels: { boxWidth: 12 } } } },
  });

  const root = $("[data-stats]");
  if (!root) return;
  api("/api/v1/dashboard/stats/?days=" + (root.dataset.days || 30)).then((d) => {
    if ($("#chartActivity")) {
      if (d.views) line($("#chartActivity"), d.labels, [
        { label: "Views", data: d.views, borderColor: C.mod, backgroundColor: "rgba(42,97,81,.08)", fill: true },
        { label: "Leads", data: d.leads, borderColor: C.goldInk, yAxisID: "y" }]);
      else line($("#chartActivity"), d.labels, [
        { label: "Leads", data: d.leads, borderColor: C.mod, backgroundColor: "rgba(42,97,81,.08)", fill: true },
        { label: "New listings", data: d.listings, borderColor: C.goldInk },
        { label: "Sign-ups", data: d.users, borderColor: C.laurel }]);
    }
    if ($("#chartSource") && d.by_source) donut($("#chartSource"), d.by_source);
    if ($("#chartCity") && d.by_city) bar($("#chartCity"), d.by_city, true);
    if ($("#chartStatus") && d.by_status) bar($("#chartStatus"), d.by_status);
  }).catch(() => {});
})();
