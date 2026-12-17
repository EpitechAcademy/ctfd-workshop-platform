/* Self-check lists (checklist.py): tick, remember, and say when the step is ready.
 *
 * Purely a reading aid for the participant: nothing is sent to the server and
 * validation is unchanged. Ticks are kept in this browser's localStorage, per
 * account, page, step and line text, so a reload or a step re-fetched after a solve
 * keeps them, and the next participant on a shared computer starts with none.
 * Look and states: workshop.css, « Self-check lists »; DESIGN.md says why.
 */
(function () {
  "use strict";
  var KEY = "ws-check:";

  function stepOf(list) {
    var step = list.closest("[data-challenge-id]");
    return step ? step.getAttribute("data-challenge-id") : "page";
  }
  // Keyed by the line's own text, not its position: when an author edits a list, a tick
  // stays on the line it was given to, and a rewritten line starts unticked.
  // The account first: two participants on one browser never share ticks.
  // Same id runtime.js keys its workspace owner on.
  function account() { return (window.init && window.init.userId) || 0; }
  function keyOf(list, box) {
    // The label alone: an item may also hold a code block or a sub-list.
    var text = box.closest(".ws-check").textContent.replace(/\s+/g, " ").trim();
    return KEY + account() + ":" + location.pathname + ":" + stepOf(list) + ":" + text;
  }
  function read(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  // Only a difference from what the author wrote is kept: "1" ticked, "0" unticked
  // (a line written `[x]` that the participant unticked stays unticked).
  function write(key, box) {
    try {
      if (box.checked === box.defaultChecked) localStorage.removeItem(key);
      else localStorage.setItem(key, box.checked ? "1" : "0");
    } catch (e) { /* private mode */ }
  }

  function refresh(list) {
    var boxes = list.querySelectorAll(".ws-check-box");
    var done = boxes.length > 0;
    boxes.forEach(function (box) {
      box.closest(".ws-check-item").classList.toggle("ws-checked", box.checked);
      if (!box.checked) done = false;
    });
    list.classList.toggle("ws-checklist-done", done);
    var ready = list.querySelector(".ws-check-ready");
    if (ready) ready.hidden = !done;
  }

  function build(list) {
    if (list.dataset.wsReady) return;
    list.dataset.wsReady = "1";
    list.querySelectorAll(".ws-check-box").forEach(function (box) {
      var kept = read(keyOf(list, box));
      if (kept === "1") box.checked = true;
      else if (kept === "0") box.checked = false;
      box.addEventListener("change", function () {
        write(keyOf(list, box), box);
        refresh(list);
      });
    });
    refresh(list);
  }

  function init() { document.querySelectorAll("[data-ws-checklist]").forEach(build); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
  // Step bodies fetched later (a step opened, a solve) get the same treatment.
  new MutationObserver(init).observe(document.body, { childList: true, subtree: true });
})();
