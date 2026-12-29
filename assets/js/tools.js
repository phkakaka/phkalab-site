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
})();
