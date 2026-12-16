"""Self-check lists: GitHub's task-list syntax, made clickable for the participant.

An author writes, in a step's do-it section:

    - [ ] Une liste à puces de trois éléments s'affiche.
    - [ ] Les numéros s'affichent sans que tu les tapes.

GitHub renders it as checkboxes, so the subject reads the same in the repo.
Core CTFd's markdown (`CTFd.utils.markdown`) does not enable cmark's
`tasklist` extension, so here the list arrives as `<li>[ ] …</li>`. This turns
every list whose items ALL start with `[ ]` or `[x]` into a checklist the
participant can tick, plus a line « Prêt à valider l'étape » that
assets/checklist.js reveals once every box is ticked.

Why: the participant sees their own progress inside a step, item by item,
instead of waiting for the instructor to find out whether they are done.

It is a reading aid and nothing else: no request is made, nothing is stored on
the server, and the step is validated exactly as before (checkpoint, quiz…).
A list with any ordinary item is left untouched, so prose that happens to start
with brackets is never captured.

The ready line's glyph comes from CSS (workshop.css), like every state glyph:
see DESIGN.md, « Self-check lists ».
"""
import re

from flask_babel import gettext as _

_LIST = re.compile(r"<ul>\s*(.*?)\s*</ul>", re.S)
_ITEM = re.compile(r"<li>\s*(?:<p>)?\s*\[([ xX])\]\s+(.*?)\s*(?:</p>)?\s*</li>", re.S)
_ANY_ITEM = re.compile(r"<li\b", re.I)


def _convert(match):
    inner = match.group(1)
    items = _ITEM.findall(inner)
    if not items or len(items) != len(_ANY_ITEM.findall(inner)):
        return match.group(0)  # not every item is a task: an ordinary list
    rows = "".join(
        '<li class="ws-check-item"><label class="ws-check">'
        f'<input type="checkbox" class="ws-check-box"{" checked" if mark.lower() == "x" else ""}>'
        f'<span class="ws-check-text">{text}</span></label></li>'
        for mark, text in items)
    ready = _("Ready to submit this step")
    return ('<div class="ws-checklist" data-ws-checklist>'
            f'<ul class="ws-checklist-items">{rows}</ul>'
            f'<p class="ws-check-ready" role="status" hidden>{ready}</p>'
            '</div>')


def place_checklists(html):
    """Every task list in `html`, as a checklist. Anything else is unchanged."""
    text = str(html or "")
    if "[ ]" not in text and "[x]" not in text and "[X]" not in text:
        return text
    return _LIST.sub(_convert, text)
