(function () {
  var cc = "us";
  var tr = "core";
  var ORIGIN = "https://civicpolicydesk.xyz";
  var DEFAULTS = {
    us: { core: [85000, 2, "Annual MAGI ($)", "Children under 17"], life: [72000, 4000, "Family AGI ($)", "Tuition ($/yr)"], admin: [95000, 1, "1099 Net Profit ($)", "Filing (1=Single, 2=MFJ)"] },
    de: { core: [38000, 28000, "Haushalts-zvE (€)", "Heizungskosten (€)"], life: [92000, 12, "Paar-zvE (€)", "Bezugsmonate (1-14)"], admin: [3200, 2, "Brutto/Monat (€)", "Kinder im Haushalt"] },
    jp: { core: [600, 200, "世帯年収 (万円)", "省エネ改修費 (万円)"], life: [35, 12, "育休前月給 (万円)", "取得月数 (1-12)"], admin: [24, 2, "年間医療費 (万円)", "OTC医薬品購入 (万円)"] },
    ca: { core: [78000, 2, "Family AFNI (CA$)", "Children under 6"], life: [78000, 2, "Family AFNI (CA$)", "Children under 6"], admin: [95000, 4500, "Lower-Spouse Net Income (CA$)", "Family Medical Receipts (CA$)"] },
    uk: { core: [18000, 1, "Annual Income (£)", "Off-Gas Property (0/1)"], life: [8, 8, "Daily Living Points (0-20)", "Mobility Points (0-12)"], admin: [102000, 2, "Adjusted Net Income (£)", "Children in Childcare"] },
    au: { core: [110000, 36, "Family ATI (A$)", "Fortnight CCS Activity Hours"], life: [140000, 26, "Family ATI (A$)", "PPL Weeks (max 26)"], admin: [960, 850, "Annual WFH Hours", "Actual WFH Cost (A$)"] }
  };
  var PRICE = { us: "$9.90", de: "9,90 € EUR", jp: "¥980", ca: "CA$13.90", uk: "£7.90", au: "A$14.90" };

  function compute() {
    var v1 = Math.max(0, Number(document.getElementById("inVal").value) || 0);
    var v2 = Math.max(0, Number(document.getElementById("inVal2").value) || 0);
    var prog = "", est = "", note = "";
    if (cc === "us") {
      if (tr === "core") {
        var ctc = v1 <= 400000 ? v2 * 2200 : Math.max(0, v2 * 2200 - Math.ceil((v1 - 400000) / 1000) * 50);
        prog = "US 2026 Child Tax Credit ($2,200/child)";
        est = "$" + Math.round(ctc).toLocaleString("en-US");
        note = "Honest phase-out above $400k MFJ / $200k Single. Verify EITC & HSA Dec 31 cutoff.";
      } else if (tr === "life") {
        var rawA = Math.min(2000, v2) + 0.25 * Math.max(0, Math.min(2000, v2 - 2000));
        var aotc = v1 <= 160000 ? rawA : (v1 >= 180000 ? 0 : Math.round(rawA * (180000 - v1) / 20000));
        var pell = v1 <= 45000 ? 7395 : (v1 <= 75000 ? Math.round(7395 * (75000 - v1) / 30000) : 0);
        prog = "FAFSA Pell ($7,395) + AOTC ($2,500)";
        est = "$" + Math.round(aotc + pell).toLocaleString("en-US");
        note = "AOTC strictly $0 at $180k+ MFJ; exclude primary home & 401(k)/IRA on FAFSA.";
      } else {
        var seTax = v1 * 0.9235 * 0.153;
        var qbi = Math.max(0, (v1 - seTax * 0.5) * 0.20);
        prog = "1099 / Schedule C 20% QBI Deduction";
        est = "$" + Math.round(qbi).toLocaleString("en-US") + " QBI";
        note = "SE Tax est. $" + Math.round(seTax).toLocaleString("en-US") + "; meet Jan 15 Q4 Safe Harbor.";
      }
    } else if (cc === "de") {
      if (tr === "core") {
        var pct = v1 <= 40000 ? 0.80 : 0.50;
        var amt = Math.round(Math.min(v2, 28000) * pct);
        prog = "KfW 458 Heizungsförderung (max. 28.000 € Cap)";
        est = amt.toLocaleString("de-DE") + " €";
        note = "Vertrag zwingend mit aufschiebender Bedingung vor Zusage unterschreiben!";
      } else if (tr === "life") {
        var eg = v1 > 175000 ? 0 : Math.round(Math.min(1800, Math.max(300, (v1 / 12) * 0.62 * 0.65)) * Math.min(14, Math.max(1, v2)));
        prog = "Elterngeld (BEEG · 175.000 € zvE-Grenze)";
        est = eg.toLocaleString("de-DE") + " €";
        note = v1 > 175000 ? "Strikt 0 € über 175.000 € zvE (BEEG § 1 Abs. 8)." : "Steuerklassenwechsel mind. 7 Monate vor Mutterschutz.";
      } else {
        var kiz = v1 > 5800 ? 0 : Math.round(v2 * 297 * 12);
        prog = "Wohngeld Plus & Kinderzuschlag (bis 297 €/Kind)";
        est = kiz.toLocaleString("de-DE") + " €/Jahr KiZ";
        note = "Antrag vor Monatsende stellen (keine Rückwirkung) + BuT-Paket.";
      }
    } else if (cc === "jp") {
      if (tr === "core") {
        var cap = Math.round(Math.max(2.8, (v1 - 200) * 0.025 + 1.8) * 10) / 10;
        prog = "ふるさと納税上限目安＆省エネ住宅補助";
        est = "約 " + cap + "万円";
        note = "12/31決済・1/10ワンストップ必着（6自治体超は確定申告で全額復活）。";
      } else if (tr === "life") {
        var eff = Math.min(47.1, v1);
        var m1 = Math.min(v2, 6), m2 = Math.max(0, v2 - 6);
        var tot = Math.round((eff * 0.67 * m1 + eff * 0.50 * m2 + eff * 0.13 * (28 / 30)) * 10) / 10;
        prog = "育休「手取り実質10割」（上限47.1万円/月）";
        est = "約 " + tot + "万円";
        note = "雇用保険法の月給上限47.1万円で封頂。両親とも14日以上取得が+13%要件。";
      } else {
        var d1 = Math.max(0, v1 - 10);
        var d2 = Math.min(8.8, Math.max(0, v2 - 1.2));
        prog = "医療費控除 vs セルフメディケーション税制";
        est = (d1 >= d2 ? ("医療費控除 " + d1.toFixed(1) + "万円") : ("セルフメディ " + d2.toFixed(1) + "万円"));
        note = "両制度は併用不可。控除額が大きい有利な一方を選択します。";
      }
    } else if (cc === "ca") {
      if (tr === "admin") {
        var fl = Math.min(2759, v1 * 0.03);
        var cl = Math.max(0, v2 - fl);
        prog = "CRA T1 Medical Expense (3% Floor Optimizer)";
        est = "CA$" + Math.round(cl * 0.20).toLocaleString("en-US") + " credit";
        note = "Claim family receipts on the lower-income spouse to minimize the 3% floor.";
      } else {
        var b = v2 * 7997;
        var ccb = v1 <= 37487 ? b : (v1 <= 81222 ? Math.max(0, b - (v1 - 37487) * 0.135) : Math.max(0, b - (81222 - 37487) * 0.135 - (v1 - 81222) * 0.057));
        prog = "CRA CCB (CA$7,997/child) × March 1 RRSP";
        est = "CA$" + Math.round(ccb).toLocaleString("en-US") + "/yr";
        note = "Open FHSA by Dec 31 for CA$8,000 room; RRSP by Mar 1 lowers AFNI & boosts CCB.";
      }
    } else if (cc === "uk") {
      if (tr === "life") {
        var dl = v1 >= 12 ? 110.4 : (v1 >= 8 ? 73.9 : 0);
        var mb = v2 >= 12 ? 77.05 : (v2 >= 8 ? 29.2 : 0);
        prog = "UK DWP PIP 12-Descriptor Estimate";
        est = "£" + Math.round((dl + mb) * 52).toLocaleString("en-GB") + "/yr";
        note = (dl + mb === 0) ? "Strictly £0 when both Daily Living & Mobility score <8 points." : "Document >50%-of-days reliably/safely/repeatedly evidence.";
      } else if (tr === "admin") {
        var tfc = v1 > 100000 ? 0 : v2 * 2000;
        prog = "UK Tax-Free Childcare (£100k Hard Cliff)";
        est = "£" + Math.round(tfc).toLocaleString("en-GB") + "/yr";
        note = v1 > 100000 ? "Strictly £0 above £100,000 ANI unless reduced via pension/Gift Aid." : "Reconfirm every 3 months; check UC 55% taper Work Allowance.";
      } else {
        var bus = v2 >= 1 ? 9000 : 7500;
        prog = "UK Boiler Upgrade (£7.5k–£9k) & Pension Credit";
        est = "£" + bus.toLocaleString("en-GB");
        note = "£1/wk Pension Credit unlocks £3,800+/yr domino benefits (3-month backdating).";
      }
    } else {
      if (tr === "life") {
        var ppl = v1 > 373094 ? 0 : Math.round(Math.min(26, v2) * 948.10);
        prog = "AU 26-Week Paid Parental Leave (+12% Super)";
        est = "A$" + ppl.toLocaleString("en-AU");
        note = v1 > 373094 ? "Strictly A$0 above A$373,094 family cap." : "Includes 12% Super from July 2026; verify 10-of-13-month work test.";
      } else if (tr === "admin") {
        var fx = Math.round(v1 * 0.70);
        var best = Math.max(fx, v2);
        prog = "ATO myTax WFH (70c/hr vs Actual Cost)";
        est = "A$" + best.toLocaleString("en-AU") + " ded.";
        note = (fx >= v2 ? "Fixed 70c/hr wins" : "Actual Cost wins") + " — full-year hours log required (PCG 2023/1).";
      } else {
        var ccs = v1 > 533280 ? 0 : (v2 >= 36 ? 3800 : 2200);
        prog = "AU Medicare Safety Net & 3-Day CCS";
        est = "A$" + ccs.toLocaleString("en-AU");
        note = "Safety Net resets Dec 31 (rises to $894.70/$2,804.30 Jan 1, 2027).";
      }
    }
    document.getElementById("progName").textContent = prog;
    document.getElementById("estOut").textContent = est;
    document.getElementById("ruleNote").textContent = note;
    var trQs = (tr === "life" || tr === "admin") ? ("&track=" + tr) : "";
    var url = ORIGIN + "/citizen/" + cc + "?ref=browser_extension" + trQs + "&income=" + encodeURIComponent(Math.round(v1));
    document.getElementById("scanCta").href = url;
    document.getElementById("scanCta").textContent = "📋 12-Point Checklist + 10s PDF Audit (" + PRICE[cc] + ") →";
    document.getElementById("calcCta").href = url;
  }

  function applyDefaults() {
    var d = DEFAULTS[cc][tr];
    document.getElementById("inVal").value = d[0];
    document.getElementById("inVal2").value = d[1];
    document.getElementById("inLabel").textContent = d[2];
    document.getElementById("inLabel2").textContent = d[3];
    compute();
  }

  document.querySelectorAll(".cc-btn").forEach(function (b) {
    b.addEventListener("click", function () {
      cc = b.getAttribute("data-cc");
      document.querySelectorAll(".cc-btn").forEach(function (x) { x.classList.toggle("on", x === b); });
      applyDefaults();
    });
  });
  document.querySelectorAll(".tr-btn").forEach(function (b) {
    b.addEventListener("click", function () {
      tr = b.getAttribute("data-tr");
      document.querySelectorAll(".tr-btn").forEach(function (x) { x.classList.toggle("on", x === b); });
      applyDefaults();
    });
  });
  document.getElementById("inVal").addEventListener("input", compute);
  document.getElementById("inVal2").addEventListener("input", compute);
  applyDefaults();
})();
