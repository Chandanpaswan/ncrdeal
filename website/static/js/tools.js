/* Calculators: EMI, loan eligibility, stamp duty, area converter, inline EMI on property pages */
(() => {
  "use strict";
  const { $, $$, inr } = window.NCR;
  const emi = (p, rate, n) => { const r = rate / 12 / 100; if (!p || !n) return 0; if (!r) return p / n; const f = Math.pow(1 + r, n); return (p * r * f) / (f - 1); };
  const num = (el) => parseFloat(String(el.value).replace(/,/g, "")) || 0;
  const bindRange = (input) => {
    const out = document.querySelector(`[data-out="${input.id}"]`);
    const fmt = input.dataset.fmt;
    const upd = () => { if (out) out.textContent = fmt === "inr" ? inr(input.value) : input.value + (input.dataset.suffix || ""); };
    input.addEventListener("input", upd); upd();
  };
  $$("input[type=range]").forEach(bindRange);
  // keep number + range inputs in sync
  $$("[data-sync]").forEach((a) => {
    const b = document.getElementById(a.dataset.sync);
    if (!b) return;
    a.addEventListener("input", () => { b.value = a.value; b.dispatchEvent(new Event("input")); });
    b.addEventListener("input", () => { if (a.value !== b.value) a.value = b.value; });
  });

  /* EMI calculator page */
  const ef = $("#emiForm");
  if (ef) {
    let chart;
    const calc = () => {
      const P = num(ef.principal), R = num(ef.rate), N = Math.round(num(ef.years) * 12);
      const m = emi(P, R, N), total = m * N, interest = total - P;
      $("#emiOut").textContent = inr(m, false);
      $("#emiPrincipal").textContent = inr(P);
      $("#emiInterest").textContent = inr(interest);
      $("#emiTotal").textContent = inr(total);
      if (window.Chart) {
        const data = { labels: ["Principal", "Interest"], datasets: [{ data: [P, Math.max(interest, 0)], backgroundColor: ["#0A3B35", "#D8C2A4"], borderWidth: 0 }] };
        if (chart) { chart.data = data; chart.update(); }
        else chart = new Chart($("#emiChart"), { type: "doughnut", data, options: { cutout: "70%", plugins: { legend: { position: "bottom" }, tooltip: { callbacks: { label: (c) => `${c.label}: ${inr(c.raw)}` } } } } });
      }
      // yearly schedule
      const r = R / 12 / 100; let bal = P; const rows = [];
      for (let y = 1; y <= Math.ceil(N / 12); y++) {
        let pp = 0, ii = 0;
        for (let k = 0; k < 12 && bal > 0.5; k++) { const int = bal * r; const pr = Math.min(m - int, bal); ii += int; pp += pr; bal -= pr; }
        rows.push(`<tr><td>Year ${y}</td><td>${inr(pp)}</td><td>${inr(ii)}</td><td>${inr(Math.max(bal, 0))}</td></tr>`);
      }
      $("#schedule tbody").innerHTML = rows.join("");
    };
    ef.addEventListener("input", calc); calc();
  }

  /* Loan eligibility */
  const lf = $("#eligForm");
  if (lf) {
    const calc = () => {
      const income = num(lf.income), other = num(lf.emis), rate = num(lf.rate), years = num(lf.years), foir = num(lf.foir) / 100;
      const avail = Math.max(income * foir - other, 0);
      const r = rate / 12 / 100, n = years * 12;
      const loan = r ? (avail * (Math.pow(1 + r, n) - 1)) / (r * Math.pow(1 + r, n)) : avail * n;
      $("#eligLoan").textContent = inr(loan);
      $("#eligEmi").textContent = inr(avail, false);
      $("#eligProp").textContent = inr(loan / 0.8);
    };
    lf.addEventListener("input", calc); calc();
  }

  /* Stamp duty */
  const sf = $("#stampForm");
  if (sf) {
    const rates = JSON.parse(sf.dataset.rates || "{}");
    const calc = () => {
      const st = rates[sf.state.value]; if (!st) return;
      const rate = st.rates[sf.buyer.value] || st.rates.male;
      const v = num(sf.value);
      const sd = (v * rate.sd) / 100;
      let reg = rate.flat != null ? rate.flat : (v * rate.reg) / 100;
      if (rate.cap) reg = Math.min(reg, rate.cap);
      $("#sdOut").textContent = inr(sd, false);
      $("#regOut").textContent = inr(reg, false);
      $("#sdTotal").textContent = inr(sd + reg, false);
      $("#sdRate").textContent = `${rate.sd}% stamp duty · ${rate.flat != null ? inr(rate.flat) + " flat" : rate.reg + "%"} registration${rate.cap ? " (max " + inr(rate.cap) + ")" : ""}`;
      $("#sdNote").textContent = rate.notes || "";
    };
    sf.addEventListener("input", calc); sf.addEventListener("change", calc); calc();
  }

  /* Area converter (1 unit in sq ft) */
  const af = $("#areaForm");
  if (af) {
    const F = { sqft: 1, sqyd: 9, sqm: 10.7639, acre: 43560, hectare: 107639.104, bigha: 27000, marla: 272.25, kanal: 5445 };
    const calc = () => {
      const sqft = num(af.value) * F[af.unit.value];
      $$("[data-unit]").forEach((el) => {
        const v = sqft / F[el.dataset.unit];
        el.textContent = v >= 100 ? Math.round(v).toLocaleString("en-IN") : v.toLocaleString("en-IN", { maximumFractionDigits: 4 });
      });
    };
    af.addEventListener("input", calc); af.addEventListener("change", calc); calc();
  }

  /* Inline EMI box on property detail */
  const box = $("#emiInline");
  if (box) {
    const price = parseFloat(box.dataset.price);
    const calc = () => {
      const dp = num($("#emiDown")) / 100, rate = num($("#emiRate")), yrs = num($("#emiYears"));
      const P = price * (1 - dp);
      $("#emiInlineLoan").textContent = inr(P);
      $("#emiInlineOut").textContent = inr(emi(P, rate, yrs * 12), false);
    };
    box.addEventListener("input", calc); calc();
  }

  /* sq ft / sq m / sq yd toggle on detail pages */
  $$("[data-area-toggle]").forEach((b) => b.addEventListener("click", () => {
    const unit = b.dataset.areaToggle; const F = { sqft: 1, sqm: 10.7639, sqyd: 9 }; const L = { sqft: "sq ft", sqm: "sq m", sqyd: "sq yd" };
    $$("[data-area-sqft]").forEach((el) => { const v = parseFloat(el.dataset.areaSqft) / F[unit]; el.textContent = `${Math.round(v).toLocaleString("en-IN")} ${L[unit]}`; });
    $$("[data-area-toggle]").forEach((x) => x.classList.toggle("active", x === b));
  }));
})();
