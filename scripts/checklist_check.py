"""Check of the self-check lists (checklist.py, checklist.js, workshop.css), with no CTFd instance.

    python3 scripts/checklist_check.py      # from the platform repository root
"""
import os
import re
import sys
import types

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PLUGIN = os.path.join(ROOT, "plugins", "workshop")
sys.path.insert(0, PLUGIN)
# checklist.py only needs gettext from flask_babel: stub it.
sys.modules.setdefault("flask_babel", types.SimpleNamespace(gettext=lambda s: s))
from checklist import place_checklists  # noqa: E402

failures = 0


def check(name, cond):
    global failures
    print(("ok   " if cond else "FAIL ") + name)
    failures += 0 if cond else 1


def read(*parts):
    with open(os.path.join(PLUGIN, *parts), encoding="utf-8") as f:
        return f.read()


# --- checklist.py: which lists become checklists
tight = "<ul>\n<li>[ ] Un seul <code>h1</code>.</li>\n<li>[x] Six tailles.</li>\n</ul>"
out = place_checklists(tight)
check("a task list becomes a checklist", "data-ws-checklist" in out and out.count('class="ws-check-box"') == 2)
check("[x] starts ticked", 'class="ws-check-box" checked' in out)
check("inline code is kept", "<code>h1</code>" in out)
check("the ready line starts hidden", 'role="status" hidden' in out and "Ready to submit this step" in out)
check("the ready line carries no inline glyph (CSS draws it)", "<svg" not in out)

loose = "<ul>\n<li>\n<p>[ ] Premier.</p>\n</li>\n<li>\n<p>[ ] Second.</p>\n</li>\n</ul>"
check("a loose list (with <p>) is recognised", place_checklists(loose).count("ws-check-box") == 2)

mixed = "<ul>\n<li>[ ] Une tâche.</li>\n<li>Un élément ordinaire.</li>\n</ul>"
check("a mixed list is left alone", place_checklists(mixed) == mixed)

plain = "<ul>\n<li>Rien à cocher.</li>\n</ul><p>Texte [ ] entre crochets.</p>"
check("an ordinary list and brackets in prose are left alone", place_checklists(plain) == plain)

two = tight + "<p>entre</p>" + tight
check("two lists in one step", place_checklists(two).count("data-ws-checklist") == 2)

# An item with more than its first line: the label holds that line only.
block = ("<ul>\n<li>\n<p>[ ] Tape :</p>\n<pre><code>x = 1\n</code></pre>\n</li>\n"
         "<li>\n<p>[ ] Second.</p>\n<p>Suite.</p>\n</li>\n</ul>")
out = place_checklists(block)
check("a code block or a second paragraph sits after the label, not in it",
      '<span class="ws-check-text">Tape :</span></label><div class="ws-check-more"><pre>' in out
      and '<span class="ws-check-text">Second.</span></label><div class="ws-check-more"><p>Suite.</p></div>' in out)
check("the markup stays balanced", len(re.findall(r"<p[ >]", out)) == out.count("</p>") and out.count("<label") == 2)

sub = "<ul>\n<li>[ ] A\n<ul>\n<li>un détail</li>\n</ul>\n</li>\n<li>[ ] B</li>\n</ul>"
out = place_checklists(sub)
check("a task list with an ordinary sub-list is a checklist, the sub-list kept under its line",
      out.count("ws-check-box") == 2 and "<ul>\n<li>un détail</li>\n</ul>" in out and "[ ]" not in out)

deep = "<ul>\n<li>[ ] A\n<ul>\n<li>[ ] A1</li>\n<li>[x] A2</li>\n</ul>\n</li>\n<li>[ ] B</li>\n</ul>"
out = place_checklists(deep)
check("nested task lists are boxes of one checklist, with one ready line",
      out.count("ws-check-box") == 4 and out.count("data-ws-checklist") == 1
      and out.count("ws-check-ready") == 1 and "[ ]" not in out and "[x]" not in out)

under = "<ul>\n<li>Pour finir\n<ul>\n<li>[ ] A</li>\n</ul>\n</li>\n</ul>"
out = place_checklists(under)
check("a task list inside an ordinary list is a checklist of its own",
      out.startswith("<ul>\n<li>Pour finir") and out.count("data-ws-checklist") == 1 and "[ ]" not in out)

broken = "<ul>\n<li>[ ] A</li>\n<p>[ ] hors liste</p>"
check("unbalanced author HTML is left as written", place_checklists(broken) == broken)

# --- wiring
check("page.py renders checklists in both halves of a step",
      read("page.py").count("place_checklists(") == 2)  # description and description_after
check("__init__.py loads checklist.js", "/plugins/workshop/assets/checklist.js" in read("__init__.py"))
js = read("assets", "checklist.js")
check("ticks are kept per account (two participants on one browser never share them)",
      "window.init.userId" in js and "KEY + account()" in js)
po = read("translations", "fr", "LC_MESSAGES", "messages.po")
check("the ready line is translated", 'msgid "Ready to submit this step"\nmsgstr "Prêt à valider l\'étape"' in po)

check("an author's [x] the participant unticks is remembered",
      "box.defaultChecked" in js and 'kept === "0"' in js)
check("a tick is keyed by its own line, not by what the item holds under it",
      'box.closest(".ws-check").textContent' in js)

# --- design system (DESIGN.md, « Self-check lists »): tokens, not literals
css = read("assets", "workshop.css")
block = css[css.index("Self-check lists (checklist.py"):css.index("@keyframes ws-check-ready-in")]
check("the boxes take the do-it accent", "accent-color: var(--ws-doit-accent)" in block)
check("the ready line takes --bs-success", "color: var(--bs-success)" in block)
check("no literal colour in the checklist styles", not re.search(r"#[0-9a-fA-F]{3,8}\b", block))
check("only transform is transitioned", all("transform" in t for t in re.findall(r"transition:([^;]*);", block)))
check("hover sits behind a fine pointer", "@media (hover: hover) and (pointer: fine)" in block)
check("a validated step no longer says it is ready to submit",
      ".ws-step.ws-done .ws-check-ready { display: none; }" in css)
check("the ready glyph comes from CSS", '.ws-check-ready::before' in block and '"Font Awesome 6 Free"' in block)

sys.exit(1 if failures else 0)
