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

What an item may hold:

- Only its first line is the label. Whatever follows in the item (a second
  paragraph, a code block, a sub-list) is placed after the label, not inside
  it: a click there selects text, it does not tick the box.
- A task list nested in a task item gives boxes that count in the same
  checklist, with the one ready line of the outer list. A task list nested in
  an ordinary list is a checklist of its own.

The ready line's glyph comes from CSS (workshop.css), like every state glyph:
see DESIGN.md, « Self-check lists ».
"""
import re

from flask_babel import gettext as _

_UL = re.compile(r"<(/?)ul\b[^>]*>", re.I)
_NEST = re.compile(r"<(/?)(?:ul|ol|li)\b[^>]*>", re.I)
_TASK = re.compile(r"(<p>)?\s*\[([ xX])\]\s+")
# Where a tight item's first line ends: cmark writes the next block right after it.
_BLOCK = re.compile(r"<(?:ul|ol|pre|blockquote|p|table|div|h[1-6]|hr)\b", re.I)


def _items(inner):
    """The contents of each direct `<li>` of a list, or None when the list is
    not made of items only (unbalanced author HTML, text between items)."""
    items, depth, start, last = [], 0, None, 0
    for tag in _NEST.finditer(inner):
        if tag.group(1):
            depth -= 1
            if depth < 0:
                return None
            if depth == 0:
                if start is None:
                    return None
                items.append(inner[start:tag.start()])
                start, last = None, tag.end()
        else:
            if depth == 0:
                if not tag.group(0).lower().startswith("<li") or inner[last:tag.start()].strip():
                    return None
                start = tag.end()
            depth += 1
    if depth or inner[last:].strip():
        return None
    return items


def _task(item):
    """(ticked, label, rest) of a task item, or None for an ordinary one."""
    item = item.strip()
    mark = _TASK.match(item)
    if mark is None:
        return None
    text = item[mark.end():]
    if mark.group(1):  # a loose item: the label is its first paragraph
        label, closed, rest = text.partition("</p>")
        if not closed:
            return None
    else:
        block = _BLOCK.search(text)
        label, rest = (text[:block.start()], text[block.start():]) if block else (text, "")
    return mark.group(2).lower() == "x", label.strip(), rest.strip()


def _rows(tasks):
    rows = []
    for ticked, label, rest in tasks:
        # Task lists inside a task item are rows of the same checklist.
        more = f'<div class="ws-check-more">{_lists(rest, nested=True)}</div>' if rest else ""
        rows.append(
            '<li class="ws-check-item"><label class="ws-check">'
            f'<input type="checkbox" class="ws-check-box"{" checked" if ticked else ""}>'
            f'<span class="ws-check-text">{label}</span></label>{more}</li>')
    return f'<ul class="ws-checklist-items">{"".join(rows)}</ul>'


def _lists(html, nested=False):
    """`html` with every outermost `<ul>` looked at, and the task lists converted."""
    out, pos, depth, opened = [], 0, 0, None
    for tag in _UL.finditer(html):
        if not tag.group(1):
            if depth == 0:
                opened = tag
            depth += 1
            continue
        if depth == 0:
            continue  # a stray </ul>: the author's, left as written
        depth -= 1
        if depth:
            continue
        inner = html[opened.end():tag.start()]
        items = _items(inner)
        tasks = [_task(item) for item in items] if items else []
        out.append(html[pos:opened.start()])
        if tasks and all(tasks):
            if nested:
                out.append(_rows(tasks))
            else:
                ready = _("Ready to submit this step")
                out.append('<div class="ws-checklist" data-ws-checklist>'
                           + _rows(tasks)
                           + f'<p class="ws-check-ready" role="status" hidden>{ready}</p>'
                           '</div>')
        else:
            # Not every item is a task: an ordinary list. A task list further
            # down in it is still a checklist, of its own.
            out.append(opened.group(0) + _lists(inner) + tag.group(0))
        pos = tag.end()
    out.append(html[pos:])
    return "".join(out)


def place_checklists(html):
    """Every task list in `html`, as a checklist. Anything else is unchanged."""
    text = str(html or "")
    if "[ ]" not in text and "[x]" not in text and "[X]" not in text:
        return text
    return _lists(text)
