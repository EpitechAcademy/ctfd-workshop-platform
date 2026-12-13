"""How far a participant got, counted once for everybody who asks.

Three places need the same two numbers — the workshop page renders "8 / 15",
the admin Answers table shows a column of them, and the Jump outbox reports
them so a talent's progress matches the screen they are looking at (PLAN.md
§31). They
used to be three implementations of one rule: `page.py` wrote the predicate
once and the sum four times, and `answers.py` carried its own copy against
`Challenges` rows instead of step dicts. A fourth copy, in a background
drainer nobody watches, is how "Jump says 7, the page says 8" happens.

The rule itself, in one line: a step counts unless it is a pure note or the
content marked it optional. Both exclusions are deliberate and neither is a
property of the challenge alone —

  `info`     a closing note is text, not work. `rating` is NOT excluded: the
             workshop rating is the last step and it counts, so the bar reads
             14/15 until it is given.
  optional   bonus work, listed in the `workshop_optional` config by the sync.
             Without it a subject with bonus steps can never read 100%, and
             100% is what gets the end-of-workshop feedback in.

The outbox reports a third number, the points: what Jump grants as XP, one for
one (PLAN.md §57). It does not follow the counted population, on purpose. An
optional step is left out of the ratio so the bar can reach 100%, but CTFd pays
its value, and the points are what CTFd pays. A note is worth 0 by
construction, so leaving it in changes nothing. Only the hidden rows are out:
they belong to a content this instance no longer serves.

The outbox also reports the parts (PLAN.md §74, `parts_for_user`): every step
of every part, so Jump can show a free part as challenges lit one by one rather
than as a ratio that says nothing true about it.

This module imports nothing from `page.py` — the dependency runs the other
way, so the page, the admin report and the drainer can all reach it without a
cycle and without a view being imported for its arithmetic.
"""
import json

from CTFd.models import Challenges
from CTFd.utils import get_config
from CTFd.utils.challenges import get_solve_ids_for_user_id

from .links import documents
from .stepkeys import step_keys

# A pure note is text rather than work: it stays out of the progress counters
# and never becomes the current step. `rating` is NOT in here on purpose — see
# the module docstring.
NON_TASK_KINDS = ("info",)


def ordered_challenges():
    """Board order = the reading order the sync wrote into `position`."""
    return (
        Challenges.query.filter(Challenges.state != "hidden")
        .order_by(Challenges.position.is_(None), Challenges.position, Challenges.id)
        .all()
    )


def id_set(config_key):
    """A set of challenge ids the sync wrote to a config, or empty."""
    raw = get_config(config_key)
    if not raw:
        return set()
    try:
        return set(json.loads(raw))
    except (TypeError, ValueError):
        return set()


def optional_ids():
    """Steps that are bonus work: they count towards nothing."""
    return id_set("workshop_optional")


def free_ids():
    """Steps belonging to a `topology: free` chapter — a menu, not a chain.

    Membership comes from the sync rather than being inferred from the graph:
    sharing a prerequisite does not mean two steps are alternatives (every
    hostless quiz shares the intro gate with the first exercise), and guessing
    it wrong costs the page its "you are here" marker.
    """
    return id_set("workshop_free")


def is_note(challenge):
    """A pure note: text rather than work, never solved, counted nowhere.

    A non-quiz challenge has no `quiz_type` at all, hence the defensive
    getattr.
    """
    return getattr(challenge, "quiz_type", None) in NON_TASK_KINDS


def counts(challenge, optional):
    """Does this step count towards progress?

    `optional` is passed in rather than read here so a caller iterating over a
    board reads the config once instead of once per step.
    """
    return not is_note(challenge) and challenge.id not in optional


def count_steps(steps):
    """`(solved, total)` over a list of rendered step dicts.

    The page counts within whatever it is showing — one document reads "3 / 10"
    on its own rather than as a slice of the subject — so it cannot go through
    `progress_for_user`, which is instance-wide. What it must not do is spell
    the ratio out by hand: both halves have to count the same population or the
    outro pushes it to "15 / 14", which is exactly what happened once.
    """
    counted = [s for s in steps if s["counts"]]
    return sum(1 for s in counted if s["solved"]), len(counted)


def counted_ids(challenges=None, optional=None):
    """The ids of every step that counts, on this instance."""
    if challenges is None:
        challenges = ordered_challenges()
    if optional is None:
        optional = optional_ids()
    return {c.id for c in challenges if counts(c, optional)}


def progress_for_user(user_id):
    """`(solved, total)` over the counted population, for one participant.

    Deliberately built on `get_solve_ids_for_user_id`, the same memoized
    reader the page uses, so the two can never disagree about which solves
    exist. Its 60 s memoization is cleared by `clear_challenges()` on every
    solve (CTFd/api/v1/challenges.py:884), which is why this must be called
    *after* a solve request has finished rather than inside the solve hook.
    """
    counted = counted_ids()
    solved = set(get_solve_ids_for_user_id(user_id))
    return len(solved & counted), len(counted)


def points_for_user(user_id):
    """The points CTFd paid one participant on the content served now.

    Every visible step they solved, at its `value`, optional ones included
    (module docstring). Hint costs are not taken off: CTFd records them as
    awards with no challenge, so they cannot be told apart by content, and
    they are spent on the scoreboard, not on Jump (PLAN.md §57). Same
    memoized reader as `progress_for_user`, so the two describe the same
    solves.
    """
    solved = set(get_solve_ids_for_user_id(user_id))
    return sum(c.value or 0 for c in ordered_challenges() if c.id in solved)


def parts_for_user(user_id):
    """Every part of the content served now, every step in it, and which of
    them one participant solved. None when the sync recorded no parts.

    A part is a document of the subject: one card on the workshop index, one
    page, and what Jump calls a part (« le bootstrap », « le projet »). Its
    topology is `free` when it holds a step of a free chapter. The linter
    holds a document to one topology (ws_parser `_lint_topologies`), so that
    means its exercises are the free ones, and the set read here is the
    sync's own record (`workshop_free`), already on every instance.

    Each step says what Jump needs to draw it, and nothing it would have to
    reinterpret:

      key       `<subject>:<step>`, the sync's name for it (stepkeys.py). The
                same on every instance serving the content; an id is not.
      title     what the participant reads on the page.
      solved    from the same memoized reader as the counters.
      optional  bonus work: listed, outside every counter, paid in `points`.
      free      one of the challenges of a free chapter. A free part also
                lists the steps that are not challenges, with `free: false`:
                its closing step, its quizzes, and the subject's introduction
                when the sync folded it into this part (PLAN.md §74.2).

    A pure note is left out: it is reading, never solved, counted nowhere.
    So is a hidden row: it belongs to a content this instance no longer
    serves. A step on no part page (the introduction the index shows above
    its cards) is in no part, so `progress_for_user` may count a step that no
    part lists.
    """
    docs = documents()
    if not docs:
        return None
    challenges = ordered_challenges()
    optional, free = optional_ids(), free_ids()
    solved = set(get_solve_ids_for_user_id(user_id))
    listed = {cid for doc in docs for cid in doc["challenge_ids"]}
    keys = step_keys(c.id for c in challenges if c.id in listed)
    parts = []
    for doc in docs:
        members = set(doc["challenge_ids"])
        steps = [{"key": keys[c.id], "title": c.name, "solved": c.id in solved,
                  "optional": c.id in optional, "free": c.id in free}
                 for c in challenges if c.id in members and not is_note(c)]
        parts.append({
            "slug": doc["slug"],
            "title": doc.get("title") or doc["slug"],
            "topology": "free" if any(s["free"] for s in steps) else "linear",
            "steps": steps,
        })
    return parts
