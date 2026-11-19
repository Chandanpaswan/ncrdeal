/* NCR Deal — progressive enhancement. Every feature here has a server-rendered fallback. */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const csrf = () => {
    const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : ($("[name=csrfmiddlewaretoken]") || {}).value || "";
  };

  const post = (url, body) => fetch(url, {
    method: "POST",
    body: body instanceof FormData ? body : new URLSearchParams(body || {}),
    headers: { "X-CSRFToken": csrf(), "X-Requested-With": "fetch" },
    credentials: "same-origin",
  });

  const inr = (n) => "₹ " + Math.round(n).toLocaleString("en-IN");
  const shortInr = (n) => {
    if (n >= 1e7) return "₹ " + +(n / 1e7).toFixed(2) + " Cr";
    if (n >= 1e5) return "₹ " + +(n / 1e5).toFixed(2) + " Lakh";
    return inr(n);
  };
  window.NCR = { inr, shortInr };

  // ---- Toasts ---------------------------------------------------------------
  function toast(message, type = "success") {
    const box = $("#toasts");
    if (!box || !window.bootstrap) return;
    const el = document.createElement("div");
    el.className = `toast align-items-center text-bg-${type === "error" ? "danger" : type} border-0`;
    el.setAttribute("role", type === "error" ? "alert" : "status");
    el.setAttribute("aria-live", "polite");
    el.innerHTML = `<div class="d-flex"><div class="toast-body"></div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>`;
    el.querySelector(".toast-body").textContent = message;
    box.appendChild(el);
    const t = new bootstrap.Toast(el, { delay: 4000 });
    el.addEventListener("hidden.bs.toast", () => el.remove());
    t.show();
  }
  window.NCR.toast = toast;
  $$("[data-flash]").forEach((el) => toast(el.dataset.flash, el.dataset.level || "success"));

  // ---- Hero search tabs -----------------------------------------------------
  $$("[data-search-tabs]").forEach((wrap) => {
    const form = wrap.closest("form");
    const tabs = $$("[role=tab]", wrap);
    const setBudgets = (mode) => {
      $$("[data-budget-set]", form).forEach((sel) => {
        const show = sel.dataset.budgetSet === mode;
        sel.hidden = !show;
        sel.disabled = !show;
      });
    };
    tabs.forEach((tab) => tab.addEventListener("click", () => {
      tabs.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
      const d = tab.dataset;
      form.action = d.action || form.dataset.defaultAction;
      ["listing", "category"].forEach((k) => {
        const input = form.querySelector(`input[type=hidden][name=${k}]`);
        if (input) { input.value = d[k] || ""; input.disabled = !d[k]; }
      });
      const typeSel = form.querySelector("select[name=type]");
      if (typeSel) typeSel.value = d.type || "";
      setBudgets(d.listing === "rent" ? "rent" : "sale");
      $$("[data-hide-for-projects]", form).forEach((el) => { el.hidden = !!d.projects; });
    }));
    tabs.forEach((tab, i) => tab.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      next.focus(); next.click();
    }));
    setBudgets("sale");
  });

  // ---- Location autocomplete -----------------------------------------------
  $$("[data-autocomplete]").forEach((input) => {
    const form = input.closest("form");
    const list = document.createElement("ul");
    list.className = "autocomplete-list";
    list.id = input.id + "-list";
    list.setAttribute("role", "listbox");
    list.hidden = true;
    input.parentElement.classList.add("autocomplete");
    input.parentElement.appendChild(list);
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-controls", list.id);
    input.setAttribute("aria-expanded", "false");
    let items = [], active = -1, timer;
    const cityInput = form && form.querySelector("input[name=city][type=hidden]");
    const locInput = form && form.querySelector("input[name=locality][type=hidden]");
    const close = () => { list.hidden = true; input.setAttribute("aria-expanded", "false"); active = -1; };
    const choose = (item) => {
      if (item.type === "project" || item.type === "builder") { window.location = item.url; return; }
      input.value = item.label + (item.type === "locality" ? ", " + item.sub : "");
      if (cityInput) cityInput.value = item.city || "";
      if (locInput) locInput.value = item.locality || "";
      const q = form && form.querySelector("input[name=q]");
      if (q && q !== input) q.value = "";
      close();
      if (input.dataset.autocomplete === "submit" && form) form.requestSubmit ? form.requestSubmit() : form.submit();
    };
    const render = () => {
      list.innerHTML = "";
      items.forEach((it, i) => {
        const li = document.createElement("li");
        li.id = `${list.id}-${i}`;
        li.setAttribute("role", "option");
        li.setAttribute("aria-selected", String(i === active));
        li.innerHTML = `<span><strong></strong> <small class="text-muted"></small></span><span class="ac-type"></span>`;
        li.querySelector("strong").textContent = it.label;
        li.querySelector("small").textContent = it.sub || "";
        li.querySelector(".ac-type").textContent = it.type;
        li.addEventListener("mousedown", (e) => { e.preventDefault(); choose(it); });
        list.appendChild(li);
      });
      list.hidden = !items.length;
      input.setAttribute("aria-expanded", String(!!items.length));
      input.setAttribute("aria-activedescendant", active >= 0 ? `${list.id}-${active}` : "");
    };
    input.addEventListener("input", () => {
      clearTimeout(timer);
      if (cityInput) cityInput.value = "";
      if (locInput) locInput.value = "";
      const q = input.value.trim();
      if (q.length < 2) { items = []; render(); return; }
      timer = setTimeout(async () => {
        try {
          const r = await fetch(`/api/v1/locations/autocomplete/?q=${encodeURIComponent(q)}`);
          items = (await r.json()).results || [];
          active = -1; render();
        } catch (_) { /* offline: keep free text */ }
      }, 200);
    });
    input.addEventListener("keydown", (e) => {
      if (list.hidden) return;
      if (e.key === "ArrowDown") { active = Math.min(active + 1, items.length - 1); render(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { active = Math.max(active - 1, 0); render(); e.preventDefault(); }
      else if (e.key === "Enter" && active >= 0) { choose(items[active]); e.preventDefault(); }
      else if (e.key === "Escape") close();
    });
    input.addEventListener("blur", () => setTimeout(close, 150));
  });

  // ---- AJAX search filters with shareable URLs ------------------------------
  const filterForm = $("#filter-form");
  const results = $("#results");
  if (filterForm && results) {
    const buildQuery = () => {
      const fd = new FormData(filterForm);
      const params = new URLSearchParams();
      for (const [k, v] of fd.entries()) if (v !== "" && k !== "csrfmiddlewaretoken" && k !== "website") params.append(k, v);
      return params;
    };
    const load = async (url, push = true) => {
      results.classList.add("results-loading");
      results.setAttribute("aria-busy", "true");
      try {
        const sep = url.includes("?") ? "&" : "?";
        const r = await fetch(url + sep + "partial=1", { headers: { "X-Requested-With": "fetch" } });
        const data = await r.json();
        results.innerHTML = data.html;
        const count = $("#result-count-live");
        if (count) count.textContent = `${data.total} properties found`;
        if (push) history.pushState({ ncr: true }, "", url);
        bindResults();
      } catch (_) {
        window.location = url;
      } finally {
        results.classList.remove("results-loading");
        results.removeAttribute("aria-busy");
      }
    };
    let debounce;
    filterForm.addEventListener("change", (e) => {
      if (e.target.matches("[data-no-auto]")) return;
      clearTimeout(debounce);
      debounce = setTimeout(() => load(`${filterForm.action || location.pathname}?${buildQuery()}`), 250);
    });
    filterForm.addEventListener("submit", (e) => {
      e.preventDefault();
      load(`${filterForm.action || location.pathname}?${buildQuery()}`);
      const sheet = $("#filterSheet");
      if (sheet && window.bootstrap) bootstrap.Offcanvas.getInstance(sheet)?.hide();
    });
    window.addEventListener("popstate", () => load(location.href, false));
    function bindResults() {
      $$("a[data-ajax-link]", results).forEach((a) => a.addEventListener("click", (e) => {
        e.preventDefault(); load(a.href); results.scrollIntoView({ behavior: "smooth", block: "start" });
      }));
      const sort = $("#sort-select", results);
      if (sort) sort.addEventListener("change", () => {
        const url = new URL(location.href);
        url.searchParams.set("sort", sort.value); url.searchParams.delete("page");
        load(url.pathname + url.search);
      });
      bindCards(results);
      initMap();
    }
    bindResults();
  }

  // ---- Favourites and compare ----------------------------------------------
  function bindCards(root = document) {
    $$("[data-fav]:not([data-bound])", root).forEach((btn) => {
      btn.dataset.bound = "1";
      btn.addEventListener("click", async (e) => {
        e.preventDefault();
        const r = await post(`/favorite/${btn.dataset.fav}/`);
        const data = await r.json();
        if (r.status === 401 && data.login_url) { window.location = data.login_url; return; }
        if (data.ok) {
          btn.setAttribute("aria-pressed", String(data.saved));
          btn.setAttribute("aria-label", data.saved ? "Remove from favourites" : "Save to favourites");
          toast(data.message);
        }
      });
    });
    $$("[data-compare]:not([data-bound])", root).forEach((el) => {
      el.dataset.bound = "1";
      el.addEventListener("change", async () => {
        const r = await post(`/compare/${el.dataset.compare}/`);
        const data = await r.json();
        if (!data.ok) { el.checked = !el.checked; toast(data.message, "error"); return; }
        toast(data.message);
        updateCompare(data.count);
      });
    });
  }
  function updateCompare(count) {
    const pill = $("#compare-pill");
    if (!pill) return;
    pill.hidden = count === 0;
    $("#compare-count", pill).textContent = count;
  }
  bindCards();

  // ---- AJAX forms (enquiry, number reveal, brochure) -------------------------
  $$("form[data-ajax]").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!form.checkValidity()) { form.classList.add("was-validated"); return; }
      const btn = form.querySelector("[type=submit]");
      const status = form.querySelector("[data-form-status]");
      btn && (btn.disabled = true);
      $$(".is-invalid", form).forEach((el) => el.classList.remove("is-invalid"));
      $$(".invalid-feedback[data-js]", form).forEach((el) => el.remove());
      try {
        const r = await post(form.action, new FormData(form));
        const data = await r.json();
        if (data.ok) {
          if (form.dataset.ajax === "reveal") {
            const out = $(form.dataset.target);
            if (out) {
              out.hidden = false;
              const a = out.querySelector("a[data-phone]");
              if (a && data.tel) { a.href = "tel:" + data.tel; a.textContent = data.phone; }
              else if (a) { a.textContent = "Our team will call you shortly"; a.removeAttribute("href"); }
            }
            form.hidden = true;
          } else {
            form.reset();
            if (status) { status.className = "alert alert-success mt-3"; status.textContent = data.message; status.hidden = false; }
            if (data.brochure) window.open(data.brochure, "_blank", "noopener");
          }
          toast(data.message || "Done");
          if (window.gtag) gtag("event", form.dataset.ajax === "reveal" ? "number_reveal" : "generate_lead");
        } else if (data.errors) {
          Object.entries(data.errors).forEach(([name, errs]) => {
            const field = form.querySelector(`[name$="${name}"]`);
            if (!field) return;
            field.classList.add("is-invalid");
            const fb = document.createElement("div");
            fb.className = "invalid-feedback d-block"; fb.dataset.js = "1";
            fb.textContent = errs.join(" ");
            field.closest(".form-check, .mb-3, div")?.appendChild(fb);
          });
          toast("Please correct the highlighted fields.", "error");
        } else {
          toast(data.message || "Something went wrong.", "error");
        }
      } catch (_) {
        form.removeAttribute("data-ajax"); form.submit();
      } finally {
        btn && (btn.disabled = false);
      }
    });
  });

  // Toggle preferred date for site visits
  $$("select[name$=enquiry_type]").forEach((sel) => {
    const wrap = sel.form && sel.form.querySelector("[data-visit-date]");
    if (!wrap) return;
    const sync = () => { wrap.hidden = sel.value !== "site_visit"; };
    sel.addEventListener("change", sync); sync();
  });

  // ---- Click tracking (call / WhatsApp) -------------------------------------
  $$("[data-track]").forEach((a) => a.addEventListener("click", () => {
    const [channel, id] = a.dataset.track.split(":");
    fetch(`/track/${channel}/${id}/`, { method: "POST", keepalive: true, credentials: "same-origin",
      headers: { "X-CSRFToken": csrf(), "X-Requested-With": "fetch" } }).catch(() => {});
    if (window.gtag) gtag("event", channel === "whatsapp" ? "whatsapp_click" : "call_click");
  }));

  // ---- Share ---------------------------------------------------------------
  $$("[data-share]").forEach((btn) => btn.addEventListener("click", async () => {
    const data = { title: document.title, url: btn.dataset.share || location.href };
    if (navigator.share) { try { await navigator.share(data); } catch (_) {} return; }
    try { await navigator.clipboard.writeText(data.url); toast("Link copied"); } catch (_) { prompt("Copy this link", data.url); }
  }));

  // ---- Area unit toggle (sq ft / sq m / sq yd) --------------------------------
  const unitSelect = $("#area-unit-toggle");
  if (unitSelect) {
    const factors = { sqft: 1, sqm: 0.092903, sqyd: 1 / 9 };
    const labels = { sqft: "sq ft", sqm: "sq m", sqyd: "sq yd" };
    unitSelect.addEventListener("change", () => {
      $$("[data-area-sqft]").forEach((el) => {
        const v = parseFloat(el.dataset.areaSqft) * factors[unitSelect.value];
        el.textContent = `${Math.round(v).toLocaleString("en-IN")} ${labels[unitSelect.value]}`;
      });
    });
  }

  // ---- EMI calculator (widget + tool page) ------------------------------------
  $$("[data-emi]").forEach((box) => {
    const amount = $("[name=amount]", box), rate = $("[name=rate]", box), years = $("[name=years]", box);
    const out = (k) => $(`[data-out=${k}]`, box);
    const schedule = $("[data-schedule]", box);
    const calc = () => {
      const P = parseFloat(amount.value) || 0, r = (parseFloat(rate.value) || 0) / 1200, n = (parseInt(years.value, 10) || 0) * 12;
      const emi = !P || !n ? 0 : r === 0 ? P / n : (P * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1);
      const total = emi * n;
      if (out("emi")) out("emi").textContent = inr(emi);
      if (out("interest")) out("interest").textContent = inr(total - P);
      if (out("total")) out("total").textContent = inr(total);
      if (out("amount")) out("amount").textContent = shortInr(P);
      $$("[data-mirror]", box).forEach((m) => { m.textContent = m.dataset.mirror === "rate" ? `${rate.value}%` :
        m.dataset.mirror === "years" ? `${years.value} yrs` : shortInr(P); });
      if (schedule && n) {
        let bal = P, rows = "";
        for (let y = 1; y <= n / 12; y++) {
          let pi = 0, ii = 0;
          for (let m = 0; m < 12 && bal > 0; m++) { const int = bal * r; const pr = emi - int; ii += int; pi += pr; bal -= pr; }
          rows += `<tr><td>${y}</td><td>${inr(pi)}</td><td>${inr(ii)}</td><td>${inr(Math.max(bal, 0))}</td></tr>`;
        }
        schedule.innerHTML = rows;
      }
    };
    [amount, rate, years].forEach((i) => i && i.addEventListener("input", calc));
    calc();
  });

  // ---- Post property wizard ------------------------------------------------
  const wizard = $("[data-wizard]");
  if (wizard) {
    const steps = $$(".wizard-step", wizard);
    const markers = $$(".stepper li");
    let current = 0;
    const firstError = steps.findIndex((s) => s.querySelector(".is-invalid, .invalid-feedback.d-block, .errorlist"));
    const show = (i) => {
      current = i;
      steps.forEach((s, idx) => { s.hidden = idx !== i; });
      markers.forEach((m, idx) => { m.classList.toggle("active", idx === i); m.classList.toggle("done", idx < i);
        if (idx === i) m.setAttribute("aria-current", "step"); else m.removeAttribute("aria-current"); });
      const prog = $("#wizard-progress");
      if (prog) { prog.style.width = `${((i + 1) / steps.length) * 100}%`; prog.setAttribute("aria-valuenow", i + 1); }
      wizard.scrollIntoView({ behavior: "smooth", block: "start" });
      const focusable = steps[i].querySelector("input:not([type=hidden]), select, textarea");
      focusable && focusable.focus({ preventScroll: true });
    };
    const valid = (i) => {
      const fields = $$("input, select, textarea", steps[i]).filter((f) => !f.closest("[hidden]") && f.type !== "hidden");
      for (const f of fields) if (!f.checkValidity()) { f.reportValidity(); return false; }
      return true;
    };
    $$("[data-next]", wizard).forEach((b) => b.addEventListener("click", () => { if (valid(current)) show(current + 1); }));
    $$("[data-prev]", wizard).forEach((b) => b.addEventListener("click", () => show(current - 1)));
    show(firstError >= 0 ? firstError : 0);

    // City → locality filtering
    const city = $("[name=city]", wizard), loc = $("[name=locality]", wizard);
    if (city && loc) {
      const all = $$("option", loc).map((o) => o.cloneNode(true));
      const sync = async () => {
        if (!city.value) return;
        try {
          const r = await fetch(`/api/v1/localities/?city=${city.value}`);
          const ids = new Set((await r.json()).map((l) => String(l.id)));
          const keep = loc.value;
          loc.innerHTML = "";
          all.filter((o) => !o.value || ids.has(o.value)).forEach((o) => loc.appendChild(o.cloneNode(true)));
          loc.value = ids.has(keep) ? keep : "";
        } catch (_) {}
      };
      city.addEventListener("change", sync); sync();
    }

    // Bedrooms only for types that have them
    const ptype = $("[name=property_type]", wizard);
    const bedroomTypes = (wizard.dataset.bedroomTypes || "").split(",");
    const syncType = () => {
      const show = !ptype.value || bedroomTypes.includes(ptype.value);
      $$("[data-bedroom-field]", wizard).forEach((el) => { el.hidden = !show; });
    };
    ptype && ptype.addEventListener("change", syncType); ptype && syncType();

    // Photo drag-and-drop preview
    const input = $("input[type=file][name=photos]", wizard);
    const drop = $(".dropzone", wizard), preview = $(".photo-preview[data-new]", wizard);
    if (input && drop && preview) {
      const renderPreview = () => {
        preview.innerHTML = "";
        Array.from(input.files).forEach((f, i) => {
          const fig = document.createElement("figure");
          const img = document.createElement("img");
          img.alt = f.name; img.src = URL.createObjectURL(f);
          fig.appendChild(img);
          if (i === 0) fig.insertAdjacentHTML("beforeend", '<figcaption class="badge bg-warning text-dark">Cover</figcaption>');
          preview.appendChild(fig);
        });
      };
      input.addEventListener("change", renderPreview);
      ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("dragover"); }));
      ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("dragover"); }));
      drop.addEventListener("drop", (e) => { input.files = e.dataTransfer.files; renderPreview(); });
    }
  }

  // ---- Leaflet map view ----------------------------------------------------
  function initMap() {
    const el = $("#results-map");
    if (!el || !window.L || el.dataset.ready) return;
    const points = JSON.parse(($("#map-points") || {}).textContent || "[]");
    el.dataset.ready = "1";
    const map = L.map(el).setView([28.5355, 77.391], 10);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map);
    const bounds = [];
    points.forEach((p) => {
      const m = L.marker([p.lat, p.lng]).addTo(map);
      const link = document.createElement("a"); link.href = p.url; link.textContent = p.title;
      const wrap = document.createElement("div"); wrap.appendChild(link);
      wrap.insertAdjacentHTML("beforeend", `<br><strong></strong>`); wrap.querySelector("strong").textContent = p.price;
      m.bindPopup(wrap); bounds.push([p.lat, p.lng]);
    });
    if (bounds.length) map.fitBounds(bounds, { padding: [30, 30], maxZoom: 14 });
  }
  initMap();

  // ---- Dashboard charts ----------------------------------------------------
  $$("canvas[data-chart]").forEach(async (canvas) => {
    if (!window.Chart) return;
    try {
      const r = await fetch(canvas.dataset.chart, { credentials: "same-origin" });
      const d = await r.json();
      new Chart(canvas, {
        type: "line",
        data: { labels: d.days.map((x) => x.slice(5)), datasets: [
          { label: "Views", data: d.views, borderColor: "#0F3D6E", backgroundColor: "rgba(15,61,110,.08)", fill: true, tension: .3 },
          { label: "Leads", data: d.leads, borderColor: "#F5A623", backgroundColor: "rgba(245,166,35,.15)", fill: true, tension: .3 },
        ] },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
      });
    } catch (_) {}
  });

  // Confirm destructive actions
  $$("form[data-confirm]").forEach((f) => f.addEventListener("submit", (e) => {
    if (!confirm(f.dataset.confirm)) e.preventDefault();
  }));
})();
