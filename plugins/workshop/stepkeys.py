"""Which step a challenge is, in words that outlive the instance.

A challenge id is this instance's: the same step of the same content has
another id on the next session's instance, and a new one if the content is
synced onto a fresh database. The sync names each step for good instead, with
two admin-only topics on its challenge (PLAN.md §66):

    ws:<subject>:<step>      the step, the key the sync upserts on
    ws-content:<content>     the content it was last synced under

Feedback counts are filed under the first (choices.py), and Jump learns every
step of a part by it (jumpqueue.py). One reader, so the two cannot name a step
differently.

A challenge made by hand carries neither topic. It is named `#<id>`: true on
this instance, and never confused with a synced step, whose key has no `#`.
"""
from CTFd.models import ChallengeTopics, Topics, db

STEP_TOPIC = "ws:"
CONTENT_TOPIC = "ws-content:"


def topics(challenge_ids):
    """challenge id -> the values of its topics, in one query."""
    ids = list(challenge_ids)
    out = {cid: [] for cid in ids}
    if not ids:
        return out
    rows = (db.session.query(ChallengeTopics.challenge_id, Topics.value)
            .join(Topics, ChallengeTopics.topic_id == Topics.id)
            .filter(ChallengeTopics.challenge_id.in_(ids)).all())
    for cid, value in rows:
        out[cid].append(value)
    return out


def step_key(challenge_id, values):
    """The step a challenge is, from the values of its topics."""
    return next((v[len(STEP_TOPIC):] for v in values if v.startswith(STEP_TOPIC)),
                "#%d" % challenge_id)


def content_of(values):
    """The content the step was last synced under, or None."""
    return next((v[len(CONTENT_TOPIC):] for v in values
                 if v.startswith(CONTENT_TOPIC)), None)


def step_keys(challenge_ids):
    """challenge id -> its step key, for many challenges in one query."""
    return {cid: step_key(cid, values) for cid, values in topics(challenge_ids).items()}


def keyed_steps():
    """step key -> challenge id, for every synced step. The inverse, for a
    report that starts from the keys it filed (feedback.py)."""
    rows = (db.session.query(Topics.value, ChallengeTopics.challenge_id)
            .join(ChallengeTopics, ChallengeTopics.topic_id == Topics.id)
            .filter(Topics.value.like(STEP_TOPIC + "%")).all())
    return {value[len(STEP_TOPIC):]: cid for value, cid in rows}
