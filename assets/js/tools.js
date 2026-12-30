(function () {
  "use strict";

  // Mobile nav toggle
  const navToggle = document.querySelector(".nav-toggle");
  const navLinks = document.querySelector(".nav-links");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", function () {
      const isOpen = navLinks.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // Guide directory category filter
  const filterTabs = document.querySelectorAll(".filter-tab[data-filter]");
  if (filterTabs.length) {
    const cards = document.querySelectorAll("[data-guide-cat]");
    filterTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        filterTabs.forEach(function (t) { t.classList.remove("active"); });
        tab.classList.add("active");
        const target = tab.getAttribute("data-filter");
        cards.forEach(function (card) {
          const cat = card.getAttribute("data-guide-cat");
          card.style.display = target === "all" || cat === target ? "" : "none";
        });
      });
    });
  }

  // Utility: date formatting
  function addDays(baseDateStr, days) {
    const d = baseDateStr ? new Date(baseDateStr + "T00:00:00") : new Date();
    if (isNaN(d.getTime())) return "—";
    d.setDate(d.getDate() + Math.round(days));
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return y + "-" + m + "-" + day;
  }

  function todayISO() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return y + "-" + m + "-" + day;
  }

  // =========================================================================
  // Calculator 1: Home Consumables Annual Cost & Next Swap Date Calculator
  // =========================================================================
  const homeCalc = document.getElementById("home-consumables-calc");
  if (homeCalc) {
    const lang = homeCalc.getAttribute("data-lang") || "en";
    const isZh = lang === "zh";
    const currencySelect = document.getElementById("hc-currency");
    const tbody = document.getElementById("hc-tbody");
    const presetContainer = document.getElementById("hc-presets");
    const addBtn = document.getElementById("hc-add-row");
    const copyBtn = document.getElementById("hc-copy");

    const PRESETS = [
      { id: "ro-membrane", en: "RO Membrane Filter", zh: "RO 反渗透滤芯", priceUSD: 55, priceCNY: 280, days: 730, active: true },
      { id: "pp-sediment", en: "PP Sediment Pre-Filter", zh: "PP 棉前置滤芯", priceUSD: 14, priceCNY: 45, days: 180, active: true },
      { id: "pitcher-filter", en: "Water Pitcher Filter", zh: "滤水壶滤芯", priceUSD: 8, priceCNY: 38, days: 30, active: false },
      { id: "toothbrush", en: "Electric Toothbrush Head", zh: "电动牙刷刷头", priceUSD: 7, priceCNY: 29, days: 90, active: true },
      { id: "hepa-filter", en: "Air Purifier HEPA Filter", zh: "空气净化器 HEPA 滤网", priceUSD: 45, priceCNY: 199, days: 270, active: true },
      { id: "humidifier-wick", en: "Humidifier Wick Filter", zh: "加湿器蒸发滤网", priceUSD: 15, priceCNY: 59, days: 60, active: false },
      { id: "cat-litter", en: "Cat Litter Box Full Change", zh: "猫砂盆全盆换砂", priceUSD: 18, priceCNY: 45, days: 14, active: false },
      { id: "pet-fountain", en: "Pet Water Fountain Filter", zh: "宠物饮水机滤芯", priceUSD: 4, priceCNY: 15, days: 30, active: false },
      { id: "cabin-filter", en: "Car Cabin Air Filter", zh: "汽车空调滤芯", priceUSD: 22, priceCNY: 65, days: 365, active: true },
      { id: "engine-oil", en: "Engine Oil & Oil Filter", zh: "汽车机油与机滤", priceUSD: 85, priceCNY: 480, days: 365, active: false },
      { id: "wiper-blades", en: "Windshield Wiper Blades", zh: "前雨刮器胶条", priceUSD: 28, priceCNY: 79, days: 365, active: false },
      { id: "smart-lock", en: "Smart Door Lock Batteries (8x AA)", zh: "智能门锁电池（8 节 5 号）", priceUSD: 10, priceCNY: 28, days: 240, active: true },
      { id: "smoke-alarm", en: "Smoke Detector Battery", zh: "烟雾报警器电池", priceUSD: 6, priceCNY: 18, days: 365, active: false },
      { id: "dish-sponge", en: "Kitchen Dish Sponge", zh: "洗碗海绵 / 百洁布", priceUSD: 2, priceCNY: 6, days: 21, active: false },
      { id: "razor-blade", en: "Manual Razor Cartridge", zh: "手动剃须刀片", priceUSD: 5, priceCNY: 25, days: 30, active: false },
      { id: "robot-dustbag", en: "Robot Vacuum Dust Bag", zh: "扫地机集尘袋", priceUSD: 4, priceCNY: 15, days: 45, active: false }
    ];

    let rows = PRESETS.filter(function (p) { return p.active; }).map(function (p) {
      return {
        id: p.id,
        name: isZh ? p.zh : p.en,
        price: isZh ? p.priceCNY : p.priceUSD,
        days: p.days,
        lastSwap: todayISO()
      };
    });

    function getSymbol() {
      return currencySelect ? currencySelect.value : (isZh ? "¥" : "$");
    }

    function renderPresets() {
      if (!presetContainer) return;
      presetContainer.innerHTML = "";
      PRESETS.forEach(function (p) {
        const exists = rows.some(function (r) { return r.id === p.id; });
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "chip-btn" + (exists ? " active" : "");
        btn.textContent = (exists ? "✓ " : "+ ") + (isZh ? p.zh : p.en);
        btn.addEventListener("click", function () {
          const idx = rows.findIndex(function (r) { return r.id === p.id; });
          if (idx >= 0) {
            rows.splice(idx, 1);
          } else {
            const sym = getSymbol();
            rows.push({
              id: p.id,
              name: isZh ? p.zh : p.en,
              price: sym === "¥" ? p.priceCNY : p.priceUSD,
              days: p.days,
              lastSwap: todayISO()
            });
          }
          renderAll();
        });
        presetContainer.appendChild(btn);
      });
    }

    function renderTable() {
      if (!tbody) return;
      const sym = getSymbol();
      tbody.innerHTML = "";
      rows.forEach(function (row, idx) {
        const tr = document.createElement("tr");
        const annual = row.days > 0 ? (row.price * 365 / row.days) : 0;
        const nextDate = addDays(row.lastSwap, row.days);

        tr.innerHTML =
          '<td><input class="calc-input" type="text" data-field="name" value="' + row.name.replace(/"/g, "&quot;") + '" aria-label="Item name"></td>' +
          '<td><input class="calc-input calc-input-num" type="number" min="0" step="0.5" data-field="price" value="' + row.price + '" aria-label="Unit cost"></td>' +
          '<td><input class="calc-input calc-input-num" type="number" min="1" step="1" data-field="days" value="' + row.days + '" aria-label="Cycle days"></td>' +
          '<td><input class="calc-input" type="date" data-field="lastSwap" value="' + row.lastSwap + '" aria-label="Last swap date"></td>' +
          '<td class="mono">' + nextDate + '</td>' +
          '<td class="mono">' + sym + annual.toFixed(1) + '</td>' +
          '<td><button type="button" class="btn btn-secondary btn-sm" data-del="' + idx + '">' + (isZh ? "移除" : "Remove") + '</button></td>';

        tr.querySelectorAll("input").forEach(function (inp) {
          inp.addEventListener("input", function () {
            const f = inp.getAttribute("data-field");
            if (f === "price" || f === "days") {
              rows[idx][f] = Math.max(f === "days" ? 1 : 0, parseFloat(inp.value) || 0);
            } else {
              rows[idx][f] = inp.value;
            }
            updateSummaryAndRow(tr, rows[idx]);
          });
        });

        tr.querySelector("[data-del]").addEventListener("click", function () {
          rows.splice(idx, 1);
          renderAll();
        });

        tbody.appendChild(tr);
      });
    }

    function updateSummaryAndRow(tr, row) {
      const sym = getSymbol();
      const cells = tr.querySelectorAll("td");
      const annual = row.days > 0 ? (row.price * 365 / row.days) : 0;
      cells[4].textContent = addDays(row.lastSwap, row.days);
      cells[5].textContent = sym + annual.toFixed(1);
      updateTotals();
    }

    function updateTotals() {
      const sym = getSymbol();
      let totalAnnual = 0;
      let nextEarliest = null;
      rows.forEach(function (r) {
        if (r.days > 0) {
          totalAnnual += (r.price * 365) / r.days;
          const nd = addDays(r.lastSwap, r.days);
          if (nd !== "—" && (!nextEarliest || nd < nextEarliest)) {
            nextEarliest = nd;
          }
        }
      });
      const elAnnual = document.getElementById("hc-annual");
      const elMonthly = document.getElementById("hc-monthly");
      const elDaily = document.getElementById("hc-daily");
      const elNext = document.getElementById("hc-next");
      if (elAnnual) elAnnual.textContent = sym + totalAnnual.toFixed(2);
      if (elMonthly) elMonthly.textContent = sym + (totalAnnual / 12).toFixed(2);
      if (elDaily) elDaily.textContent = sym + (totalAnnual / 365).toFixed(2);
      if (elNext) elNext.textContent = nextEarliest || "—";
    }

    function renderAll() {
      renderPresets();
      renderTable();
      updateTotals();
    }

    if (currencySelect) {
      currencySelect.addEventListener("change", function () {
        renderTable();
        updateTotals();
      });
    }

    if (addBtn) {
      addBtn.addEventListener("click", function () {
        rows.push({
          id: "custom-" + Date.now(),
          name: isZh ? "自定义耗材" : "Custom Consumable",
          price: isZh ? 50 : 15,
          days: 90,
          lastSwap: todayISO()
        });
        renderAll();
      });
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        const sym = getSymbol();
        const lines = rows.map(function (r) {
          const annual = r.days > 0 ? (r.price * 365 / r.days).toFixed(1) : "0.0";
          return "- " + r.name + " | " + sym + r.price + " / " + r.days + (isZh ? "天" : "d") +
            " | " + (isZh ? "下次换新: " : "Next swap: ") + addDays(r.lastSwap, r.days) +
            " | " + (isZh ? "年化: " : "Annual: ") + sym + annual;
        });
        const text = lines.join("\n");
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {
            const orig = copyBtn.textContent;
            copyBtn.textContent = isZh ? "已复制清单 ✓" : "Copied Summary ✓";
            setTimeout(function () { copyBtn.textContent = orig; }, 1800);
          });
        }
      });
    }

    renderAll();
  }

  // =========================================================================
  // Calculator 2: Device Cost-Per-Day Calculator (OnceHad)
  // =========================================================================
  const devCalc = document.getElementById("device-cost-calc");
  if (devCalc) {
    const lang = devCalc.getAttribute("data-lang") || "en";
    const isZh = lang === "zh";
    const elName = document.getElementById("dc-name");
    const elCurrency = document.getElementById("dc-currency");
    const elBuyDate = document.getElementById("dc-buy-date");
    const elBuyPrice = document.getElementById("dc-buy-price");
    const elResale = document.getElementById("dc-resale");
    const elTargetDays = document.getElementById("dc-target-days");
    const elGauge = document.getElementById("dc-gauge");

    // Default purchase date = 365 days ago
    if (elBuyDate && !elBuyDate.value) {
      const d = new Date();
      d.setDate(d.getDate() - 365);
      elBuyDate.value = d.toISOString().slice(0, 10);
    }

    function recalcDevice() {
      const sym = elCurrency ? elCurrency.value : (isZh ? "¥" : "$");
      const buyPrice = Math.max(0, parseFloat(elBuyPrice.value) || 0);
      const resale = Math.max(0, parseFloat(elResale.value) || 0);
      const netCost = Math.max(0, buyPrice - resale);
      const targetDays = Math.max(1, parseInt(elTargetDays.value, 10) || 1095);

      const buyDate = elBuyDate.value ? new Date(elBuyDate.value + "T00:00:00") : new Date();
      const now = new Date();
      const diffMs = now.getTime() - buyDate.getTime();
      const daysUsed = Math.max(1, Math.floor(diffMs / 86400000));
      const cpd = netCost / daysUsed;
      const monthly = cpd * 30.4375;
      const pct = Math.min(100, Math.round((daysUsed / targetDays) * 100));

      const outDays = document.getElementById("dc-out-days");
      const outCpd = document.getElementById("dc-out-cpd");
      const outMonthly = document.getElementById("dc-out-monthly");
      const outPct = document.getElementById("dc-out-pct");
      const outNote = document.getElementById("dc-out-note");

      if (outDays) outDays.textContent = daysUsed + (isZh ? " 天" : " days");
      if (outCpd) outCpd.textContent = sym + cpd.toFixed(2);
      if (outMonthly) outMonthly.textContent = sym + monthly.toFixed(2);
      if (outPct) outPct.textContent = pct + "%";

      if (elGauge) {
        const filled = Math.min(20, Math.round((pct / 100) * 20));
        const segs = elGauge.querySelectorAll(".gauge-seg");
        segs.forEach(function (s, i) {
          s.className = "gauge-seg";
          if (i < filled) {
            if (pct >= 80) s.classList.add("g-green");
            else if (pct >= 40) s.classList.add("g-amber");
            else s.classList.add("g-red");
          }
        });
      }

      if (outNote) {
        const deviceLabel = (elName && elName.value.trim()) ? elName.value.trim() : (isZh ? "这台设备" : "this device");
        const targetCpd = (netCost / targetDays).toFixed(2);
        if (isZh) {
          outNote.textContent = deviceLabel + " 净持有成本为 " + sym + netCost.toFixed(0) +
            "，已服役 " + daysUsed + " 天（约 " + (daysUsed / 365).toFixed(1) + " 年）。若用满目标 " +
            targetDays + " 天，日均成本将降至 " + sym + targetCpd + "/天。";
        } else {
          outNote.textContent = deviceLabel + " has a net ownership cost of " + sym + netCost.toFixed(0) +
            " across " + daysUsed + " days (" + (daysUsed / 365).toFixed(1) + " yrs). Reaching your " +
            targetDays + "-day target lowers its daily cost to " + sym + targetCpd + "/day.";
        }
      }
    }

    [elName, elCurrency, elBuyDate, elBuyPrice, elResale, elTargetDays].forEach(function (el) {
      if (el) el.addEventListener("input", recalcDevice);
      if (el) el.addEventListener("change", recalcDevice);
    });

    // Quick preset buttons for phones/earbuds/watches
    document.querySelectorAll("[data-device-preset]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const name = btn.getAttribute("data-name");
        const price = btn.getAttribute("data-price");
        const resale = btn.getAttribute("data-resale");
        const target = btn.getAttribute("data-target");
        if (elName) elName.value = name;
        if (elBuyPrice) elBuyPrice.value = price;
        if (elResale) elResale.value = resale;
        if (elTargetDays) elTargetDays.value = target;
        recalcDevice();
      });
    });

    recalcDevice();
  }

  // =========================================================================
  // Calculator 3: Year Visual Schedule & Milestone Planner + .ics Export
  // =========================================================================
  const yearPlanner = document.getElementById("year-schedule-planner");
  if (yearPlanner) {
    const lang = yearPlanner.getAttribute("data-lang") || "en";
    const isZh = lang === "zh";
    const yearSelect = document.getElementById("yp-year");
    const filterGroup = document.getElementById("yp-filters");
    const gridEl = document.getElementById("yp-grid");
    const tbody = document.getElementById("yp-tbody");
    const form = document.getElementById("yp-form");
    const elTitle = document.getElementById("yp-title");
    const elCat = document.getElementById("yp-cat");
    const elStart = document.getElementById("yp-start");
    const elEnd = document.getElementById("yp-end");
    const elNote = document.getElementById("yp-note");
    const exportBtn = document.getElementById("yp-export-ics");
    const copyBtn = document.getElementById("yp-copy");
    const submitBtn = document.getElementById("yp-submit");
    const cancelEditBtn = document.getElementById("yp-cancel-edit");

    const CAT_META = {
      exam: { en: "Exam / Study", zh: "考试 / 备考" },
      project: { en: "Project / Work", zh: "项目 / 里程碑" },
      holiday: { en: "Holiday / Trip", zh: "假期 / 出行" },
      milestone: { en: "Anniversary / Personal", zh: "纪念日 / 个人" },
      other: { en: "Other", zh: "其他" }
    };

    const MONTHS = isZh
      ? ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"]
      : ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

    let activeFilter = "all";
    let editingIndex = -1;

    let events = isZh
      ? [
          { title: "春节长假与返乡", cat: "holiday", start: "2027-02-05", end: "2027-02-12", note: "提前订票与核对调休补班" },
          { title: "春季资格考试 / 省考冲刺", cat: "exam", start: "2027-03-10", end: "2027-03-27", note: "每周六全真限时模考" },
          { title: "五一小长假拼假出游", cat: "holiday", start: "2027-05-01", end: "2027-05-05", note: "跨天行程色带" },
          { title: "年中核心项目 v2.0 交付", cat: "project", start: "2027-06-15", end: "2027-06-25", note: "上线前预留 3 天回归测试" },
          { title: "重要家庭纪念日", cat: "milestone", start: "2027-09-18", end: "2027-09-18", note: "提前 7 天准备" },
          { title: "国庆黄金周", cat: "holiday", start: "2027-10-01", end: "2027-10-07", note: "长假出行计划" }
        ]
      : [
          { title: "Q1 Product Release Sprint", cat: "project", start: "2027-02-15", end: "2027-02-26", note: "Freeze scope 5 days prior" },
          { title: "Certification Exam Window", cat: "exam", start: "2027-04-10", end: "2027-04-24", note: "Timed full-length mocks" },
          { title: "Memorial Day Long Weekend", cat: "holiday", start: "2027-05-29", end: "2027-06-01", note: "Book flights early" },
          { title: "Summer Family Trip", cat: "holiday", start: "2027-08-07", end: "2027-08-14", note: "Continuous multi-day bar" },
          { title: "Annual Anniversary", cat: "milestone", start: "2027-09-18", end: "2027-09-18", note: "Reserve dinner 1 week ahead" },
          { title: "Thanksgiving Holiday Break", cat: "holiday", start: "2027-11-25", end: "2027-11-28", note: "4-day break" }
        ];

    function daysInMonth(year, monthIdx) {
      return new Date(year, monthIdx + 1, 0).getDate();
    }

    function parseISO(s) {
      if (!s) return null;
      const d = new Date(s + "T00:00:00");
      return isNaN(d.getTime()) ? null : d;
    }

    function formatYYYYMMDD(d) {
      return d.getFullYear() +
        String(d.getMonth() + 1).padStart(2, "0") +
        String(d.getDate()).padStart(2, "0");
    }

    function daysBetween(a, b) {
      return Math.round((b.getTime() - a.getTime()) / 86400000);
    }

    function filteredEvents() {
      const yr = parseInt(yearSelect ? yearSelect.value : "2027", 10);
      return events
        .map(function (ev, idx) { return { ev: ev, idx: idx }; })
        .filter(function (item) {
          if (activeFilter !== "all" && item.ev.cat !== activeFilter) return false;
          const s = parseISO(item.ev.start);
          const e = parseISO(item.ev.end || item.ev.start);
          if (!s || !e) return false;
          return s.getFullYear() <= yr && e.getFullYear() >= yr;
        })
        .sort(function (a, b) { return a.ev.start.localeCompare(b.ev.start); });
    }

    function renderStats(list) {
      const now = new Date();
      now.setHours(0, 0, 0, 0);
      let upcoming = 0;
      let nextDelta = null;
      let totalSpanDays = 0;

      list.forEach(function (item) {
        const s = parseISO(item.ev.start);
        const e = parseISO(item.ev.end || item.ev.start);
        if (!s || !e) return;
        const span = Math.max(1, daysBetween(s, e) + 1);
        totalSpanDays += span;
        const diff = daysBetween(now, s);
        if (daysBetween(now, e) >= 0) {
          upcoming += 1;
          if (diff >= 0 && (nextDelta === null || diff < nextDelta)) {
            nextDelta = diff;
          } else if (diff < 0 && nextDelta === null) {
            nextDelta = 0;
          }
        }
      });

      const elTotal = document.getElementById("yp-stat-total");
      const elUp = document.getElementById("yp-stat-upcoming");
      const elNext = document.getElementById("yp-stat-next");
      const elSpan = document.getElementById("yp-stat-days");
      if (elTotal) elTotal.textContent = String(list.length);
      if (elUp) elUp.textContent = String(upcoming);
      if (elSpan) elSpan.textContent = totalSpanDays + (isZh ? " 天" : " d");
      if (elNext) {
        if (nextDelta === null) {
          elNext.textContent = "—";
        } else if (nextDelta === 0) {
          elNext.textContent = isZh ? "进行中 / 今天" : "Today / Active";
        } else {
          const wks = (nextDelta / 7).toFixed(1);
          elNext.textContent = isZh ? (nextDelta + " 天 (" + wks + "周)") : (nextDelta + "d (" + wks + "w)");
        }
      }
    }

    function renderYearGrid(list) {
      if (!gridEl) return;
      const yr = parseInt(yearSelect ? yearSelect.value : "2027", 10);
      gridEl.innerHTML = "";

      for (let m = 0; m < 12; m++) {
        const dim = daysInMonth(yr, m);
        const card = document.createElement("div");
        card.className = "month-card";

        const monthItems = [];
        const dayCats = new Array(31).fill("");
        const dayTitles = new Array(31).fill("");

        list.forEach(function (item) {
          const s = parseISO(item.ev.start);
          const e = parseISO(item.ev.end || item.ev.start);
          if (!s || !e) return;
          const mStart = new Date(yr, m, 1);
          const mEnd = new Date(yr, m, dim);
          if (e < mStart || s > mEnd) return;
          monthItems.push(item.ev);
          const clampedS = s < mStart ? mStart : s;
          const clampedE = e > mEnd ? mEnd : e;
          for (let d = clampedS.getDate(); d <= clampedE.getDate(); d++) {
            dayCats[d - 1] = "cat-" + item.ev.cat;
            dayTitles[d - 1] = dayTitles[d - 1]
              ? (dayTitles[d - 1] + " / " + item.ev.title)
              : (yr + "-" + String(m + 1).padStart(2, "0") + "-" + String(d).padStart(2, "0") + ": " + item.ev.title);
          }
        });

        let stripHtml = '<div class="month-strip">';
        for (let d = 1; d <= 31; d++) {
          if (d > dim) {
            stripHtml += '<span class="day-cell empty"></span>';
          } else {
            const cls = dayCats[d - 1] ? ("day-cell " + dayCats[d - 1]) : "day-cell";
            const tip = dayTitles[d - 1] ? (' title="' + dayTitles[d - 1].replace(/"/g, "&quot;") + '"') : "";
            stripHtml += '<span class="' + cls + '"' + tip + '></span>';
          }
        }
        stripHtml += "</div>";

        let tagsHtml = '<div class="month-tags">';
        if (monthItems.length === 0) {
          tagsHtml += '<span class="month-tag" style="color:var(--text-light);">' + (isZh ? "暂无排期节点" : "Open month") + '</span>';
        } else {
          monthItems.slice(0, 3).forEach(function (ev) {
            tagsHtml += '<span class="month-tag"><span class="cat-dot cat-' + ev.cat + '"></span>' +
              ev.title.replace(/</g, "&lt;") + '</span>';
          });
          if (monthItems.length > 3) {
            tagsHtml += '<span class="month-tag" style="color:var(--text-light);">+' + (monthItems.length - 3) + (isZh ? " 项更多" : " more") + '</span>';
          }
        }
        tagsHtml += "</div>";

        card.innerHTML =
          '<div class="month-card-head"><span>' + MONTHS[m] + '</span><span class="month-count">' +
          monthItems.length + (isZh ? " 项" : " ev") + '</span></div>' +
          stripHtml + tagsHtml;
        gridEl.appendChild(card);
      }
    }

    function renderTable(list) {
      if (!tbody) return;
      const now = new Date();
      now.setHours(0, 0, 0, 0);
      tbody.innerHTML = "";

      if (list.length === 0) {
        const tr = document.createElement("tr");
        tr.innerHTML = '<td colspan="6" style="text-align:center;color:var(--text-light);padding:20px;">' +
          (isZh ? "当前筛选下暂无节点，请在上方添加。" : "No milestones in this view yet. Add one above.") + '</td>';
        tbody.appendChild(tr);
        return;
      }

      list.forEach(function (item) {
        const ev = item.ev;
        const s = parseISO(ev.start);
        const e = parseISO(ev.end || ev.start);
        const span = s && e ? Math.max(1, daysBetween(s, e) + 1) : 1;
        const diff = s ? daysBetween(now, s) : 0;
        let remainText = "";
        if (diff > 0) {
          remainText = isZh ? (diff + " 天 (" + (diff / 7).toFixed(1) + "周)") : (diff + "d (" + (diff / 7).toFixed(1) + "w)");
        } else if (e && daysBetween(now, e) >= 0) {
          remainText = isZh ? "进行中" : "In progress";
        } else {
          remainText = isZh ? "已结束" : "Past";
        }
        const dateRange = ev.end && ev.end !== ev.start ? (ev.start + " → " + ev.end + " (" + span + (isZh ? "天" : "d") + ")") : ev.start;
        const catLabel = CAT_META[ev.cat] ? CAT_META[ev.cat][isZh ? "zh" : "en"] : ev.cat;

        const tr = document.createElement("tr");
        tr.innerHTML =
          '<td><strong>' + ev.title.replace(/</g, "&lt;") + '</strong>' +
          (ev.note ? '<div style="font-size:12px;color:var(--text-light);">' + ev.note.replace(/</g, "&lt;") + '</div>' : '') + '</td>' +
          '<td><span class="pill"><span class="cat-dot cat-' + ev.cat + '" style="margin-right:5px;"></span>' + catLabel + '</span></td>' +
          '<td class="mono" style="font-size:13px;">' + dateRange + '</td>' +
          '<td class="mono">' + remainText + '</td>' +
          '<td style="white-space:nowrap;">' +
            '<button type="button" class="btn btn-secondary btn-sm" data-edit="' + item.idx + '" style="margin-right:6px;">' + (isZh ? "编辑" : "Edit") + '</button>' +
            '<button type="button" class="btn btn-secondary btn-sm" data-del="' + item.idx + '">' + (isZh ? "删除" : "Delete") + '</button>' +
          '</td>';

        tr.querySelector("[data-edit]").addEventListener("click", function () {
          editingIndex = item.idx;
          if (elTitle) elTitle.value = ev.title;
          if (elCat) elCat.value = ev.cat;
          if (elStart) elStart.value = ev.start;
          if (elEnd) elEnd.value = ev.end || ev.start;
          if (elNote) elNote.value = ev.note || "";
          if (submitBtn) submitBtn.textContent = isZh ? "保存修改" : "Save Changes";
          if (cancelEditBtn) cancelEditBtn.style.display = "";
          if (elTitle) elTitle.focus();
        });

        tr.querySelector("[data-del]").addEventListener("click", function () {
          events.splice(item.idx, 1);
          if (editingIndex === item.idx) resetForm();
          renderAll();
        });

        tbody.appendChild(tr);
      });
    }

    function resetForm() {
      editingIndex = -1;
      if (form) form.reset();
      const yr = yearSelect ? yearSelect.value : "2027";
      if (elStart) elStart.value = yr + "-06-01";
      if (elEnd) elEnd.value = yr + "-06-03";
      if (submitBtn) submitBtn.textContent = isZh ? "+ 添加节点" : "+ Add Milestone";
      if (cancelEditBtn) cancelEditBtn.style.display = "none";
    }

    function renderAll() {
      const list = filteredEvents();
      renderStats(list);
      renderYearGrid(list);
      renderTable(list);
    }

    function escapeICS(str) {
      return String(str || "")
        .replace(/\\/g, "\\\\")
        .replace(/\n/g, "\\n")
        .replace(/,/g, "\\,")
        .replace(/;/g, "\\;");
    }

    function exportICS() {
      const list = filteredEvents();
      if (!list.length) return;
      const nowStamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
      const lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//PHKA Lab//Year Schedule Planner//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH"
      ];
      list.forEach(function (item, i) {
        const ev = item.ev;
        const s = parseISO(ev.start);
        const e = parseISO(ev.end || ev.start);
        if (!s || !e) return;
        const endExclusive = new Date(e.getTime());
        endExclusive.setDate(endExclusive.getDate() + 1);
        const catLabel = CAT_META[ev.cat] ? CAT_META[ev.cat][isZh ? "zh" : "en"] : ev.cat;
        lines.push("BEGIN:VEVENT");
        lines.push("UID:phkalab-" + Date.now() + "-" + i + "@phkalab.com");
        lines.push("DTSTAMP:" + nowStamp);
        lines.push("DTSTART;VALUE=DATE:" + formatYYYYMMDD(s));
        lines.push("DTEND;VALUE=DATE:" + formatYYYYMMDD(endExclusive));
        lines.push("SUMMARY:" + escapeICS(ev.title));
        lines.push("CATEGORIES:" + escapeICS(catLabel));
        if (ev.note) lines.push("DESCRIPTION:" + escapeICS(ev.note));
        lines.push("END:VEVENT");
      });
      lines.push("END:VCALENDAR");

      const blob = new Blob([lines.join("\r\n") + "\r\n"], { type: "text/calendar;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "phkalab-schedule-" + (yearSelect ? yearSelect.value : "2027") + ".ics";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    }

    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        const title = elTitle ? elTitle.value.trim() : "";
        const start = elStart ? elStart.value : "";
        let end = elEnd ? elEnd.value : start;
        if (!title || !start) return;
        if (!end || end < start) end = start;
        const item = {
          title: title,
          cat: elCat ? elCat.value : "milestone",
          start: start,
          end: end,
          note: elNote ? elNote.value.trim() : ""
        };
        if (editingIndex >= 0) {
          events[editingIndex] = item;
        } else {
          events.push(item);
        }
        resetForm();
        renderAll();
      });
    }

    if (cancelEditBtn) {
      cancelEditBtn.addEventListener("click", resetForm);
    }

    if (yearSelect) {
      yearSelect.addEventListener("change", function () {
        if (editingIndex < 0) {
          const yr = yearSelect.value;
          if (elStart) elStart.value = yr + "-06-01";
          if (elEnd) elEnd.value = yr + "-06-03";
        }
        renderAll();
      });
    }

    if (filterGroup) {
      filterGroup.querySelectorAll("[data-yp-filter]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          filterGroup.querySelectorAll("[data-yp-filter]").forEach(function (b) { b.classList.remove("active"); });
          btn.classList.add("active");
          activeFilter = btn.getAttribute("data-yp-filter") || "all";
          renderAll();
        });
      });
    }

    if (exportBtn) {
      exportBtn.addEventListener("click", exportICS);
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        const list = filteredEvents();
        const text = list.map(function (item) {
          const ev = item.ev;
          const range = ev.end && ev.end !== ev.start ? (ev.start + " ~ " + ev.end) : ev.start;
          return "- [" + range + "] " + ev.title + (ev.note ? (" — " + ev.note) : "");
        }).join("\n");
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () {
            const orig = copyBtn.textContent;
            copyBtn.textContent = isZh ? "已复制排期 ✓" : "Copied Schedule ✓";
            setTimeout(function () { copyBtn.textContent = orig; }, 1800);
          });
        }
      });
    }

    resetForm();
    renderAll();
  }

  // =========================================================================
  // Calculator 4: Travel Exploration Area & Fog Coverage Calculator (MistAtlas)
  // =========================================================================
  const exploreCalc = document.getElementById("travel-exploration-calc");
  if (exploreCalc) {
    const lang = exploreCalc.getAttribute("data-lang") || "en";
    const isZh = lang === "zh";
    const elCity = document.getElementById("te-city");
    const elCustomCity = document.getElementById("te-custom-city");
    const elCityArea = document.getElementById("te-city-area");
    const elWalkKm = document.getElementById("te-walk-km");
    const elBikeKm = document.getElementById("te-bike-km");
    const elRadiusKm = document.getElementById("te-radius-km");
    const elWidthM = document.getElementById("te-width-m");
    const elGauge = document.getElementById("te-gauge");
    const copyBtn = document.getElementById("te-copy");

    const CITIES = {
      tokyo: { en: "Tokyo (23 Wards)", zh: "东京 23 区", area: 627 },
      manhattan: { en: "Manhattan, NYC", zh: "纽约曼哈顿", area: 59.1 },
      paris: { en: "Paris (City Proper)", zh: "巴黎市区", area: 105.4 },
      london: { en: "Inner London", zh: "伦敦内城", area: 319 },
      shanghai: { en: "Shanghai (Inner Ring)", zh: "上海内环内", area: 120 },
      beijing: { en: "Beijing (Within 3rd Ring)", zh: "北京三环内", area: 159 },
      kyoto: { en: "Kyoto (Urban Core)", zh: "京都主城区", area: 147 },
      sanfrancisco: { en: "San Francisco", zh: "旧金山", area: 121.4 },
      custom: { en: "Custom City", zh: "自定义城市", area: 100 }
    };

    const RANKS = isZh
      ? [
          { min: 0, name: "Lv.1 初出茅庐行者" },
          { min: 1, name: "Lv.2 街区漫步者" },
          { min: 5, name: "Lv.3 城市探索者" },
          { min: 15, name: "Lv.4 迷雾开拓官" },
          { min: 40, name: "Lv.5 跨域远行者" },
          { min: 100, name: "Lv.6 传奇制图师" }
        ]
      : [
          { min: 0, name: "Lv.1 Trail Novice" },
          { min: 1, name: "Lv.2 Street Wanderer" },
          { min: 5, name: "Lv.3 City Pathfinder" },
          { min: 15, name: "Lv.4 Fog Pioneer" },
          { min: 40, name: "Lv.5 Horizon Ranger" },
          { min: 100, name: "Lv.6 Master Cartographer" }
        ];

    function getRank(km2) {
      let cur = RANKS[0].name;
      RANKS.forEach(function (r) {
        if (km2 >= r.min) cur = r.name;
      });
      return cur;
    }

    function recalcExplore() {
      const cityKey = elCity ? elCity.value : "tokyo";
      const cityObj = CITIES[cityKey] || CITIES.custom;
      const cityArea = Math.max(1, parseFloat(elCityArea ? elCityArea.value : cityObj.area) || cityObj.area);
      const walkKm = Math.max(0, parseFloat(elWalkKm ? elWalkKm.value : "0") || 0);
      const bikeKm = Math.max(0, parseFloat(elBikeKm ? elBikeKm.value : "0") || 0);
      const radiusKm = Math.max(0, parseFloat(elRadiusKm ? elRadiusKm.value : "0") || 0);
      const widthM = Math.max(20, parseFloat(elWidthM ? elWidthM.value : "80") || 80);

      // Unique route cleared area (accounting for mild route overlap: 0.72 factor) + daily home neighborhood exploration fraction
      const routeKm2 = (walkKm * 0.78 + bikeKm * 0.65) * (widthM / 1000);
      const homeAreaKm2 = Math.PI * radiusKm * radiusKm * 0.14;
      const totalKm2 = routeKm2 + homeAreaKm2;
      const totalSqMi = totalKm2 * 0.386102;
      const pitches = Math.round(totalKm2 / 0.00714);
      const coveragePct = Math.min(100, (totalKm2 / cityArea) * 100);
      const rank = getRank(totalKm2);

      const outKm2 = document.getElementById("te-out-km2");
      const outPitches = document.getElementById("te-out-pitches");
      const outCov = document.getElementById("te-out-cov");
      const outRank = document.getElementById("te-out-rank");
      const outNote = document.getElementById("te-out-note");

      if (outKm2) outKm2.textContent = totalKm2.toFixed(2) + " km²";
      if (outPitches) outPitches.textContent = pitches.toLocaleString();
      if (outCov) outCov.textContent = coveragePct.toFixed(2) + "%";
      if (outRank) outRank.textContent = rank;

      if (elGauge) {
        const filled = Math.min(20, Math.max(totalKm2 > 0 ? 1 : 0, Math.round((Math.min(100, coveragePct * 2) / 100) * 20)));
        elGauge.querySelectorAll(".gauge-seg").forEach(function (s, i) {
          s.className = "gauge-seg";
          if (i < filled) {
            if (coveragePct >= 20) s.classList.add("g-green");
            else if (coveragePct >= 5) s.classList.add("g-amber");
            else s.classList.add("g-red");
          }
        });
      }

      const cityName = (cityKey === "custom" && elCustomCity && elCustomCity.value.trim())
        ? elCustomCity.value.trim()
        : (isZh ? cityObj.zh : cityObj.en);

      if (outNote) {
        if (isZh) {
          outNote.textContent = "累计探索约 " + totalKm2.toFixed(2) + " km²（" + totalSqMi.toFixed(2) +
            " 平方英里），约等于 " + pitches.toLocaleString() + " 个标准足球场，占「" + cityName +
            "」（" + cityArea + " km²）面积的 " + coveragePct.toFixed(2) + "%，当前冒险等级：" + rank + "。";
        } else {
          outNote.textContent = "Estimated cleared area: " + totalKm2.toFixed(2) + " km² (" + totalSqMi.toFixed(2) +
            " sq mi) — roughly " + pitches.toLocaleString() + " standard soccer pitches, or " +
            coveragePct.toFixed(2) + "% of " + cityName + " (" + cityArea + " km²). Current rank: " + rank + ".";
        }
      }
    }

    if (elCity) {
      elCity.addEventListener("change", function () {
        const obj = CITIES[elCity.value] || CITIES.custom;
        if (elCityArea) elCityArea.value = obj.area;
        if (elCustomCity) elCustomCity.style.display = elCity.value === "custom" ? "" : "none";
        recalcExplore();
      });
    }

    [elCustomCity, elCityArea, elWalkKm, elBikeKm, elRadiusKm, elWidthM].forEach(function (el) {
      if (el) el.addEventListener("input", recalcExplore);
    });

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        const noteEl = document.getElementById("te-out-note");
        const txt = noteEl ? noteEl.textContent : "";
        if (txt && navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(function () {
            const orig = copyBtn.textContent;
            copyBtn.textContent = isZh ? "已复制战绩 ✓" : "Copied Stats ✓";
            setTimeout(function () { copyBtn.textContent = orig; }, 1800);
          });
        }
      });
    }

    recalcExplore();
  }

  // =========================================================================
  // Calculator 5: CarPlay Parked Video Compatibility & NAS Checklist (CabinReel)
  // =========================================================================
  const cpChecker = document.getElementById("carplay-video-checker");
  if (cpChecker) {
    const lang = cpChecker.getAttribute("data-lang") || "en";
    const isZh = lang === "zh";
    const elIos = document.getElementById("cp-ios");
    const elHead = document.getElementById("cp-headunit");
    const elSource = document.getElementById("cp-source");
    const outStatus = document.getElementById("cp-out-status");
    const outMode = document.getElementById("cp-out-mode");
    const outTier = document.getElementById("cp-out-tier");
    const outAdvice = document.getElementById("cp-out-advice");
    const outList = document.getElementById("cp-out-checklist");

    function updateChecker() {
      const ios = elIos ? elIos.value : "26.4";
      const head = elHead ? elHead.value : "mfi-video";
      const src = elSource ? elSource.value : "local";

      let statusTxt = "";
      let modeTxt = "";
      let adviceTxt = "";

      if (ios !== "26.4") {
        statusTxt = isZh ? "需先升级至 iOS 26.4+" : "iOS 26.4+ Required";
        modeTxt = isZh ? "当前仅音频 / 手机端播放" : "Audio-Only / iPhone Only";
        adviceTxt = isZh
          ? "Apple 官方 CarPlay 驻车视频框架要求 iPhone 系统为 iOS 26.4 及以上。升级系统前，CarPlay 连接将自动降级为纯音频 Now Playing。"
          : "Apple's official CarPlay Video framework requires iOS 26.4 or later. On earlier iOS versions, CarPlay playback falls back automatically to audio-only Now Playing.";
      } else if (head === "mfi-video" || head === "adapter-video") {
        statusTxt = isZh ? "支持 P 档驻车视频 ✓" : "Parked Video Ready ✓";
        modeTxt = isZh ? "P 档视频 · 行驶自动降级音频" : "Park (P) Video + Auto Audio Fallback";
        adviceTxt = isZh
          ? "满足官方双重前提！驻车挂入 P 档即可安全观看你的自有片源；切出 P 档行驶时将自动平滑降级为 CarPlay 纯音频 Now Playing。"
          : "Both official requirements are met! Enjoy parked (P) video playback of your own media, with seamless automatic fallback to CarPlay audio-only Now Playing as soon as you leave Park.";
      } else if (head === "audio-only") {
        statusTxt = isZh ? "自动降级纯音频" : "Audio-Only Fallback";
        modeTxt = isZh ? "CarPlay 纯音频 Now Playing" : "CarPlay Now Playing Audio";
        adviceTxt = isZh
          ? "你的车机固件暂不支持 Apple MFi 视频协议。驻车影院会自动平滑降级为 CarPlay 纯音频 Now Playing，同时你仍可在驻车时用 iPhone 本机屏幕播放自有片源。"
          : "Your head-unit firmware does not support Apple's MFi video protocol yet. CabinReel automatically falls back to CarPlay Now Playing audio while still playing video on your iPhone screen when parked.";
      } else {
        statusTxt = isZh ? "建议免费版实车自测" : "Test With Free Tier";
        modeTxt = isZh ? "支持则放视频 / 否则降级音频" : "Video if MFi / Audio Fallback";
        adviceTxt = isZh
          ? "不确定原厂车机是否已推送 MFi 视频固件时，建议先用驻车影院免费版导入一段本地 MP4 在 P 档实车测试；暂不支持时会自动降级纯音频。"
          : "If you are unsure whether your factory head unit has MFi video firmware, test a local MP4 clip in Park using CabinReel's free tier first — unsupported units fall back cleanly to audio.";
      }

      const isFreeSrc = src === "local";
      const tierTxt = isFreeSrc
        ? (isZh ? "免费版直接可用" : "Included in Free Tier")
        : (isZh ? "CabinReel Pro（含免费试用）" : "CabinReel Pro (Free Trial Available)");

      const checklist = [];
      if (src === "local") {
        checklist.push(isZh ? "将自有 MP4 或 MOV 影片放入 iPhone「文件」App 或相册。" : "Save your own MP4 or MOV video files in iPhone Files or Photos.");
        checklist.push(isZh ? "推荐使用 720p–1080p H.264 / HEVC + AAC 立体声编码，硬解省电不发烫。" : "Use 720p–1080p H.264 or HEVC with AAC stereo audio for cool hardware decoding.");
        checklist.push(isZh ? "地下车库快充无网环境亦可零缓冲流畅播放。" : "Plays smoothly with zero cell signal in underground EV charging garages.");
      } else if (src === "webdav") {
        checklist.push(isZh ? "在极空间、群晖或自建 NAS 开启 WebDAV（外网 5G 务必开启 HTTPS）。" : "Enable WebDAV (with HTTPS for cellular 5G access) on Synology, ZSpace, or your home NAS.");
        checklist.push(isZh ? "创建仅对影音目录有「只读权限」的独立子账号，安全防误删。" : "Create a dedicated read-only user account scoped strictly to your media folder.");
        checklist.push(isZh ? "凭据仅加密保存在 iOS 本机钥匙串中，绝不上传至任何开发者服务器。" : "Credentials stay encrypted exclusively inside iOS Keychain — zero developer servers.");
      } else if (src === "smb") {
        checklist.push(isZh ? "在 NAS 开启 SMBv2/v3（关闭老旧 SMBv1），并为车内连接分配只读共享账号。" : "Enable SMBv2/v3 (disable SMBv1) on your NAS with a read-only share account.");
        checklist.push(isZh ? "SMB 仅建议用于家庭车库 Wi-Fi 或个人加密私有组网，切勿公网直开 445 端口。" : "Use SMB only on local garage Wi-Fi or a private encrypted VPN — never expose port 445 publicly.");
        checklist.push(isZh ? "搭配驻车影院 Pro 续播记忆，每次驻车无缝接着看。" : "Pair with CabinReel Pro resume memory for instant continuation at your next stop.");
      } else if (src === "emby") {
        checklist.push(isZh ? "准备自建 Emby 服务器 HTTPS 地址及专用非管理员观看子账号。" : "Prepare your self-hosted Emby HTTPS server URL and a non-admin viewer account.");
        checklist.push(isZh ? "优先存放 1080p H.264 / HEVC 片源，减少家里 NAS 实时转码负载。" : "Keep 1080p H.264/HEVC copies to minimize home NAS transcoding CPU load.");
        checklist.push(isZh ? "请求直达你的私有 Emby 服务器，无第三方中转与广告。" : "Connects directly to your own Emby host with zero third-party relay or ads.");
      } else {
        checklist.push(isZh ? "整理个人合法自有链接为标准 #EXTM3U 文本文件（UTF-8 编码防乱码）。" : "Format your own personal media URLs in a standard UTF-8 #EXTM3U playlist.");
        checklist.push(isZh ? "驻车影院严格遵守纯自有片源（BYOC），绝不内置任何第三方影视或直播源。" : "CabinReel is strictly BYOC — zero built-in third-party movies or broadcast channels.");
        checklist.push(isZh ? "播放列表仅保存在你的 iPhone 本地，支持断点续播。" : "Playlists stay strictly on your iPhone with resume memory.");
      }

      if (outStatus) outStatus.textContent = statusTxt;
      if (outMode) outMode.textContent = modeTxt;
      if (outTier) outTier.textContent = tierTxt;
      if (outAdvice) outAdvice.textContent = adviceTxt;
      if (outList) {
        outList.innerHTML = checklist.map(function (item) {
          return "<li>" + item + "</li>";
        }).join("");
      }
    }

    [elIos, elHead, elSource].forEach(function (el) {
      if (el) el.addEventListener("change", updateChecker);
    });
    updateChecker();
  }
})();
