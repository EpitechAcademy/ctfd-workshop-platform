/* WRP adapter for « Monter le PC » (asm-arena_runtime/pc, docs/RUNTIME_PROTOCOL.md).
 * Runs INSIDE the runtime frame, injected by the host. Parts 1 and 2 are validated with
 * instructor codes, so this adapter only does the handshake and passes the step name to the
 * page (window.AsmPc.suivreEtape, when the page defines it).
 */
(function () {
  var PROTOCOL = 1;
  function send(msg) { msg.wrp = PROTOCOL; parent.postMessage(msg, window.location.origin); }
  window.addEventListener("message", function (ev) {
    if (ev.source !== parent || ev.origin !== window.location.origin) return;
    var msg = ev.data; if (!msg || msg.wrp !== PROTOCOL) return;
    if ((msg.type === "init" || msg.type === "step") && msg.step && window.AsmPc && window.AsmPc.suivreEtape) window.AsmPc.suivreEtape(msg.step);
  });
  var waited = 0;
  var timer = setInterval(function () {
    waited += 100;
    if (document.getElementById("scene3d") || waited >= 15000) { clearInterval(timer); send({ type: "ready", runtime: "pc-builder", protocol: PROTOCOL, capabilities: ["storage"], storageKeys: [] }); }
  }, 100);
})();
