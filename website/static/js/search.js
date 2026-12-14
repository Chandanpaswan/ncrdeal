/* Search results: AJAX filters + History API, list/grid/map views, save search */
(() => {
  "use strict";
  const { $, $$, api, toast, requireLogin } = window.NCR;
  const form = $("#filterForm");
  const results = $("#results");
  if (!form || !results) return;
  const base = form.dataset.base || location.pathname;
  let ctrl = null;

  function params() {
    const fd = new FormData(form);
    const p = new URLSearchParams();
    for (const [k, v] of fd.entries()) if (v !== "" && k !== "csrfmiddlewaretoken") p.append(k, v);
    const view = results.dataset.view;
    if (view && view !== "list") p.set("view", view);
    return p;
  }

  async function load(url, push = true) {
    if (ctrl) ctrl.abort();
    ctrl = new AbortController();
    results.classList.add("loading");
    try {
      const res = await fetch(url, { headers: { "X-Requested-With": "fetch" }, signal: ctrl.signal, credentials: "same-origin" });
      const d = await res.json();
      results.innerHTML = d.html;
      $$("[data-heading]").forEach((h) => (h.textContent = d.heading));
      $$("[data-count]").forEach((c) => (c.textContent = d.count.toLocaleString("en-IN")));
      document.title = d.title;
      if (push) history.pushState({ url }, "", url);
      if (results.dataset.view === "map") drawMap();
      bindResultLinks();
    } catch (e) {
      if (e.name !== "AbortError") toast("Could not load results. Please try again.", false);
    } finally { results.classList.remove("loading"); }
  }

  const refresh = () => {
    const p = params();
    p.delete("page");
    const qs = p.toString();
    load(base + (qs ? "?" + qs : ""));
  };

  let deb;
  form.addEventListener("change", (e) => {
    if (e.target.closest("[data-no-auto]")) return;
    if (e.target.name === "city") {
      $$("input[name=locality]", form).forEach((i) => (i.checked = false));
    }
    clearTimeout(deb); deb = setTimeout(refresh, 150);
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); refresh(); bootstrap.Offcanvas.getInstance($("#filtersOffcanvas"))?.hide(); });

  function bindResultLinks() {
    $$("#results .pagination a, #results [data-ajax-link]").forEach((a) => a.addEventListener("click", (e) => {
      e.preventDefault();
      load(a.href);
      results.scrollIntoView({ behavior: "smooth", block: "start" });
    }));
  }
  bindResultLinks();

  // sort select lives outside the form
  $("#sortSelect")?.addEventListener("change", (e) => {
    let s = form.querySelector("input[name=sort]");
    if (!s) { s = document.createElement("input"); s.type = "hidden"; s.name = "sort"; form.appendChild(s); }
    s.value = e.target.value;
    refresh();
  });

  // applied chips + clear all
  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-clear]");
    if (!a) return;
    e.preventDefault();
    const [name, value] = a.dataset.clear.split("=");
    $$(`[name="${name}"]`, form).forEach((el) => {
      if (el.type === "checkbox" || el.type === "radio") { if (!value || el.value === value) el.checked = false; }
      else el.value = "";
    });
    refresh();
  });

  window.addEventListener("popstate", (e) => { load(location.href, false); });

  // view toggle
  $$("[data-view]").forEach((b) => b.addEventListener("click", () => {
    const v = b.dataset.view;
    results.dataset.view = v;
    $$("[data-view]").forEach((x) => { x.classList.toggle("active", x === b); x.setAttribute("aria-pressed", String(x === b)); });
    const p = params(); const qs = p.toString();
    load(base + (qs ? "?" + qs : ""));
  }));

  // map view
  let map;
  function drawMap() {
    const el = $("#map-results");
    if (!el || !window.L) return;
    if (map) { map.remove(); map = null; }
    map = L.map(el, { scrollWheelZoom: false });
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors", maxZoom: 18 }).addTo(map);
    const pts = [];
    $$("[data-map-item]").forEach((it) => {
      const lat = parseFloat(it.dataset.lat), lng = parseFloat(it.dataset.lng);
      if (!lat || !lng) return;
      pts.push([lat, lng]);
      const icon = L.divIcon({ className: "", html: `<div style="background:#0A3B35;color:#fff;font:700 12px 'Plus Jakarta Sans';padding:4px 8px;border-radius:999px;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,.25)">${it.dataset.price}</div>`, iconSize: null });
      const pop = document.createElement("div"); pop.className = "map-pop";
      pop.innerHTML = `<img alt=""><strong class="d-block"></strong><a></a>`;
      pop.querySelector("img").src = it.dataset.img; pop.querySelector("strong").textContent = it.dataset.price;
      const a = pop.querySelector("a"); a.href = it.dataset.url; a.textContent = it.dataset.title;
      L.marker([lat, lng], { icon }).addTo(map).bindPopup(pop);
    });
    if (pts.length) map.fitBounds(pts, { padding: [30, 30], maxZoom: 14 }); else map.setView([28.57, 77.32], 10);
  }
  if (results.dataset.view === "map") drawMap();

  // save search
  $("#saveSearch")?.addEventListener("click", () => {
    const save = async () => {
      const p = params(); const obj = {};
      for (const [k, v] of p.entries()) { if (obj[k]) obj[k] = [].concat(obj[k], v); else obj[k] = v; }
      $$("[data-fixed]", form).forEach((el) => { obj[el.name] = el.value; });
      try {
        const d = await api("/api/v1/saved-searches/", { method: "POST", body: { query_params: obj, alert_frequency: "daily" } });
        toast(d.message);
      } catch (e) { toast(e.message, false); }
    };
    if (requireLogin(save)) save();
  });
})();
