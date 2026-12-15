"""The prompt ledger: per send, how many prompt tokens the server took, how many it reused from its KV cache, how
many it processed again, and which spine events since the previous send changed the context (the cause)."""
from agentkern.store_db import append_event, connect

# spine events that change the assembled context between two sends
CAUSE_TYPES = ("compaction", "context_evict", "context_restore", "fold_undone", "context_delete", "context_scrub",
               "skill_end", "replay_baseline")


def record_prompt(session_id, total, cache):
    """Store one send's prompt counts as a prompt_processed event. Returns its seq, or None for no usable count."""
    try:
        total, cache = int(total or 0), int(cache or 0)
    except (TypeError, ValueError):
        return None
    if total <= 0:
        return None
    c = connect()
    try:
        eid, seq = append_event(c, "session", "prompt_processed", session_id)
        c.execute("INSERT INTO prompt_ledger(event_id, total, cache, processed) VALUES (?, ?, ?, ?)",
                  (eid, total, cache, max(total - cache, 0)))
        c.commit()
        return seq
    finally:
        c.close()


def prompt_ledger(session_id, limit=None):
    """The session's sends in seq order: {'seq', 'total', 'cache', 'processed', 'causes'}, causes being the
    CAUSE_TYPES events since the previous send, oldest first. limit keeps the newest rows."""
    c = connect()
    try:
        rows = c.execute(
            "SELECT e.seq, p.total, p.cache, p.processed FROM prompt_ledger p JOIN events e ON e.id = p.event_id "
            "WHERE e.session_id = ? ORDER BY e.seq", (session_id,)).fetchall()
        marks = ",".join("?" * len(CAUSE_TYPES))
        events = c.execute(
            "SELECT seq, type FROM events WHERE session_id = ? AND type IN (%s) ORDER BY seq" % marks,
            (session_id,) + CAUSE_TYPES).fetchall()
    finally:
        c.close()
    out, prev, k = [], -1, 0
    for seq, total, cache, processed in rows:
        causes = []
        while k < len(events) and events[k][0] < seq:
            if events[k][0] > prev:
                causes.append(events[k][1])
            k += 1
        out.append({"seq": seq, "total": total, "cache": cache, "processed": processed, "causes": causes})
        prev = seq
    return out[-limit:] if limit else out
