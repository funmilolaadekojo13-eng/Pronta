/* Pronta dashboard. No dependencies: data comes from data.js (window.PRONTA). */
(function () {
  "use strict";
  var D = window.PRONTA;
  var view = document.getElementById("view");
  var FAC = D.facilities, IT = D.items, ST = D.status, TR = D.transfers;
  var STATUS_ORDER = { short: 3, expiring: 2, overstocked: 1, ok: 0 };
  var STATUS_LABEL = { short: "Will run short", expiring: "Will expire unused", overstocked: "Over 6 months' stock", ok: "OK" };
  var REASON_LABEL = { expiry: "Rescue expiring stock", use_first: "Use before expiry", stockout: "Prevent a stockout" };
  var COLORS = { short: "#b42318", expiring: "#b45309", overstocked: "#3F6E99", ok: "#2f7d4f", teal: "#0f766e", grey: "#9DB0BA" };
  var GRID = "#e4eaee", TICK = "#8a9ba5", LABEL = "#566b77";
  var LS_KEY = "pronta-decisions-v1";
  var state = { tab: "overview", fac: null, item: null, tShown: 20,
                tf: { item: "", lga: "", reason: "", sort: "value" } };

  // ------------------------------------------------------------ helpers
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function n0(x) { return Math.round(x).toLocaleString("en-NG"); }
  function naira(x, short) {
    if (short !== false && Math.abs(x) >= 1e6) return "₦" + (x / 1e6).toFixed(Math.abs(x) >= 1e8 ? 0 : 1) + "m";
    return "₦" + n0(x);
  }
  function pct(x) { return Math.round(x * 100) + "%"; }
  function nairaK(x) { x = Math.abs(x); return x >= 1e6 ? "\u20a6" + (x / 1e6).toFixed(1) + "m" : x >= 1e3 ? "\u20a6" + Math.round(x / 1e3) + "k" : "\u20a6" + n0(x); }
  function niceAxis(max) {
    if (!(max > 0)) return { max: 1, step: 0.25 };
    var raw = max / 4, mag = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / mag;
    var st = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * mag;
    return { max: Math.ceil(max / st) * st, step: st };
  }
  function chip(status, label) { return '<span class="chip c-' + status + '">' + esc(label || STATUS_LABEL[status] || status) + "</span>"; }
  function loadDecisions() { try { return JSON.parse(localStorage.getItem(LS_KEY) || "{}"); } catch (e) { return {}; } }
  function saveDecisions(d) { try { localStorage.setItem(LS_KEY, JSON.stringify(d)); } catch (e) { /* storage unavailable: keep in memory */ } }
  var decisions = loadDecisions();
  function toast(msg) {
    var t = document.querySelector(".toast");
    if (!t) { t = document.createElement("div"); t.className = "toast"; document.body.appendChild(t); }
    t.textContent = msg; t.classList.add("show");
    clearTimeout(t._h); t._h = setTimeout(function () { t.classList.remove("show"); }, 2200);
  }
  function statusOf(f, i) { return ST[f * IT.length + i]; }
  function worstStatus(f) {
    // the facility's dominant problem, by value: stock expiring unused vs medicine running short
    var risk = 0, short = 0, over = 0;
    for (var i = 0; i < IT.length; i++) {
      var s = statusOf(f, i), c = IT[i].cost;
      risk += s.at_risk * c; short += s.deficit * c; if (s.status === "overstocked") over += s.usable * c;
    }
    if (risk < 1e5 && short < 1e5) return over > 5e5 ? "overstocked" : "ok";
    return risk >= short ? "expiring" : "short";
  }
  function lgas() { var s = {}; FAC.forEach(function (f) { s[f.lga] = 1; }); return Object.keys(s).sort(); }

  // ------------------------------------------------------------ charts (SVG)
  function lineChart(opts) {
    var W = opts.w || 640, H = opts.h || 230, m = { l: 48, r: 22, t: 14, b: 32 }, fs = W < 500 ? 12.5 : 11;
    var iw = W - m.l - m.r, ih = H - m.t - m.b, n = opts.labels.length;
    var max = 0; opts.series.forEach(function (s) { s.values.forEach(function (v) { if (v > max) max = v; }); });
    var ax = niceAxis(max * 1.05); max = ax.max;
    var yrs = {}; opts.labels.forEach(function (lb) { yrs[String(lb).slice(-4)] = 1; });
    var oneYear = Object.keys(yrs).length === 1;
    var x = function (k) { return m.l + (n === 1 ? iw / 2 : (k * iw) / (n - 1)); };
    var y = function (v) { return m.t + ih - (v / max) * ih; };
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(opts.title || "chart") + '">';
    for (var v = 0; v <= max + 1e-9; v += ax.step) {
      var yy = y(v);
      g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + yy + '" y2="' + yy + '" stroke="' + GRID + '"/>';
      g += '<text x="' + (m.l - 8) + '" y="' + (yy + 4) + '" text-anchor="end" font-size="' + fs + '" fill="' + TICK + '">' + (opts.fmt ? opts.fmt(v) : n0(v)) + "</text>";
    }
    var step = oneYear ? 1 : Math.ceil(n / (W < 500 ? 3 : 8));
    opts.labels.forEach(function (lb, k) {
      if (k % step === 0 || k === n - 1) g += '<text x="' + x(k) + '" y="' + (H - 9) + '" text-anchor="middle" font-size="' + fs + '" fill="' + LABEL + '">' + esc(oneYear ? String(lb).slice(0, 3) : lb) + "</text>";
    });
    opts.series.forEach(function (s) {
      var d = s.values.map(function (v, k) { return (k ? "L" : "M") + x(k).toFixed(1) + " " + y(v).toFixed(1); }).join(" ");
      g += '<path d="' + d + '" fill="none" stroke="' + s.color + '" stroke-width="' + (s.width || 2.5) + '"' + (s.dash ? ' stroke-dasharray="5 4"' : "") + ' stroke-linejoin="round"/>';
      s.values.forEach(function (v, k) { g += '<circle cx="' + x(k) + '" cy="' + y(v) + '" r="3.2" fill="' + s.color + '"><title>' + esc(s.name + ", " + opts.labels[k] + ": " + (opts.fmt ? opts.fmt(v) : n0(v))) + "</title></circle>"; });
    });
    g += "</svg>";
    var leg = '<div class="legend">' + opts.series.map(function (s) { return '<span><i class="dot" style="background:' + s.color + '"></i>' + esc(s.name) + "</span>"; }).join("") + "</div>";
    return '<div class="chart">' + g + leg + "</div>";
  }

  function historyChart(f, i) {
    var h = D.history[f + "-" + i], st = statusOf(f, i);
    var labels = D.history_months.concat(D.forecast_months), n = labels.length, nh = h.d.length;
    var W = 720, H = 290, m = { l: 46, r: 24, t: 16, b: 36 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
    var vals = h.d.concat(st.forecast), ax = niceAxis(Math.max.apply(null, vals.concat(h.e)) * 1.08), max = ax.max;
    var bw = iw / n;
    var y = function (v) { return m.t + ih - (v / max) * ih; };
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Dispensing history and forecast">';
    for (var v = 0; v <= max + 1e-9; v += ax.step) {
      g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="' + GRID + '"/>';
      g += '<text x="' + (m.l - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end" font-size="11" fill="' + TICK + '">' + n0(v) + "</text>";
    }
    vals.forEach(function (v, k) {
      var x0 = m.l + k * bw + 2, fc = k >= nh;
      var col = fc ? "#0f766e" : (h.s[k] > 0 ? "#e8a39b" : "#c3d0d7");
      g += '<rect x="' + x0 + '" y="' + y(v) + '" width="' + (bw - 4) + '" height="' + (m.t + ih - y(v)) + '" rx="2" fill="' + col + '"' + (fc ? ' fill-opacity=".85"' : "") + "><title>" +
        esc(labels[k] + ": " + (fc ? "forecast " + n0(v) : n0(v) + " dispensed" + (h.s[k] > 0 ? ", out of stock " + h.s[k] + " days" : "") + (h.e[k] > 0 ? ", " + n0(h.e[k]) + " expired" : ""))) + "</title></rect>";
      if (!fc && v === 0 && h.s[k] > 0) g += '<rect x="' + x0 + '" y="' + (m.t + ih - 3) + '" width="' + (bw - 4) + '" height="3" rx="1.5" fill="#e8a39b"><title>' + esc(labels[k] + ": nothing dispensed, out of stock " + h.s[k] + " days") + "</title></rect>";
      if (!fc && h.e[k] > 0) g += '<circle cx="' + (x0 + (bw - 4) / 2) + '" cy="' + y(h.e[k]) + '" r="4.5" fill="#b45309" stroke="#fff"><title>' + esc(labels[k] + ": " + n0(h.e[k]) + " expired") + "</title></circle>";
      if (k % 3 === 0 || k === n - 1) g += '<text x="' + (x0 + (bw - 4) / 2) + '" y="' + (H - 12) + '" text-anchor="middle" font-size="10.5" fill="' + LABEL + '">' + esc(labels[k]) + "</text>";
    });
    var xs = m.l + nh * bw;
    g += '<line x1="' + xs + '" x2="' + xs + '" y1="' + m.t + '" y2="' + (m.t + ih) + '" stroke="#0F2B3D" stroke-opacity=".25" stroke-dasharray="3 3"/>';
    g += '<text x="' + (xs + 4) + '" y="' + (m.t + 10) + '" font-size="11" fill="#0f766e">Forecast</text></svg>';
    var last = function (a) { return a.slice(-12); }, sum = function (a) { return a.reduce(function (p, q) { return p + q; }, 0); };
    var it = IT[i], d12 = sum(last(h.d)), so12 = last(h.s).filter(function (x) { return x > 0; }).length, ex12 = sum(last(h.e));
    var hasExp = h.e.some(function (x) { return x > 0; });
    var cell = function (l, v) { return "<div><div class=\"fl\">" + l + '</div><div class="fv">' + v + "</div></div>"; };
    return '<div class="chart">' + g + '<div class="legend"><span><i class="dot" style="background:#c3d0d7"></i>Dispensed</span><span><i class="dot" style="background:#e8a39b"></i>Month with a stockout</span>' +
      (hasExp ? '<span><i class="dot" style="background:#b45309"></i>Expired (units)</span>' : "") + '<span><i class="dot" style="background:#0f766e"></i>Pronta forecast</span></div>' +
      '<div class="hstats">' + cell("Dispensed, last 12 months", n0(d12) + ' <span class="small muted">' + esc(it.units) + "</span>") +
      cell("Months with a stockout", so12 + ' <span class="small muted">of 12</span>') +
      cell("Expired, last 12 months", ex12 ? naira(ex12 * it.cost) : "None") + "</div></div>";
  }

  function mapSvg(opts) {
    opts = opts || {};
    var W = 640, H = 400, pad = 28;
    var lons = FAC.map(function (f) { return f.lon; }), lats = FAC.map(function (f) { return f.lat; });
    var x0 = Math.min.apply(null, lons), x1 = Math.max.apply(null, lons), y0 = Math.min.apply(null, lats), y1 = Math.max.apply(null, lats);
    var sx = (W - 2 * pad) / (x1 - x0), sy = (H - 2 * pad) / (y1 - y0), s = Math.min(sx, sy);
    var px = function (lon) { return pad + (lon - x0) * s + ((W - 2 * pad) - (x1 - x0) * s) / 2; };
    var py = function (lat) { return H - pad - (lat - y0) * s - ((H - 2 * pad) - (y1 - y0) * s) / 2; };
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Map of facilities"><rect width="' + W + '" height="' + H + '" rx="10" fill="#f1f5f7"/>';
    var routes = opts.routes || [];
    routes.forEach(function (t) {
      var a = FAC[t.src], b = FAC[t.dst];
      g += '<line x1="' + px(a.lon) + '" y1="' + py(a.lat) + '" x2="' + px(b.lon) + '" y2="' + py(b.lat) + '" stroke="#0f766e" stroke-opacity="' + (opts.highlight ? ".9" : ".42") + '" stroke-width="' + (opts.highlight ? 3 : 1.6) + '" stroke-linecap="round"/>';
    });
    var seen = {};
    FAC.forEach(function (f, k) {
      var st = worstStatus(k), r = f.type === "Secondary" ? 8 : 5.5;
      var dim = opts.focus != null && opts.focus.indexOf(k) < 0;
      g += '<circle class="fac" data-f="' + k + '" cx="' + px(f.lon) + '" cy="' + py(f.lat) + '" r="' + r + '" fill="' + COLORS[st] + '" fill-opacity="' + (dim ? ".25" : ".85") + '" stroke="#fff" stroke-width="1.5" style="cursor:pointer"><title>' + esc(f.name) + "</title></circle>";
      if (!seen[f.lga] && f.type === "Secondary") { seen[f.lga] = 1; var below = f.lga === "Surulere" || f.lga === "Eti-Osa"; g += '<text x="' + (px(f.lon) + 10) + '" y="' + (py(f.lat) + (below ? 16 : -8)) + '" font-size="11.5" font-weight="600" fill="#3b5563" paint-order="stroke" stroke="#f1f5f7" stroke-width="3">' + esc(f.lga) + "</text>"; }
    });
    g += "</svg>";
    return '<div class="map">' + g + '<div class="legend"><span><i class="dot" style="background:' + COLORS.short + '"></i>Mainly running short</span><span><i class="dot" style="background:' + COLORS.expiring + '"></i>Mainly stock expiring unused</span><span><i class="dot" style="background:' + COLORS.overstocked + '"></i>Overstocked</span><span><i class="dot" style="background:' + COLORS.ok + '"></i>Under \u20a6100k at stake</span></div></div>';
  }

  // ------------------------------------------------------------ totals
  function totals() {
    var risk = 0, short = 0, ordB = 0, ordP = 0, riskFac = {}, shortFac = {};
    ST.forEach(function (s) {
      var c = IT[s.i].cost;
      risk += s.at_risk * c; if (s.deficit > 0) { short++; shortFac[s.f] = 1; }
      if (s.at_risk > 0) riskFac[s.f] = 1;
      ordB += s.baseline_order * c; ordP += s.pronta_order * c;
    });
    var tv = 0, tc = 0; TR.forEach(function (t) { tv += t.value; tc += t.cost; });
    return { risk: risk, short: short, ordB: ordB, ordP: ordP, tv: tv, tc: tc, riskFac: Object.keys(riskFac).length, shortFac: Object.keys(shortFac).length };
  }

  // ------------------------------------------------------------ views
  function overview() {
    var T = totals(), I = D.insights, sc = D.backtest.scenarios, c0 = sc["Current practice"], p = sc["Pronta"];
    var NMAP = 30, top = TR.slice().sort(function (a, b) { return b.value - a.value; }).slice(0, NMAP);
    var h = '<h1>' + esc(D.generated_for) + " plan for the network</h1>" +
      '<p class="sub">Pronta forecast every facility\'s use of 18 essential medicines, projected each batch forward, and found where stock will expire unused and where it will run out. Here is what to do this month.</p>' +
      '<div class="grid g4 kpis">' +
      kpi("navy", "Stock that will expire unused", naira(T.risk), "in the next 6 months, at " + T.riskFac + " facilities") +
      kpi("navy", "Medicines about to run short", n0(T.short), "facility\u2013medicine pairs, at " + T.shortFac + " facilities") +
      kpi("teal", "Stock the moves put to use", naira(T.tv), n0(TR.length) + " moves for " + naira(T.tc) + " courier cost") +
      kpi("teal", esc(D.generated_for.split(" ")[0]) + " orders with Pronta", naira(T.ordP), "instead of " + naira(T.ordB) + " under current practice") +
      "</div>" +
      '<div class="grid g21 mt"><div class="card"><h2>Where the problems are</h2>' + mapSvg({ routes: top }) + '<p class="small muted" style="margin-bottom:0">Lines show the ' + NMAP + " highest-value of this month\'s " + TR.length + ' moves. Larger dots are secondary facilities. Click any facility to open it.</p></div>' +
      '<div class="card stack"><h2>Why this matters</h2><p class="small muted" style="margin:0 0 4px">Published evidence</p><ul class="insights">' +
      ins("85%", "of medicines had a <b>stockout</b> and 50% were <b>overstocked</b> in the same 8 public facilities over a year. <span class=\"muted small\">South Africa, BMC Health Services Research 2023</span>") +
      ins("60%", "of Nigerian public facilities surveyed had <b>no inventory control system</b>. <span class=\"muted small\">University of Jos survey</span>") +
      '</ul><p class="small muted" style="margin:14px 0 4px">In our simulated test network</p><ul class="insights">' +
      ins(pct(I.expiry_with_nearby_stockout_share), "of expiries happened while a facility within 15 km had <b>run out of the same medicine</b>.") +
      ins(pct(I.dispensing_understates_demand_by), "of demand is <b>missing from dispensing records</b>, because nothing is recorded while shelves are empty.") +
      '</ul><a class="cta push" href="#" data-tab-link="transfers"><span>Review this month\'s ' + TR.length + ' moves</span><span class="arr">&rarr;</span></a></div></div>' +
      '<div class="card mt"><h2>Replaying the last six months with Pronta <span class="small muted">(simulated test)</span></h2><div class="grid g4">' +
      mini("Expired stock", naira(c0.expired_value), naira(p.expired_value), 1 - p.expired_value / c0.expired_value) +
      mini("Stockout days", n0(c0.stockout_days), n0(p.stockout_days), 1 - p.stockout_days / c0.stockout_days) +
      mini("Demand met", pct(c0.service_level), pct(p.service_level), null) +
      mini("Procurement", naira(c0.procured_value), naira(p.procured_value), 1 - p.procured_value / c0.procured_value) +
      '</div><p class="small muted mt">Same patients, same supplier shortfalls, same unrequested deliveries. Only the decisions differ. <a href="#" data-tab-link="impact">See the full impact</a></p></div>';
    view.innerHTML = h;
  }
  function kpi(cls, l, v, d) { return '<div class="card kpi ' + cls + '"><div class="l">' + esc(l) + '</div><div class="v">' + v + '</div><div class="d">' + esc(d) + "</div></div>"; }
  function ins(big, text) { return '<li><span class="big">' + big + "</span><span>" + text + "</span></li>"; }
  function mini(l, a, b, red) {
    return '<div><div class="small muted">' + esc(l) + '</div><div class="compare"><div><div class="t">Current practice</div><div class="v">' + a + '</div></div><div style="background:var(--teal-50)"><div class="t">With Pronta</div><div class="v" style="color:var(--teal-d)">' + b + "</div></div></div>" +
      (red != null ? '<div class="small" style="margin-top:6px;color:var(--teal-d);font-weight:650">' + pct(red) + " lower</div>" : '<div class="small" style="margin-top:6px">&nbsp;</div>') + "</div>";
  }

  function filteredTransfers() {
    var f = state.tf;
    var list = TR.filter(function (t) {
      return (!f.item || String(t.item) === f.item) && (!f.reason || t.reason === f.reason) &&
        (!f.lga || FAC[t.src].lga === f.lga || FAC[t.dst].lga === f.lga);
    });
    list.sort(function (a, b) { return f.sort === "km" ? a.km - b.km : f.sort === "expiry" ? (a.reason === "stockout") - (b.reason === "stockout") || b.value - a.value : b.value - a.value; });
    return list;
  }

  function transfers() {
    var list = filteredTransfers(), ap = 0, apv = 0, apc = 0, rj = 0;
    TR.forEach(function (t) { if (decisions[t.id] === "approved") { ap++; apv += t.value; apc += t.cost; } else if (decisions[t.id] === "rejected") rj++; });
    var opt = function (v, l, cur) { return '<option value="' + esc(v) + '"' + (cur === v ? " selected" : "") + ">" + esc(l) + "</option>"; };
    var h = "<h1>Recommended moves</h1>" +
      '<p class="sub">Each move sends stock that would expire unused, or that is far more than a facility needs, to a facility within ' + D.params.max_km + ' km that can use it. Every move is worth at least ' + D.params.min_ratio + 'x its courier cost. A pharmacist approves or rejects each one.</p>' +
      '<div class="card"><div class="tally"><div><div class="small muted">Approved</div><div class="v">' + ap + (ap === 1 ? " move · " : " moves · ") + naira(apv) + '</div></div><div><div class="small muted">Courier cost</div><div class="v">' + naira(apc) + '</div></div><div><div class="small muted">Rejected</div><div class="v">' + rj + '</div></div><div style="flex:1"></div>' +
      '<button class="btn primary" data-act="export"' + (ap ? "" : " disabled") + '>Download transfer notes (CSV)</button><button class="btn ghost" data-act="reset">Reset</button></div></div>' +
      '<div class="toolbar mt"><select data-tf="item">' + opt("", "All medicines", state.tf.item) + IT.map(function (it, k) { return opt(String(k), it.name, state.tf.item); }).join("") + "</select>" +
      '<select data-tf="lga">' + opt("", "All LGAs", state.tf.lga) + lgas().map(function (l) { return opt(l, l, state.tf.lga); }).join("") + "</select>" +
      '<select data-tf="reason">' + opt("", "All reasons", state.tf.reason) + Object.keys(REASON_LABEL).map(function (r) { return opt(r, REASON_LABEL[r], state.tf.reason); }).join("") + "</select>" +
      '<select data-tf="sort">' + opt("value", "Highest value first", state.tf.sort) + opt("expiry", "Expiring stock first", state.tf.sort) + opt("km", "Shortest trip first", state.tf.sort) + "</select>" +
      '<span class="small muted">' + list.length + " of " + TR.length + " moves</span></div>";
    if (!list.length) h += '<div class="card empty">No moves match these filters.</div>';
    list.slice(0, state.tShown).forEach(function (t) {
      var it = IT[t.item], d = decisions[t.id];
      var fact = function (l, v) { return '<div class="fact"><div class="fl">' + l + '</div><div class="fv">' + v + "</div></div>"; };
      h += '<div class="card tcard ' + (d || "") + '">' +
        '<div class="thead"><div>' + chip(t.reason, REASON_LABEL[t.reason]) +
        '<div class="route">' + esc(FAC[t.src].name) + '<span class="arrow">&rarr;</span>' + esc(FAC[t.dst].name) + "</div></div>" +
        '<div class="worth"><div class="wv">' + naira(t.value, false) + '</div><div class="wl">of stock put to use</div></div></div>' +
        '<div class="facts">' +
        fact("Medicine", "<b>" + n0(t.qty) + " " + esc(it.units) + "</b> " + esc(it.name)) +
        fact("Usable until", "<b>" + esc(t.expiry) + "</b>") +
        fact("Distance", "<b>" + t.km.toFixed(0) + " km</b>") +
        fact("Courier", "<b>" + (t.cost ? naira(t.cost, false) : "same trip") + "</b>") + "</div>" +
        '<div class="tfoot"><p class="why">' + esc(t.explanation) + "</p>" +
        '<div class="actions"><a class="btn link" target="_blank" rel="noopener" href="https://wa.me/?text=' + encodeURIComponent(waText(t)) + '">Send on WhatsApp</a>' +
        '<button class="btn ' + (d === "rejected" ? "off" : "") + '" data-act="reject" data-id="' + t.id + '">' + (d === "rejected" ? "Rejected" : "Reject") + "</button>" +
        '<button class="btn ' + (d === "approved" ? "on" : "primary") + '" data-act="approve" data-id="' + t.id + '">' + (d === "approved" ? "Approved" : "Approve") + "</button></div></div></div>";
    });
    if (list.length > state.tShown) h += '<div style="text-align:center" class="mt"><button class="btn" data-act="more">Show ' + Math.min(20, list.length - state.tShown) + " more</button></div>";
    view.innerHTML = h;
  }
  function waText(t) {
    var it = IT[t.item];
    return "Pronta transfer " + t.id + ": please send " + n0(t.qty) + " " + it.units + " of " + it.name + " (usable until " + t.expiry + ") from " +
      FAC[t.src].name + " to " + FAC[t.dst].name + " (" + t.km.toFixed(0) + " km). " + t.explanation;
  }
  function exportCsv() {
    var rows = [["transfer_id", "medicine", "quantity", "unit", "from", "to", "km", "usable_until", "value_ngn", "courier_ngn", "reason"]];
    TR.forEach(function (t) {
      if (decisions[t.id] !== "approved") return;
      var it = IT[t.item];
      rows.push([t.id, it.name, t.qty, it.units, FAC[t.src].name, FAC[t.dst].name, t.km, t.expiry, t.value, t.cost, REASON_LABEL[t.reason]]);
    });
    var csv = rows.map(function (r) { return r.map(function (c) { return '"' + String(c).replace(/"/g, '""') + '"'; }).join(","); }).join("\n");
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = "pronta-approved-transfers.csv"; document.body.appendChild(a); a.click(); a.remove();
  }

  function facility() {
    if (state.fac == null) {
      var worst = 0, wv = -1;
      FAC.forEach(function (f, k) { var v = 0; for (var i = 0; i < IT.length; i++) { var s = statusOf(k, i); v += s.at_risk * IT[i].cost + (s.deficit > 0 ? 1e5 : 0); } if (v > wv) { wv = v; worst = k; } });
      state.fac = worst;
    }
    var f = state.fac, F = FAC[f];
    var rows = IT.map(function (it, i) { return { it: it, i: i, s: statusOf(f, i) }; });
    rows.sort(function (a, b) { return STATUS_ORDER[b.s.status] - STATUS_ORDER[a.s.status] || b.s.at_risk * b.it.cost - a.s.at_risk * a.it.cost; });
    if (state.item == null) state.item = rows[0].i;
    var counts = { short: 0, expiring: 0, overstocked: 0, ok: 0 }; rows.forEach(function (r) { counts[r.s.status]++; });
    var opts = lgas().map(function (l) {
      return '<optgroup label="' + esc(l) + '">' + FAC.map(function (x, k) { return x.lga === l ? '<option value="' + k + '"' + (k === f ? " selected" : "") + ">" + esc(x.name) + "</option>" : ""; }).join("") + "</optgroup>";
    }).join("");
    var h = '<div class="toolbar"><select data-act="fac" aria-label="Facility">' + opts + "</select>" +
      Object.keys(counts).filter(function (k) { return counts[k]; }).map(function (k) { return chip(k, counts[k] + " " + STATUS_LABEL[k].toLowerCase()); }).join(" ") + "</div>" +
      "<h1>" + esc(F.name) + '</h1><p class="sub">' + esc(F.type === "PHC" ? "Primary health centre" : "Secondary facility") + " in " + esc(F.lga) + " LGA. Stock and orders for " + esc(D.generated_for) + ".</p>";
    var it = IT[state.item], s = statusOf(f, state.item);
    var out = TR.filter(function (t) { return t.src === f; }), inn = TR.filter(function (t) { return t.dst === f; });
    h += '<div class="grid g21"><div class="card"><h2>' + esc(it.name) + ' <span class="small muted">(' + esc(it.unit) + ")</span></h2>" + historyChart(f, state.item) + "</div>" +
      '<div class="card"><h2>This month</h2>' + chip(s.status) +
      '<table class="mt"><tbody><tr><td>Usable stock</td><td class="n"><b>' + n0(s.usable) + " " + esc(it.units) + "</b></td></tr>" +
      "<tr><td>Forecast use, " + esc(D.forecast_months[0]) + '</td><td class="n">' + n0(s.forecast[0]) + "</td></tr>" +
      '<tr><td>Months of cover</td><td class="n">' + s.cover.toFixed(1) + "</td></tr>" +
      '<tr><td>Will expire unused (6 months)</td><td class="n" style="color:' + (s.at_risk ? COLORS.expiring : "inherit") + '">' + n0(s.at_risk) + (s.at_risk ? " · " + naira(s.at_risk * it.cost) : "") + "</td></tr>" +
      '<tr><td>Shortfall before next delivery</td><td class="n" style="color:' + (s.deficit ? COLORS.short : "inherit") + '">' + n0(s.deficit) + "</td></tr>" +
      '<tr><td>Earliest expiry on shelf</td><td class="n">' + esc(s.first_expiry || "none") + "</td></tr>" +
      '<tr><td>Order: current practice</td><td class="n">' + n0(s.baseline_order) + "</td></tr>" +
      '<tr><td>Order: Pronta</td><td class="n"><b style="color:var(--teal-d)">' + n0(s.pronta_order) + "</b></td></tr></tbody></table>" +
      '<p class="small muted">' + out.length + " moves out of this facility and " + inn.length + ' into it this month. <a href="#" data-act="facmoves">See them</a></p></div></div>';
    h += '<div class="card mt"><h2>All medicines</h2><div class="tablewrap"><table><thead><tr><th>Medicine</th><th>Status</th><th class="n">Usable stock</th><th class="n">Forecast/month</th><th class="n">Months of cover</th><th class="n">Expiring unused</th><th class="n">Order now</th><th class="n">Pronta order</th></tr></thead><tbody>' +
      rows.map(function (r) {
        return '<tr class="click' + (r.i === state.item ? " sel" : "") + '" data-item="' + r.i + '"><td>' + esc(r.it.name) + "</td><td>" + chip(r.s.status) + '</td><td class="n">' + n0(r.s.usable) + '</td><td class="n">' + n0(r.s.forecast[0]) + '</td><td class="n">' + r.s.cover.toFixed(1) +
          '</td><td class="n">' + (r.s.at_risk ? naira(r.s.at_risk * r.it.cost, false) : "–") + '</td><td class="n">' + n0(r.s.baseline_order) + '</td><td class="n"><b>' + n0(r.s.pronta_order) + "</b></td></tr>";
      }).join("") + "</tbody></table></div></div>";
    view.innerHTML = h;
  }

  function orders() {
    var T = totals();
    var rows = IT.map(function (it, i) {
      var b = 0, p = 0; for (var f = 0; f < FAC.length; f++) { var s = statusOf(f, i); b += s.baseline_order; p += s.pronta_order; }
      return { it: it, b: b, p: p, bv: b * it.cost, pv: p * it.cost };
    }).sort(function (a, b) { return (b.bv - b.pv) - (a.bv - a.pv); });
    var max = Math.max.apply(null, rows.map(function (r) { return Math.max(r.bv, r.pv); })) || 1;
    var h = "<h1>" + esc(D.generated_for) + " orders</h1>" +
      '<p class="sub">Current practice orders up to four months of a habit-based estimate and counts everything on the shelf, even stock about to expire. Pronta orders enough to last until the following delivery, plus a 25% buffer, using the forecast and counting only usable stock.</p>' +
      '<div class="grid g3 kpis">' + kpi("slate", "Current practice would spend", naira(T.ordB), "across " + FAC.length + " facilities") + kpi("teal", "Pronta would spend", naira(T.ordP), "the same facilities and medicines") +
      kpi("teal", "Saved this cycle", naira(T.ordB - T.ordP), pct(1 - T.ordP / T.ordB) + " less than current practice") + "</div>" +
      '<div class="card mt"><div class="keyline" style="margin:0 0 6px"><span><i style="background:var(--slate)"></i>Current practice</span><span><i style="background:var(--teal)"></i>Pronta</span></div><div class="tablewrap"><table><thead><tr><th>Medicine</th><th class="n">Current practice</th><th class="n">Pronta</th><th style="width:34%">Value</th><th class="n">Difference</th></tr></thead><tbody>' +
      rows.map(function (r) {
        return "<tr><td>" + esc(r.it.name) + '<div class="small muted">' + esc(r.it.unit) + '</div></td><td class="n">' + n0(r.b) + '</td><td class="n"><b>' + n0(r.p) + "</b></td><td>" +
          '<div class="bar" title="Current practice"><i style="width:' + (100 * r.bv / max) + '%;background:var(--slate)"></i></div><div class="bar" style="margin-top:4px" title="Pronta"><i style="width:' + (100 * r.pv / max) + '%"></i></div></td>' +
          '<td class="n diff"><b>' + nairaK(r.bv - r.pv) + '</b> <span class="small muted">' + (r.bv - r.pv < 0 ? "more" : "less") + "</span></td></tr>";
      }).join("") + '</tbody></table></div><p class="small muted" style="margin-bottom:0">Bars show the value of each order. Pronta orders more where a facility is about to run short, and less where stock is already sitting unused.</p></div>';
    view.innerHTML = h;
  }

  function impact() {
    var B = D.backtest, sc = B.scenarios, c0 = sc["Current practice"], p = sc["Pronta"];
    var fmtM = function (v) { return v >= 1e6 ? (v / 1e6).toFixed(v < 1e7 ? 1 : 0) + "m" : v >= 1e3 ? (v / 1e3).toFixed(0) + "k" : n0(v); };
    var ser = function (k) { return [{ name: "Current practice", values: B.current[k], color: COLORS.grey }, { name: "Pronta", values: B.pronta[k], color: COLORS.teal }]; };
    var h = "<h1>Impact in our test network: June to November 2026, replayed</h1>" +
      '<p class="sub">All figures on this page come from the simulated test network. We replayed the last six months twice from the same starting stock, with the same patients, supplier shortfalls and unrequested deliveries. The only difference is who made the decisions.</p>' +
      '<div class="grid g3 kpis">' +
      kpi("teal", "Stock burned as expired", naira(p.expired_value), "down from " + naira(c0.expired_value) + " (" + pct(1 - p.expired_value / c0.expired_value) + " less)") +
      kpi("teal", "Pharmaceutical waste", n0(p.expired_kg) + " kg", "down from " + n0(c0.expired_kg) + " kg to incinerate") +
      kpi("teal", "Stockout days", n0(p.stockout_days), "down from " + n0(c0.stockout_days) + " (" + pct(1 - p.stockout_days / c0.stockout_days) + " less)") +
      kpi("teal", "More patient requests met", n0(c0.unmet_units - p.unmet_units), "demand met rises from " + pct(c0.service_level) + " to " + pct(p.service_level)) +
      kpi("teal", "Procurement spend", naira(p.procured_value), "down from " + naira(c0.procured_value) + " (" + pct(1 - p.procured_value / c0.procured_value) + " less)") +
      kpi("slate", "Cost of the moves", naira(p.courier_cost), n0(p.trips) + " courier trips, " + n0(p.courier_km) + " km in total") + "</div>" +
      '<div class="grid g3 mt"><div class="card"><h3>Expired stock per month (₦)</h3>' + lineChart({ labels: B.months, series: ser("expired_value"), fmt: fmtM, w: 420, h: 250 }) + "</div>" +
      '<div class="card"><h3>Stockout days per month</h3>' + lineChart({ labels: B.months, series: ser("stockout_days"), w: 420, h: 250 }) + "</div>" +
      '<div class="card"><h3>Stock held at month end (₦)</h3>' + lineChart({ labels: B.months, series: ser("inventory_value"), fmt: fmtM, w: 420, h: 250 }) + "</div></div>";
    var names = Object.keys(sc);
    h += '<div class="card mt"><h2>Which lever does what</h2><div class="tablewrap"><table><thead><tr><th>Scenario</th><th class="n">Expired</th><th class="n">Stockout days</th><th class="n">Demand met</th><th class="n">Procurement</th><th class="n">Courier</th></tr></thead><tbody>' +
      names.map(function (k) { var s = sc[k]; return "<tr" + (k === "Pronta" ? ' class="hl"' : "") + "><td>" + esc(k) + '</td><td class="n">' + naira(s.expired_value) + '</td><td class="n">' + n0(s.stockout_days) + '</td><td class="n">' + pct(s.service_level) + '</td><td class="n">' + naira(s.procured_value) + '</td><td class="n">' + naira(s.courier_cost) + "</td></tr>"; }).join("") +
      '</tbody></table></div><p class="callout mt">Better orders alone cut procurement but barely touch expiry, because in our test network most expired stock arrives unrequested. Transfers are what rescue it. With forecasts made 30% noisier on purpose, the results hold, so the gain does not depend on a perfect model.</p></div>';
    var R = D.real_validation;
    if (R) {
      var rmax = 0; R.by_group.forEach(function (g) { rmax = Math.max(rmax, g.avg3, g.pronta, g.last_year); });
      h += '<div class="card mt"><h2>Tested on real pharmacy sales<span class="tag">Real data</span></h2>' +
        '<p class="small muted">Real dispensing data: monthly sales of 8 medicine groups from one pharmacy\'s point-of-sale system, 2014 to 2019 (Kaggle "Pharma sales data", CC BY-NC 4.0). Each month from ' + esc(R.test_from.slice(0, 7)) + ' to ' + esc(R.test_to.slice(0, 7)) + ', the model was retrained on the past only and forecast 0 to 3 months ahead: ' + n0(R.n_forecasts) + ' real forecasts.</p>' +
        '<div class="grid g3 kpis">' + kpi("teal", "Pronta's forecast error", pct(R.wape_pronta), pct(R.improvement_vs_avg3) + " less than the 3-month average") +
        kpi("slate", "3-month average", pct(R.wape_avg3), "what store-keepers typically use") + kpi("slate", "Same month last year", pct(R.wape_last_year), "a simple seasonal rule") + "</div>" +
        '<div class="mt"><div class="keyline"><span><i style="background:var(--slate)"></i>3-month average</span><span><i style="background:var(--teal)"></i>Pronta</span></div></div><div class="tablewrap"><table><thead><tr><th>Medicine group</th><th style="width:44%">Error</th><th class="n">3-month average</th><th class="n">Pronta</th></tr></thead><tbody>' +
        R.by_group.slice().sort(function (a, b) { return (b.avg3 - b.pronta) - (a.avg3 - a.pronta); }).map(function (g) {
          return "<tr><td>" + esc(g.name) + '</td><td><div class="bar"><i style="width:' + (100 * g.avg3 / rmax) + '%;background:var(--slate)"></i></div><div class="bar" style="margin-top:4px"><i style="width:' + (100 * g.pronta / rmax) + '%"></i></div></td><td class="n">' + pct(g.avg3) + '</td><td class="n"><b>' + pct(g.pronta) + "</b></td></tr>";
        }).join("") + '</tbody></table></div><p class="callout mt">The biggest gains are on medicines whose demand swings with the seasons, where a 3-month average is always a step behind. For a few steady groups the simple average did as well, so Pronta can keep the simple rule there and use its model where it pays.</p></div>';
    }
    var A = D.accuracy, maxw = 0; A.by_item.forEach(function (r) { maxw = Math.max(maxw, r.wape_naive, r.wape_ml); });
    var sorted = A.by_item.slice().sort(function (a, b) { return (b.wape_naive - b.wape_ml) - (a.wape_naive - a.wape_ml); });
    var wins = sorted.filter(function (r) { return r.wape_ml < r.wape_naive; }).length, rest = sorted.length - wins;
    var worst = 0; sorted.forEach(function (r) { worst = Math.max(worst, r.wape_ml - r.wape_naive); });
    var nameOf = function (id) { return IT.filter(function (x) { return x.id === id; })[0].name; }, best = sorted[0];
    h += '<div class="card mt"><h2>Forecast accuracy in the simulated network<span class="tag" style="background:#eef2f4;color:var(--muted)">Simulated</span></h2><p class="small muted">Weighted absolute percentage error against true demand, 0 to 3 months ahead, June to November 2026. Lower is better.</p>' +
      '<div class="grid g3 kpis">' + kpi("teal", "Overall forecast error", pct(A.wape_ml), "against " + pct(A.wape_naive) + " for a 3-month average (" + pct(A.improvement) + " less)") +
      kpi("teal", "Medicines where Pronta did better", wins + " of " + sorted.length, rest ? "the other " + rest + " within " + Math.max(1, Math.round(worst * 100)) + " point" + (Math.round(worst * 100) > 1 ? "s" : "") + " of the average" : "every medicine") +
      kpi("teal", "Biggest gain", esc(nameOf(best.item)), pct(best.wape_naive) + " error down to " + pct(best.wape_ml)) + "</div>" +
      '<details class="more"><summary>Show all ' + sorted.length + ' medicines</summary><div class="keyline"><span><i style="background:var(--slate)"></i>3-month average</span><span><i style="background:var(--teal)"></i>Pronta</span></div><div class="tablewrap"><table><thead><tr><th>Medicine</th><th style="width:50%">Error</th><th class="n">3-month average</th><th class="n">Pronta</th></tr></thead><tbody>' +
      sorted.map(function (r) {
        return "<tr><td>" + esc(nameOf(r.item)) + '</td><td><div class="bar"><i style="width:' + (100 * r.wape_naive / maxw) + '%;background:var(--slate)"></i></div><div class="bar" style="margin-top:4px"><i style="width:' + (100 * r.wape_ml / maxw) + '%"></i></div></td><td class="n">' + pct(r.wape_naive) + '</td><td class="n"><b>' + pct(r.wape_ml) + "</b></td></tr>";
      }).join("") + "</tbody></table></div></details></div>";
    view.innerHTML = h;
  }

  function about() {
    var P = D.params;
    view.innerHTML = "<h1>How Pronta works</h1>" +
      '<p class="sub">SDG 12 asks us to cut waste and use resources well. In Nigerian public health facilities, the same medicine often expires on one shelf while a clinic a few kilometres away has run out. Pronta is a monthly decision tool for a state or LGA logistics unit.</p>' +
      '<div class="grid g2"><div class="card"><h2>Every month</h2><ol class="steps">' +
      "<li><b>Find.</b> Correct dispensing records for days out of stock, forecast each facility's use of each medicine 0 to 3 months ahead (gradient-boosted trees), and project every batch forward first-expiry-first-out.</li>" +
      "<li><b>Rank.</b> Match stock that will expire unused, or that is far beyond need, to facilities within " + P.max_km + " km that can use it. Keep a move only if it is worth at least " + P.min_ratio + "x its courier cost (₦" + n0(P.trip_fixed) + " + ₦" + P.trip_per_km + " per km) and at least ₦" + n0(P.min_move) + ".</li>" +
      "<li><b>Explain.</b> Every move comes with a plain-language reason a pharmacist can check in seconds.</li>" +
      "<li><b>Act.</b> The pharmacist approves or rejects. Approved moves export as transfer notes or go straight to WhatsApp.</li>" +
      "<li><b>Right-size orders.</b> Order to last until the following delivery plus 25%, counting only stock that will still be usable.</li></ol></div>" +
      '<div class="card"><h2>About the data</h2><p>Facility-level stock data for Lagos is not public, so this prototype runs on a <b>simulated logistics information system</b>: 40 fictional facilities in 10 real Lagos LGAs, 18 essential medicines, 24 months (Dec 2024 to Nov 2026).</p>' +
      "<p>The simulation reproduces mechanisms reported in Nigerian supply-chain studies: ordering by habit rather than consumption, unrequested short-dated programme deliveries, whole-carton supply, supplier shortfalls, rainy-season demand, and disruptions such as strikes. Pronta's model only sees what a real system records; true patient demand is used only to score the results.</p>" +
      "<p>The forecasting approach is also <b>tested on real dispensing data</b>: monthly sales of 8 medicine groups from one pharmacy, 2014 to 2019 (Kaggle \"Pharma sales data\", CC BY-NC 4.0). See the Impact page.</p>" +
      '<p class="small muted">Prices are illustrative 2026 naira unit costs. Results are estimates to validate on real LMIS data in a pilot.</p></div></div>' +
      '<div class="card mt"><h2>Next step: a 3-month pilot</h2><p>One LGA cluster (Shomolu with its nearest neighbours Mushin and Kosofe, 12 facilities) with the state logistics unit, using existing LMIS reports. Measures: expired value, stockout days, share of demand met and procurement spend, against the same months last year.</p></div>';
  }

  // ------------------------------------------------------------ routing and events
  var VIEWS = { overview: overview, transfers: transfers, facility: facility, orders: orders, impact: impact, about: about };
  function go(tab, keepScroll) {
    state.tab = tab;
    document.querySelectorAll("#tabs button").forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-tab") === tab); });
    VIEWS[tab]();
    try { history.replaceState(null, "", "#" + tab); } catch (e) { /* ignore */ }
    if (!keepScroll) window.scrollTo(0, 0);
  }
  function updateCount() { var n = TR.filter(function (t) { return !decisions[t.id]; }).length; document.getElementById("tcount").textContent = n; }

  document.getElementById("tabs").addEventListener("click", function (e) { var b = e.target.closest("button[data-tab]"); if (b) go(b.getAttribute("data-tab")); });
  document.addEventListener("click", function (e) {
    var l = e.target.closest("[data-tab-link]"); if (l) { e.preventDefault(); go(l.getAttribute("data-tab-link")); return; }
    var c = e.target.closest("circle.fac"); if (c) { state.fac = +c.getAttribute("data-f"); state.item = null; go("facility"); return; }
    var r = e.target.closest("tr[data-item]"); if (r) { state.item = +r.getAttribute("data-item"); facility(); return; }
    var a = e.target.closest("[data-act]"); if (!a || a.tagName === "SELECT") return;
    var act = a.getAttribute("data-act"), id = a.getAttribute("data-id");
    if (act === "approve" || act === "reject") {
      var want = act === "approve" ? "approved" : "rejected";
      if (decisions[id] === want) delete decisions[id]; else decisions[id] = want;
      saveDecisions(decisions); updateCount(); transfers();
      if (decisions[id]) toast((want === "approved" ? "Approved " : "Rejected ") + id);
    } else if (act === "more") { state.tShown += 20; transfers(); }
    else if (act === "export") { exportCsv(); }
    else if (act === "reset") { decisions = {}; saveDecisions(decisions); updateCount(); transfers(); toast("Decisions cleared"); }
    else if (act === "facmoves") { e.preventDefault(); state.tf = { item: "", lga: FAC[state.fac].lga, reason: "", sort: "value" }; state.tShown = 20; go("transfers"); }
  });
  document.addEventListener("change", function (e) {
    var s = e.target;
    if (s.matches("select[data-tf]")) { state.tf[s.getAttribute("data-tf")] = s.value; state.tShown = 20; transfers(); }
    else if (s.matches('select[data-act="fac"]')) { state.fac = +s.value; state.item = null; facility(); }
  });

  updateCount();
  var start = (location.hash || "").replace("#", "");
  go(VIEWS[start] ? start : "overview");
})();
