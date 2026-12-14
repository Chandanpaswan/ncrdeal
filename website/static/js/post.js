/* Post Property: 4-step form with validation, dependent selects, map pin and photo previews */
(() => {
  "use strict";
  const { $, $$, api, toast } = window.NCR;
  const form = $("#postForm");
  if (!form) return;
  const steps = $$(".step", form);
  const marks = $$(".stepper .st");
  const typeMeta = JSON.parse(form.dataset.types || "{}");
  let current = parseInt(form.dataset.start || "1", 10) - 1;

  function show(i) {
    current = Math.max(0, Math.min(i, steps.length - 1));
    steps.forEach((s, k) => s.classList.toggle("active", k === current));
    marks.forEach((m, k) => { m.classList.toggle("active", k === current); m.classList.toggle("done", k < current); });
    $("#prevBtn").classList.toggle("invisible", current === 0);
    $("#nextBtn").classList.toggle("d-none", current === steps.length - 1);
    $("#submitBtn").classList.toggle("d-none", current !== steps.length - 1);
    $("#stepLabel").textContent = `Step ${current + 1} of ${steps.length}`;
    if (current === 1) setTimeout(initMap, 50);
    window.scrollTo({ top: form.getBoundingClientRect().top + window.scrollY - 100, behavior: "smooth" });
  }

  function err(el, msg) {
    el.classList.add("is-invalid");
    let fb = el.parentElement.querySelector(".invalid-feedback.js");
    if (!fb) { fb = document.createElement("div"); fb.className = "invalid-feedback js"; el.parentElement.appendChild(fb); }
    fb.textContent = msg;
  }

  function validate(i) {
    const s = steps[i];
    $$(".is-invalid", s).forEach((e) => e.classList.remove("is-invalid"));
    $$(".invalid-feedback.js", s).forEach((e) => e.remove());
    let ok = true;
    const need = (name, msg) => {
      const els = form.elements[name];
      if (!els) return;
      const isGroup = els instanceof RadioNodeList;
      const val = isGroup ? Array.from(els).some((e) => e.checked) : els.value.trim() !== "";
      if (!val) { ok = false; if (isGroup) { const g = s.querySelector(`[data-group="${name}"]`); g && (g.insertAdjacentHTML("beforeend", `<div class="invalid-feedback js">${msg}</div>`)); } else err(els, msg); }
    };
    if (i === 0) { need("listing_type", "Choose sell, rent or PG."); need("property_type", "Choose a property type."); need("posted_by_type", "Tell us who is posting."); }
    if (i === 1) { need("city", "Choose a city."); need("locality", "Choose a locality."); }
    if (i === 2) {
      const meta = typeMeta[form.property_type.value] || {};
      if (meta.bed && meta.cat === "residential" && form.listing_type.value !== "pg") need("bedrooms", "Enter bedrooms.");
      if (!form.super_area.value && !form.carpet_area.value && !form.plot_area.value) { ok = false; err(form.super_area, "Enter at least one area."); }
      need("price", "Enter the price.");
      if (form.price.value && Number(form.price.value) <= 0) { ok = false; err(form.price, "Enter a valid price."); }
      const pos = form.querySelector("[name=possession_status]:checked") || form.possession_status;
      if (pos && pos.value === "under_construction" && !form.possession_date.value) { ok = false; err(form.possession_date, "Add the possession month."); }
    }
    if (!ok) s.querySelector(".is-invalid, .invalid-feedback.js")?.scrollIntoView({ behavior: "smooth", block: "center" });
    return ok;
  }

  $("#nextBtn").addEventListener("click", () => { if (validate(current)) show(current + 1); });
  $("#prevBtn").addEventListener("click", () => show(current - 1));
  form.addEventListener("submit", (e) => {
    const action = e.submitter && e.submitter.value;
    if (action === "draft") return;
    for (let i = 0; i < steps.length - 1; i++) if (!validate(i)) { e.preventDefault(); show(i); return; }
    if (!form.consent.checked) { e.preventDefault(); err(form.consent, "Please confirm the details."); }
  });

  // Type-dependent fields
  function applyType() {
    const meta = typeMeta[form.property_type.value] || {};
    const lt = (form.querySelector("[name=listing_type]:checked") || {}).value;
    $$("[data-show-if-bed]").forEach((el) => el.classList.toggle("d-none", meta.bed === false));
    $$("[data-show-if-plot]").forEach((el) => el.classList.toggle("d-none", meta.slug && meta.slug.indexOf("plot") === -1 && meta.cat !== "agricultural" && meta.slug !== "commercial-land" && meta.slug !== "villa" && meta.slug !== "farm-house"));
    $$("[data-show-if-rent]").forEach((el) => el.classList.toggle("d-none", lt === "sale"));
    $$("[data-show-if-sale]").forEach((el) => el.classList.toggle("d-none", lt !== "sale"));
    const pl = $("#priceLabel"); if (pl) pl.textContent = lt === "sale" ? "Expected price (₹)" : "Monthly rent (₹)";
    const pos = form.querySelector("[name=possession_status]");
    $$("[data-show-if-uc]").forEach((el) => el.classList.toggle("d-none", pos && pos.value !== "under_construction"));
  }
  form.addEventListener("change", (e) => { if (["property_type", "listing_type", "possession_status"].includes(e.target.name)) applyType(); });
  applyType();

  // Price in words
  const price = form.price, words = $("#priceWords");
  const updWords = () => { words.textContent = price.value ? window.NCR.inr(price.value) : ""; };
  price.addEventListener("input", updWords); updWords();

  // City -> localities + projects
  const city = form.city, loc = form.locality, proj = form.project;
  async function loadCity(keep = false) {
    if (!city.value) return;
    const [l, p] = await Promise.all([api(`/api/v1/localities/?city=${city.value}`), api(`/api/v1/projects/?city=${city.value}`)]);
    const lv = keep ? loc.value : "", pv = keep ? proj.value : "";
    loc.innerHTML = '<option value="">Select locality</option>' + l.results.map((x) => `<option value="${x.id}" data-lat="${x.lat || ""}" data-lng="${x.lng || ""}" data-pin="${x.pincode || ""}">${x.name}</option>`).join("");
    proj.innerHTML = '<option value="">Not in list / independent</option>' + p.results.map((x) => `<option value="${x.id}" data-loc="${x.locality_id}">${x.name} – ${x.locality}</option>`).join("");
    loc.value = lv; proj.value = pv;
  }
  city.addEventListener("change", () => loadCity(false));
  if (city.value) loadCity(true);
  loc.addEventListener("change", () => {
    const o = loc.selectedOptions[0];
    if (o && o.dataset.pin && !form.pincode.value) form.pincode.value = o.dataset.pin;
    if (o && o.dataset.lat && map) { map.setView([o.dataset.lat, o.dataset.lng], 15); }
    $$("option", proj).forEach((op) => { op.hidden = !!op.dataset.loc && loc.value && op.dataset.loc !== loc.value; });
  });

  // Map pin
  let map, marker;
  function initMap() {
    const el = $("#pick-map");
    if (!el || map || !window.L) return;
    const lat = parseFloat(form.latitude.value) || 28.57, lng = parseFloat(form.longitude.value) || 77.32;
    map = L.map(el).setView([lat, lng], form.latitude.value ? 15 : 10);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
    const set = (ll) => {
      if (marker) marker.setLatLng(ll); else marker = L.marker(ll, { draggable: true }).addTo(map).on("dragend", (e) => set(e.target.getLatLng()));
      form.latitude.value = ll.lat.toFixed(6); form.longitude.value = ll.lng.toFixed(6);
    };
    if (form.latitude.value) set({ lat, lng });
    map.on("click", (e) => set(e.latlng));
  }

  // Photos
  const input = form.querySelector("input[type=file][name=photos]");
  const zone = $("#dropzone"), thumbs = $("#newThumbs");
  let files = [];
  const maxPhotos = parseInt(form.dataset.maxPhotos || "20", 10);
  const existing = () => $$("#existingThumbs .t").filter((t) => !t.classList.contains("opacity-25")).length;
  function sync() {
    const dt = new DataTransfer();
    files.forEach((f) => dt.items.add(f));
    input.files = dt.files;
    thumbs.innerHTML = "";
    files.forEach((f, i) => {
      const t = document.createElement("div"); t.className = "t" + (i === 0 && !existing() ? " cover" : "");
      const img = document.createElement("img"); img.alt = f.name; img.src = URL.createObjectURL(f);
      t.appendChild(img);
      if (i === 0 && !existing()) t.insertAdjacentHTML("beforeend", '<span class="tag">COVER</span>');
      const rm = document.createElement("button"); rm.type = "button"; rm.className = "rm"; rm.setAttribute("aria-label", "Remove photo"); rm.innerHTML = '<i class="bi bi-x"></i>';
      rm.onclick = () => { files.splice(i, 1); sync(); };
      t.appendChild(rm);
      if (i > 0) { const mk = document.createElement("button"); mk.type = "button"; mk.className = "mk"; mk.textContent = "Make cover"; mk.onclick = () => { files.unshift(files.splice(i, 1)[0]); sync(); }; t.appendChild(mk); }
      thumbs.appendChild(t);
    });
    $("#photoCount").textContent = `${files.length + existing()} / ${maxPhotos}`;
  }
  function add(list) {
    for (const f of list) {
      if (!/image\/(jpeg|png|webp)/.test(f.type)) { toast(`${f.name}: only JPG, PNG or WebP`, false); continue; }
      if (f.size > 10 * 1024 * 1024) { toast(`${f.name}: larger than 10 MB`, false); continue; }
      if (files.length + existing() >= maxPhotos) { toast(`Up to ${maxPhotos} photos`, false); break; }
      files.push(f);
    }
    sync();
  }
  if (zone) {
    zone.addEventListener("click", () => input.click());
    zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
    input.addEventListener("change", () => { const l = Array.from(input.files); files = []; add(l); });
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("drag"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("drag"); }));
    zone.addEventListener("drop", (e) => add(Array.from(e.dataTransfer.files)));
  }
  $$("#existingThumbs [data-del]").forEach((b) => b.addEventListener("click", () => {
    const t = b.closest(".t"); const cb = t.querySelector("input[name=delete_images]");
    cb.checked = !cb.checked; t.classList.toggle("opacity-25", cb.checked); sync();
  }));

  // Description helper
  $("#suggestDesc")?.addEventListener("click", () => {
    const ta = form.description;
    const typeName = form.property_type.selectedOptions[0]?.text || "property";
    const locName = loc.selectedOptions[0]?.text || "";
    const bhk = form.bedrooms.value ? `${form.bedrooms.value} BHK ` : "";
    const furn = form.furnishing.selectedOptions[0]?.text || "";
    ta.value = `Well-maintained ${bhk}${typeName.toLowerCase()} in ${locName}. ${furn && furn !== "---------" ? furn + ". " : ""}` +
      "Highlights: good natural light and ventilation, covered parking, power backup and 24x7 security. " +
      "Close to schools, hospitals, markets and public transport. Available for site visits on request.";
  });

  show(current);
})();
