/* WRP adapter for Territoire (asm-arena_runtime, docs/RUNTIME_PROTOCOL.md).
 *
 * Runs INSIDE the runtime frame, injected by the host (assets/runtime.js).
 *
 * The runtime is the arena: an editor, the shared memory, the bots. It keeps
 * the participant's program in localStorage (js/ui.js, keys aa.*), which the
 * host snapshots server-side (§6). Victories against a bot can show a token
 * (js/platform.js, arene{…}) once the runtime is given the instance secret;
 * this early build validates with instructor codes, so the adapter only hands
 * the secret over and proposes the token if the runtime ever emits one.
 */
(function () {
  var PROTOCOL = 1;
  var RUNTIME = "asm-arena";
  var STORAGE_KEYS = ["aa.code", "aa.code.libre", "aa.bot", "aa.disposition"];
  var params = {};

  function send(msg) {
    msg.wrp = PROTOCOL;
    parent.postMessage(msg, window.location.origin);
  }

  function focusEditor() {
    var el = document.getElementById("source");
    if (el) el.focus({ preventScroll: true });
  }

  window.addEventListener("message", function (ev) {
    if (ev.source !== parent || ev.origin !== window.location.origin) return;
    var msg = ev.data;
    if (!msg || msg.wrp !== PROTOCOL) return;
    if (msg.type === "focus") focusEditor();
    if (msg.type === "init" && msg.params) {
      params = msg.params;
      if (window.AsmArena && params.token_secret) window.AsmArena.setSecret(params.token_secret);
    }
    if (msg.type === "init" || msg.type === "step") followStep(msg.step);
  });

  function followStep(step) {
    if (!step || !window.AsmArena || !window.AsmArena.setMatch) return;
    var steps = params.steps || {};
    // "*" holds the settings of every step not listed; a listed step overrides them
    var match = Object.assign({}, steps["*"] || {}, steps[step.name] || {});
    if (!steps[step.name]) {
      // a bot step with no explicit setting: the bot is its token_id
      var ex = (params.exercises || {})[String(step.id)];
      if (ex) match.bot = parseInt(ex, 10);
    }
    if (Object.keys(match).length) window.AsmArena.setMatch(match);
  }

  window.addEventListener("aa:jeton", function (ev) {
    var d = ev.detail || {};
    var map = params.exercises || {};
    for (var id in map) {
      if (String(map[id]) === String(d.bot) && typeof d.jeton === "string") {
        send({ type: "propose", step: { id: parseInt(id, 10) }, submission: d.jeton });
        return;
      }
    }
  });

  function announce() {
    send({ type: "ready", runtime: RUNTIME, protocol: PROTOCOL,
           capabilities: ["focus", "propose", "storage"],
           storageKeys: STORAGE_KEYS });
  }

  var waited = 0;
  var timer = setInterval(function () {
    waited += 100;
    if (document.getElementById("grille") || waited >= 15000) {
      clearInterval(timer);
      announce();
    }
  }, 100);
})();
