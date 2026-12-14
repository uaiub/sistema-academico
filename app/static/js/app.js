/* Sistema Académico · interacciones (sin dependencias) */
(function () {
  "use strict";
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };

  // Avatares con color determinista según el nombre
  var palette = [["#6366f1","#8b5cf6"],["#06b6d4","#3b82f6"],["#f59e0b","#f97316"],["#10b981","#22c55e"],["#ec4899","#f43f5e"],["#14b8a6","#0ea5e9"]];
  $$(".avatar[data-name]").forEach(function (el) {
    var n = el.getAttribute("data-name") || "", h = 0;
    for (var i = 0; i < n.length; i++) { h = (h * 31 + n.charCodeAt(i)) >>> 0; }
    var p = palette[h % palette.length];
    el.style.background = "linear-gradient(135deg," + p[0] + "," + p[1] + ")";
  });

  // Contadores animados
  $$(".count").forEach(function (el) {
    var to = parseFloat(el.getAttribute("data-to")) || 0;
    var dec = parseInt(el.getAttribute("data-decimals") || "0", 10);
    var start = null, dur = 1100;
    function step(ts) {
      if (start === null) { start = ts; }
      var t = Math.min((ts - start) / dur, 1), e = 1 - Math.pow(1 - t, 3);
      el.textContent = (to * e).toFixed(dec);
      if (t < 1) { requestAnimationFrame(step); } else { el.textContent = to.toFixed(dec); }
    }
    el.textContent = (0).toFixed(dec);
    requestAnimationFrame(step);
  });

  // Barras y donut animados al cargar
  window.addEventListener("load", function () {
    setTimeout(function () {
      $$(".bar-fill").forEach(function (b) { b.style.width = b.getAttribute("data-w") + "%"; });
      $$(".donut-seg").forEach(function (c) { c.setAttribute("stroke-dasharray", c.getAttribute("data-dash")); });
    }, 150);
  });

  // Diálogos modales
  $$("[data-open]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var dlg = document.getElementById(btn.getAttribute("data-open"));
      if (!dlg) { return; }
      var form = $("form", dlg);
      if (btn.hasAttribute("data-action") && form) { form.setAttribute("action", btn.getAttribute("data-action")); }
      var text = btn.getAttribute("data-text");
      if (text) { var t = $("#confirm-text", dlg); if (t) { t.textContent = text; } }
      ["code","first_name","last_name","email","career","name","credits","teacher","period"].forEach(function (k) {
        if (btn.hasAttribute("data-" + k)) {
          var input = $("#edit-" + k, dlg);
          if (input) { input.value = btn.getAttribute("data-" + k); }
        }
      });
      if (typeof dlg.showModal === "function") { dlg.showModal(); } else { dlg.setAttribute("open", ""); }
    });
  });
  $$("[data-close]").forEach(function (b) {
    b.addEventListener("click", function () { var d = b.closest("dialog"); if (d) { d.close(); } });
  });
  $$("dialog").forEach(function (d) {
    d.addEventListener("click", function (e) { if (e.target === d) { d.close(); } });
  });

  // Menú móvil
  var sb = $("#sidebar"), sc = $("#scrim"), mb = $("#menuBtn");
  function toggle(open) { if (!sb) { return; } sb.classList.toggle("open", open); sc.classList.toggle("show", open); }
  if (mb) { mb.addEventListener("click", function () { toggle(!sb.classList.contains("open")); }); }
  if (sc) { sc.addEventListener("click", function () { toggle(false); }); }

  // Toasts con cierre automático
  $$(".toast").forEach(function (t, i) {
    setTimeout(function () { t.classList.add("hide"); setTimeout(function () { t.remove(); }, 450); }, 4500 + i * 500);
  });

  // Evita doble envío de formularios
  $$("form").forEach(function (f) {
    f.addEventListener("submit", function () {
      $$("button[type=submit],button:not([type])", f).forEach(function (b) { setTimeout(function () { b.disabled = true; }, 0); });
    });
  });
})();
