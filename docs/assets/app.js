/* DOT Consortium Directory — Interactive Filter, Sort & Annual Cost Calculator */
(function () {
  "use strict";

  // 1. Directory Table Filter & Sort
  const table = document.getElementById("provider-table");
  if (table) {
    const tbody = table.querySelector("tbody");
    const catSelect = document.getElementById("filter-category");
    const modelSelect = document.getElementById("filter-model");
    const chSelect = document.getElementById("filter-clearinghouse");
    const sortSelect = document.getElementById("sort-providers");
    const countEl = document.getElementById("provider-count");

    function updateTable() {
      const rows = Array.from(tbody.querySelectorAll("tr"));
      const cat = catSelect ? catSelect.value : "all";
      const model = modelSelect ? modelSelect.value : "all";
      const ch = chSelect ? chSelect.value : "all";
      const sortBy = sortSelect ? sortSelect.value : "default";

      let visibleCount = 0;
      rows.forEach((row) => {
        const rCat = row.dataset.category || "";
        const rRandoms = row.dataset.randoms || "no";
        const rCh = row.dataset.clearinghouse || "no";

        let show = true;
        if (cat !== "all" && rCat !== cat) show = false;
        if (model === "randoms_included" && rRandoms !== "yes") show = false;
        if (model === "pay_per_test" && (rCat !== "consortium" || rRandoms === "yes")) show = false;
        if (ch === "included" && rCh !== "yes") show = false;

        row.classList.toggle("hidden", !show);
        if (show) visibleCount++;
      });

      if (sortBy !== "default") {
        rows.sort((a, b) => {
          if (sortBy === "name") {
            return (a.dataset.name || "").localeCompare(b.dataset.name || "");
          }
          const numA = parseFloat(a.dataset[sortBy] || "999999");
          const numB = parseFloat(b.dataset[sortBy] || "999999");
          return numA - numB;
        });
        rows.forEach((r) => tbody.appendChild(r));
      }

      if (countEl) {
        countEl.textContent = "Showing " + visibleCount + " verified provider" + (visibleCount === 1 ? "" : "s");
      }
    }

    [catSelect, modelSelect, chSelect, sortSelect].forEach((el) => {
      if (el) el.addEventListener("change", updateTable);
    });
    updateTable();
  }

  // 2. Interactive Owner-Operator / Small Fleet Annual Cost Calculator
  const calcContainer = document.getElementById("cost-calculator");
  if (calcContainer) {
    const driversInput = document.getElementById("calc-drivers");
    const preEmpInput = document.getElementById("calc-preemp");
    const randDrugInput = document.getElementById("calc-rand-drug");
    const randAlcInput = document.getElementById("calc-rand-alc");
    const resultsEl = document.getElementById("calc-results");

    // Verified published pricing as of 2026-12-18
    const providers = [
      {
        slug: "evergreen-comply",
        name: "Evergreen Comply",
        calc: function (drivers, preEmp, randDrug, randAlc) {
          const membership = 99 * drivers;
          const pre = preEmp ? 65 * drivers : 0;
          const rDrug = 0; // included
          const rAlc = 0;  // included
          return {
            total: membership + pre + rDrug + rAlc,
            note: "$" + membership + " membership (" + drivers + "×$99) + $" + pre + " pre-emp ($65/ea) + $0 randoms (included) + yearly Clearinghouse query included"
          };
        }
      },
      {
        slug: "vertical-identity",
        name: "Vertical Identity",
        calc: function (drivers, preEmp, randDrug, randAlc) {
          const perDriver = 85 + Math.max(0, drivers - 1) * 25;
          const membership = Math.min(perDriver, 295);
          const pre = preEmp ? 69 * drivers : 0;
          const rDrug = 69 * randDrug;
          const rAlc = 59 * randAlc;
          return {
            total: membership + pre + rDrug + rAlc,
            note: "$" + membership + " membership (DQF Pro + C/TPA incl.) + $" + pre + " pre-emp ($69) + $" + rDrug + " random drug ($69) + $" + rAlc + " alcohol ($59)"
          };
        }
      },
      {
        slug: "trucking-comply",
        name: "Trucking Comply",
        calc: function (drivers, preEmp, randDrug, randAlc) {
          const membership = 100; // $80 yr 1 with CONSORTIUM20, $100 regular
          const pre = preEmp ? 57 * drivers : 0;
          const rDrug = 57 * randDrug;
          const alcNote = randAlc > 0 ? " (+ alcohol test at clinic rate)" : "";
          return {
            total: membership + pre + rDrug,
            note: "$100 flat unlimited-driver membership ($80 yr 1 w/ CONSORTIUM20) + $" + pre + " pre-emp ($57) + $" + rDrug + " random drug ($57)" + alcNote
          };
        }
      },
      {
        slug: "us-drug-test-centers",
        name: "US Drug Test Centers (Consortium Only)",
        calc: function (drivers, preEmp, randDrug, randAlc) {
          const membership = 199.95 * drivers;
          return {
            total: membership,
            note: "$" + membership.toFixed(2) + " (" + drivers + "×$199.95; renews Dec 1) — pre-employment, random drug & random alcohol tests included ($0 extra). Add $79.95/driver for Clearinghouse tier."
          };
        }
      },
      {
        slug: "labworks-usa",
        name: "Labworks USA",
        calc: function (drivers, preEmp, randDrug, randAlc) {
          const membership = 49.95 + 18 * drivers;
          const pre = preEmp ? 83 * drivers : 0;
          const rDrug = 82 * randDrug;
          const rAlc = 85 * randAlc;
          return {
            total: membership + pre + rDrug + rAlc,
            note: "$49.95 base + $" + (18 * drivers) + " driver files ($18/ea) + $" + pre + " pre-emp ($83) + $" + rDrug + " random drug ($82) + $" + rAlc + " alcohol ($85). Policy ($78) & Clearinghouse ($21/driver) separate."
          };
        }
      }
    ];

    function renderCalc() {
      const drivers = Math.max(1, Math.min(25, parseInt(driversInput.value, 10) || 1));
      const preEmp = preEmpInput.checked;
      const randDrug = Math.max(0, Math.min(25, parseInt(randDrugInput.value, 10) || 0));
      const randAlc = Math.max(0, Math.min(25, parseInt(randAlcInput.value, 10) || 0));

      const rows = providers.map((p) => {
        const res = p.calc(drivers, preEmp, randDrug, randAlc);
        return { slug: p.slug, name: p.name, total: res.total, note: res.note };
      });
      rows.sort((a, b) => a.total - b.total);
      const bestTotal = rows[0].total;

      resultsEl.innerHTML = rows
        .map((r, idx) => {
          const isBest = idx === 0 && r.total === bestTotal;
          return (
            '<div class="calc-card' + (isBest ? " best" : "") + '">' +
            (isBest ? '<span class="badge badge-green">Lowest Est. Total</span>' : "") +
            '<div style="font-weight:700;margin-top:0.25rem;"><a href="providers/' + r.slug + '.html">' + r.name + "</a></div>" +
            '<div class="calc-total">$' + r.total.toFixed(2).replace(/\.00$/, "") + "</div>" +
            '<p class="calc-breakdown">' + r.note + "</p>" +
            "</div>"
          );
        })
        .join("");
    }

    [driversInput, preEmpInput, randDrugInput, randAlcInput].forEach((el) => {
      if (el) el.addEventListener("input", renderCalc);
      if (el) el.addEventListener("change", renderCalc);
    });
    renderCalc();
  }
})();
