/* NCR Deal — global behaviour (vanilla ES6, no build step) */
(() => {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const AUTH = document.body.dataset.auth === "1";

  function csrf() {
    const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : ($("[name=csrfmiddlewaretoken]") || {}).value || "";
  }

  async function api(url, { method = "GET", body = null, form = false } = {}) {
    const opts = { method, headers: { "X-CSRFToken": csrf(), "X-Requested-With": "fetch", Accept: "application/json" }, credentials: "same-origin" };
    if (body) {
      if (form) opts.body = body;
      else { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
    }
    const res = await fetch(url, opts);
    let data = {};
    try { data = await res.json(); } catch (e) { /* empty */ }
    if (!res.ok) {
      const err = new Error((data.error && data.error.message) || (res.status === 403 ? "Please log in to continue." : "Something went wrong. Please try again."));
      err.status = res.status; err.data = data; throw err;
    }
    return data;
  }

  function toast(msg, ok = true) {
    const wrap = $("#toasts");
    if (!wrap) return alert(msg);
    const el = document.createElement("div");
    el.className = `toast align-items-center ${ok ? "ok" : "err"}`;
    el.setAttribute("role", ok ? "status" : "alert");
    el.innerHTML = `<div class="d-flex"><div class="toast-body"></div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>`;
    el.querySelector(".toast-body").textContent = msg;
    wrap.appendChild(el);
    const t = new bootstrap.Toast(el, { delay: 4500 });
    t.show();
    el.addEventListener("hidden.bs.toast", () => el.remove());
  }

  function track(event, params = {}) {
    if (window.gtag) window.gtag("event", event, params);
    (window.dataLayer = window.dataLayer || []).push({ event, ...params });
  }

  // Indian price format, mirrors apps.core.utils.format_inr
  function inr(v, short = true) {
    v = Number(v || 0);
    const trim = (x) => x.toFixed(2).replace(/\.?0+$/, "");
    if (short && v >= 1e7) return "₹" + trim(v / 1e7) + " Cr";
    if (short && v >= 1e5) return "₹" + trim(v / 1e5) + " Lakh";
    return "₹" + Math.round(v).toLocaleString("en-IN");
  }

  window.NCR = { api, toast, csrf, inr, track, $, $$ };

  /* ---------- login gate (OTP modal) ---------- */
  let afterLogin = null;
  function requireLogin(next) {
    if (AUTH) return true;
    afterLogin = next;
    const m = $("#loginModal");
    if (m) bootstrap.Modal.getOrCreateInstance(m).show();
    else window.location = "/accounts/login/?next=" + encodeURIComponent(location.pathname);
    return false;
  }
  window.NCR.requireLogin = requireLogin;

  const otpModal = $("#loginModal");
  if (otpModal) {
    const phoneForm = $("#otpPhoneForm", otpModal), codeForm = $("#otpCodeForm", otpModal);
    let phone = "";
    phoneForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = phoneForm.querySelector("button[type=submit]");
      const fb = $(".invalid-feedback", phoneForm);
      fb.textContent = "";
      phone = phoneForm.phone.value.trim();
      btn.disabled = true;
      try {
        const d = await api("/api/v1/auth/otp/send/", { method: "POST", body: { phone } });
        $(".otp-sent", codeForm).textContent = d.message + (d.dev_otp ? ` (Development code: ${d.dev_otp})` : "");
        phoneForm.classList.add("d-none"); codeForm.classList.remove("d-none");
        codeForm.code.focus();
      } catch (err) { fb.textContent = err.message; }
      btn.disabled = false;
    });
    codeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fb = $(".invalid-feedback", codeForm);
      fb.textContent = "";
      try {
        const d = await api("/api/v1/auth/otp/verify/", { method: "POST", body: { phone, code: codeForm.code.value.trim() } });
        if (d.new_user) { window.location = d.next + "?next=" + encodeURIComponent(location.pathname); return; }
        document.body.dataset.auth = "1";
        if (afterLogin) { await afterLogin(); }
        window.location.reload();
      } catch (err) { fb.textContent = err.message; }
    });
    $("#otpBack", otpModal)?.addEventListener("click", () => { codeForm.classList.add("d-none"); phoneForm.classList.remove("d-none"); });
  }

  /* ---------- favourites ---------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-fav]");
    if (!btn) return;
    e.preventDefault(); e.stopPropagation();
    const id = btn.dataset.fav;
    const doToggle = async () => {
      const saved = btn.classList.contains("saved");
      try {
        await api(`/api/v1/favorites/${id}/`, { method: saved ? "DELETE" : "POST" });
        $$(`[data-fav="${id}"]`).forEach((b) => { b.classList.toggle("saved", !saved); b.setAttribute("aria-pressed", String(!saved)); });
        toast(saved ? "Removed from favourites" : "Saved to favourites");
        if (!saved) track("add_to_wishlist", { property_id: id });
      } catch (err) { toast(err.message, false); }
    };
    if (requireLogin(doToggle)) doToggle();
  });

  /* ---------- compare ---------- */
  function updateTray(count) {
    const tray = $("#compareTray");
    if (!tray) return;
    $("#compareCount").textContent = count;
    tray.classList.toggle("show", count > 0);
  }
  document.addEventListener("change", async (e) => {
    const cb = e.target.closest("[data-compare]");
    if (!cb) return;
    try {
      const d = await api(`/compare/toggle/${cb.dataset.compare}/`, { method: "POST" });
      $$(`[data-compare="${cb.dataset.compare}"]`).forEach((c) => (c.checked = d.added));
      updateTray(d.count);
    } catch (err) { cb.checked = !cb.checked; toast(err.message, false); }
  });

  /* ---------- enquiry forms (AJAX, inline validation) ---------- */
  function validPhone(v) { const d = v.replace(/\D/g, "").replace(/^(91|0)(?=\d{10}$)/, ""); return /^[6-9]\d{9}$/.test(d); }
  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("form[data-enquiry]");
    if (!form) return;
    e.preventDefault();
    $$(".is-invalid", form).forEach((el) => el.classList.remove("is-invalid"));
    $$(".invalid-feedback.js", form).forEach((el) => el.remove());
    const fd = new FormData(form);
    const errs = {};
    if (!(fd.get("name") || "").trim()) errs.name = "Please enter your name.";
    if (!validPhone(fd.get("phone") || "")) errs.phone = "Enter a valid 10-digit mobile number.";
    const email = (fd.get("email") || "").trim();
    if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) errs.email = "Enter a valid email address.";
    if (form.consent && !form.consent.checked) errs.consent = "Please agree to be contacted.";
    const showErr = (name, msg) => {
      const input = form.elements[name];
      if (!input) return toast(msg, false);
      input.classList.add("is-invalid");
      input.setAttribute("aria-invalid", "true");
      const fb = document.createElement("div");
      fb.className = "invalid-feedback js"; fb.id = `${form.id || "f"}-${name}-err`; fb.textContent = msg;
      input.setAttribute("aria-describedby", fb.id);
      (input.closest(".form-check") || input).insertAdjacentElement("afterend", fb);
    };
    if (Object.keys(errs).length) { Object.entries(errs).forEach(([k, v]) => showErr(k, v)); form.querySelector(".is-invalid")?.focus(); return; }
    const body = Object.fromEntries(fd.entries());
    body.consent = !!form.consent?.checked;
    ["property", "project"].forEach((k) => { if (body[k]) body[k] = parseInt(body[k], 10); else delete body[k]; });
    delete body.csrfmiddlewaretoken;
    const btn = form.querySelector("[type=submit]");
    const label = btn.innerHTML; btn.disabled = true; btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Sending…';
    try {
      const d = await api("/api/v1/enquiries/", { method: "POST", body });
      track("generate_lead", { enquiry_type: body.enquiry_type, source: body.source });
      const done = form.closest("[data-enquiry-wrap]") || form.parentElement;
      if (body.enquiry_type === "number_reveal" && d.phone !== undefined) {
        const out = $("#revealResult");
        if (out) {
          out.innerHTML = `<p class="mb-1 fw-semibold"></p><a class="btn btn-primary w-100 mb-2" data-track="call_click"></a><a class="btn btn-whatsapp w-100" target="_blank" rel="noopener" data-track="whatsapp_click"><i class="bi bi-whatsapp"></i> WhatsApp</a><p class="small text-muted mt-2 mb-0"></p>`;
          out.querySelector("p").textContent = d.name;
          const call = out.querySelector(".btn-primary"); call.href = "tel:+91" + d.phone; call.innerHTML = `<i class="bi bi-telephone"></i> +91 ${d.phone.slice(0, 5)} ${d.phone.slice(5)}`;
          const wa = out.querySelector(".btn-whatsapp"); wa.href = `https://wa.me/91${d.whatsapp || d.phone}?text=${encodeURIComponent(form.dataset.watext || "Hi, I saw your listing on NCR Deal")}`;
          out.querySelector(".small").textContent = d.message;
          form.classList.add("d-none"); out.classList.remove("d-none");
        }
        return;
      }
      if (d.brochure) { window.open(d.brochure, "_blank"); }
      done.innerHTML = `<div class="text-center py-4"><div class="display-6 text-success mb-2"><i class="bi bi-check-circle"></i></div><p class="fw-semibold mb-1">Enquiry sent</p><p class="text-muted small mb-0"></p></div>`;
      done.querySelector(".small").textContent = d.message;
    } catch (err) {
      if (err.data?.error?.fields) Object.entries(err.data.error.fields).forEach(([k, v]) => showErr(k, v[0]));
      else toast(err.message, false);
    } finally { btn.disabled = false; btn.innerHTML = label; }
  });

  // Set enquiry type from buttons (callback / site visit / question)
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-enquiry-type]");
    if (!b) return;
    const form = document.getElementById(b.dataset.target || "enquiryForm");
    if (!form) return;
    form.enquiry_type.value = b.dataset.enquiryType;
    $$("[data-enquiry-type]", b.parentElement).forEach((x) => x.classList.toggle("active", x === b));
    if (b.dataset.message && form.message && !form.message.value) form.message.value = b.dataset.message;
  });

  // Analytics for call / WhatsApp clicks
  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-track]");
    if (a) track(a.dataset.track, { page: location.pathname });
  });

  /* ---------- share ---------- */
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-share]");
    if (!b) return;
    e.preventDefault();
    const url = b.dataset.url || location.href, title = b.dataset.title || document.title;
    if (b.dataset.share === "copy") {
      try { await navigator.clipboard.writeText(url); toast("Link copied"); } catch (err) { prompt("Copy this link", url); }
    } else if (b.dataset.share === "native" && navigator.share) {
      navigator.share({ title, url }).catch(() => {});
    }
  });

  /* ---------- location autocomplete ---------- */
  function autocomplete(input) {
    const list = document.createElement("div");
    list.className = "ac-list"; list.setAttribute("role", "listbox"); list.id = input.id + "-list";
    input.setAttribute("role", "combobox"); input.setAttribute("aria-autocomplete", "list"); input.setAttribute("aria-controls", list.id); input.setAttribute("aria-expanded", "false");
    input.parentElement.appendChild(list);
    let timer, items = [], idx = -1;
    const icons = { city: "bi-geo-alt", locality: "bi-pin-map", project: "bi-buildings", builder: "bi-person-badge" };
    const close = () => { list.classList.remove("show"); input.setAttribute("aria-expanded", "false"); idx = -1; };
    const choose = (it) => {
      const form = input.closest("form");
      if (form && form.dataset.acMode === "search") {
        input.value = it.label;
        const set = (n, v) => { let el = form.elements[n]; if (!el) { el = document.createElement("input"); el.type = "hidden"; el.name = n; form.appendChild(el); } el.value = v; };
        if (it.type === "city") { set("city", it.slug); set("locality", ""); input.value = ""; }
        else if (it.type === "locality") { set("city", it.city); set("locality", it.slug); input.value = ""; }
        else { window.location = it.url; return; }
        const citySel = form.querySelector("select[name=city]"); if (citySel) citySel.value = it.city || "";
        close(); form.requestSubmit ? form.requestSubmit() : form.submit();
      } else { window.location = it.url; }
    };
    const render = () => {
      list.innerHTML = "";
      items.forEach((it, i) => {
        const a = document.createElement("a");
        a.className = "ac-item" + (i === idx ? " active" : ""); a.href = it.url; a.setAttribute("role", "option"); a.id = `${list.id}-${i}`;
        a.innerHTML = `<i class="bi ${icons[it.type] || "bi-search"}"></i><span><span class="lbl"></span><small></small></span><span class="ac-type"></span>`;
        a.querySelector(".lbl").textContent = it.label; a.querySelector("small").textContent = it.sub || ""; a.querySelector(".ac-type").textContent = it.type;
        a.addEventListener("mousedown", (ev) => { ev.preventDefault(); choose(it); });
        list.appendChild(a);
      });
      list.classList.toggle("show", items.length > 0);
      input.setAttribute("aria-expanded", String(items.length > 0));
      if (idx >= 0) input.setAttribute("aria-activedescendant", `${list.id}-${idx}`);
    };
    input.addEventListener("input", () => {
      clearTimeout(timer);
      const q = input.value.trim();
      if (q.length < 2) { items = []; render(); return; }
      timer = setTimeout(async () => {
        try { items = (await api("/api/v1/locations/autocomplete/?q=" + encodeURIComponent(q))).results; idx = -1; render(); } catch (e) { /* ignore */ }
      }, 180);
    });
    input.addEventListener("keydown", (e) => {
      if (!list.classList.contains("show")) return;
      if (e.key === "ArrowDown") { idx = Math.min(idx + 1, items.length - 1); render(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { idx = Math.max(idx - 1, 0); render(); e.preventDefault(); }
      else if (e.key === "Enter" && idx >= 0) { e.preventDefault(); choose(items[idx]); }
      else if (e.key === "Escape") close();
    });
    input.addEventListener("blur", () => setTimeout(close, 150));
  }
  $$("[data-autocomplete]").forEach(autocomplete);

  /* ---------- home search tabs ---------- */
  const hs = $("#heroSearch");
  if (hs) {
    const budgets = JSON.parse(hs.dataset.budgets || "{}");
    const fill = (lt) => {
      const sel = hs.querySelector("select[name=max_price]");
      const list = budgets[lt === "rent" || lt === "pg" ? "rent" : "sale"] || [];
      sel.innerHTML = '<option value="">Max budget</option>' + list.map((v) => `<option value="${v}">${inr(v)}</option>`).join("");
    };
    $$(".search-tabs button", hs).forEach((b) => b.addEventListener("click", () => {
      $$(".search-tabs button", hs).forEach((x) => { x.classList.toggle("active", x === b); x.setAttribute("aria-selected", String(x === b)); });
      const lt = b.dataset.lt, cat = b.dataset.cat || "", type = b.dataset.type || "";
      hs.listing_type.value = lt; hs.category.value = cat;
      const tsel = hs.querySelector("select[name=type]");
      $$("option", tsel).forEach((o) => { o.hidden = !!o.dataset.cat && ((cat === "commercial" && o.dataset.cat !== "commercial") || (cat !== "commercial" && o.dataset.cat === "commercial")); });
      tsel.value = type;
      if (b.dataset.action) hs.action = b.dataset.action; else hs.action = "/search/";
      fill(lt);
    }));
    hs.addEventListener("submit", () => { $$("input,select", hs).forEach((el) => { if (!el.value) el.disabled = true; }); });
  }

  /* ---------- city picker remembers choice ---------- */
  $$("[data-auto-submit]").forEach((el) => el.addEventListener("change", () => el.form.submit()));

  /* ---------- confirm dialogs for destructive actions ---------- */
  const confirmModal = $("#confirmModal");
  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (!form.matches("[data-confirm]") || form.dataset.confirmed) return;
    e.preventDefault();
    if (!confirmModal) { if (confirm(form.dataset.confirm)) { form.dataset.confirmed = "1"; form.submit(); } return; }
    $(".modal-body p", confirmModal).textContent = form.dataset.confirm;
    const m = bootstrap.Modal.getOrCreateInstance(confirmModal);
    const ok = $("#confirmOk", confirmModal);
    const handler = () => { form.dataset.confirmed = "1"; m.hide(); ok.removeEventListener("click", handler); form.requestSubmit ? form.requestSubmit(e.submitter) : form.submit(); };
    ok.addEventListener("click", handler);
    confirmModal.addEventListener("hidden.bs.modal", () => ok.removeEventListener("click", handler), { once: true });
    m.show();
  });

  /* ---------- report listing ---------- */
  const rf = $("#reportForm");
  if (rf) rf.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const d = await api(rf.action, { method: "POST", body: new FormData(rf), form: true });
      bootstrap.Modal.getInstance($("#reportModal"))?.hide();
      toast(d.message);
    } catch (err) { toast(err.message, false); }
  });

  /* ---------- lightbox ---------- */
  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-lightbox]");
    if (!a) return;
    e.preventDefault();
    const m = $("#lightbox");
    if (!m) return;
    const car = bootstrap.Carousel.getOrCreateInstance($("#lightboxCarousel"));
    bootstrap.Modal.getOrCreateInstance(m).show();
    car.to(parseInt(a.dataset.lightbox, 10) || 0);
  });

  /* ---------- Bootstrap tooltips ---------- */
  $$('[data-bs-toggle="tooltip"]').forEach((el) => new bootstrap.Tooltip(el));
})();

/* Auth helpers: password show/hide, submit loading state, demo account fill */
(() => {
  "use strict";
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-toggle-password]");
    if (t) {
      const input = document.getElementById(t.dataset.togglePassword);
      if (!input) return;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      t.setAttribute("aria-pressed", String(show));
      t.setAttribute("aria-label", show ? "Hide password" : "Show password");
      t.querySelector("i").className = show ? "bi bi-eye-slash" : "bi bi-eye";
      input.focus();
      return;
    }
  });

  // Loading indicator + double-submit guard for forms marked data-loading
  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (!form.matches("form[data-loading]") || e.defaultPrevented) return;
    const btn = form.querySelector("[type=submit]");
    if (!btn) return;
    if (form.dataset.submitting) { e.preventDefault(); return; }
    form.dataset.submitting = "1";
    btn.disabled = true;
    btn.setAttribute("aria-busy", "true");
    btn.insertAdjacentHTML("afterbegin", '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>');
    const label = btn.querySelector(".btn-label");
    if (label) { label.dataset.text = label.textContent; label.textContent = "Please wait…"; }
  });
  // Restore buttons when the page is shown from the back/forward cache
  window.addEventListener("pageshow", () => {
    document.querySelectorAll("form[data-submitting]").forEach((f) => {
      delete f.dataset.submitting;
      const btn = f.querySelector("[type=submit]");
      if (!btn) return;
      btn.disabled = false; btn.removeAttribute("aria-busy");
      btn.querySelector(".spinner-border")?.remove();
      const label = btn.querySelector(".btn-label");
      if (label && label.dataset.text) label.textContent = label.dataset.text;
    });
  });
})();
