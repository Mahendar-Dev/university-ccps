"""
STMS Resource Manager Simulator - Part 4: Disk Scheduling
Algorithms: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK (all six are implemented).
Edit the constants below to use your own group data.
"""
from logger import LOG

CYLINDERS = 1000            # cylinders 0 .. 999
HEAD_START = 439
DIRECTION = "down"           # "up" = towards higher cylinders, "down" = towards 0
COUNT_JUMP = True          # C-SCAN / C-LOOK: count the return jump as head movement

# 32 requests (cylinders). The urgent alert request is ALERT_CYL (also in the list).
ALERT_CYL = 323
REQUESTS = [
    173, 12, 870, 679, 624, 865, 967, 468, 574, 961,
    935, 762, 414, 977, 557, 554, 323, 840, 973, 511,
    946, 884, 195, 243, 471, 89, 601, 217, 34, 867,
    209, 358,
]

# Recommendation score = W_MOVE * (movement / best movement)
#                      + W_ALERT * (alert wait / best alert wait)   -> lower is better
W_MOVE, W_ALERT = 0.5, 0.5


def build_path(algo, head, reqs, direction, cyl):
    """Return list of (cylinder, is_request, is_jump). The head visits them in order."""
    last = cyl - 1
    reqs = list(reqs)
    path = [(head, False, False)]

    def svc(c):
        return (c, True, False)

    if algo == "FCFS":
        path += [svc(r) for r in reqs]

    elif algo == "SSTF":
        pending, pos = reqs[:], head
        while pending:
            nxt = min(pending, key=lambda r: abs(r - pos))
            pending.remove(nxt)
            path.append(svc(nxt))
            pos = nxt

    else:
        up = sorted(r for r in reqs if r >= head)
        down = sorted((r for r in reqs if r < head), reverse=True)
        if direction == "down":
            up_first = False
        else:
            up_first = True

        if algo == "SCAN":
            if up_first:
                path += [svc(r) for r in up] + [(last, False, False)] + [svc(r) for r in down]
            else:
                path += [svc(r) for r in down] + [(0, False, False)] + [svc(r) for r in sorted(up)]
        elif algo == "LOOK":
            if up_first:
                path += [svc(r) for r in up] + [svc(r) for r in down]
            else:
                path += [svc(r) for r in down] + [svc(r) for r in sorted(up)]
        elif algo == "C-SCAN":
            if up_first:
                wrap = sorted(down[::-1])                   # lowest first
                path += [svc(r) for r in up] + [(last, False, False), (0, False, True)]
                path += [svc(r) for r in wrap]
            else:
                wrap = sorted(up, reverse=True)             # highest first
                path += [svc(r) for r in down] + [(0, False, False), (last, False, True)]
                path += [svc(r) for r in wrap]
        elif algo == "C-LOOK":
            if up_first:
                wrap = sorted(down[::-1])
                path += [svc(r) for r in up]
                if wrap:
                    path += [(wrap[0], True, True)] + [svc(r) for r in wrap[1:]]
            else:
                wrap = sorted(up, reverse=True)
                path += [svc(r) for r in down]
                if wrap:
                    path += [(wrap[0], True, True)] + [svc(r) for r in wrap[1:]]
    return path


def evaluate(algo, head=None, reqs=None, direction=None, cyl=None, alert=None):
    """Simulate one algorithm. Any argument left as None uses the constants above."""
    head = HEAD_START if head is None else head
    reqs = REQUESTS if reqs is None else reqs
    direction = DIRECTION if direction is None else direction
    cyl = CYLINDERS if cyl is None else cyl
    alert = ALERT_CYL if alert is None else alert
    path = build_path(algo, head, reqs, direction, cyl)
    total, order, alert_move, alert_order = 0, 0, None, None
    steps = [dict(cyl=path[0][0], req=False, jump=False, cum=0)]
    for i in range(1, len(path)):
        c, is_req, is_jump = path[i]
        step = abs(c - path[i - 1][0])
        if not (is_jump and not COUNT_JUMP):
            total += step
        if is_req:
            order += 1
            if c == alert:
                alert_move, alert_order = total, order
        steps.append(dict(cyl=c, req=is_req, jump=is_jump, cum=total))
    return dict(movement=total, alert_move=alert_move, alert_order=alert_order,
                path=[p[0] for p in path], steps=steps)


def rank(results):
    """Add a 'score' to every result and return the recommended algorithm.
    score = W_MOVE*(movement/best) + W_ALERT*(alert wait/best); lower is better."""
    best_move = min(r["movement"] for r in results.values())
    best_alert = min(r["alert_move"] for r in results.values())
    for r in results.values():
        r["score"] = (W_MOVE * r["movement"] / best_move
                      + W_ALERT * r["alert_move"] / best_alert)
    # Tie-break: SSTF can starve far requests, so prefer any other algorithm on equal score
    return min(results, key=lambda a: (round(results[a]["score"], 6), a == "SSTF"))


def run(show_paths=False):
    LOG.say("=" * 70)
    LOG.say("PART 4: DISK SCHEDULING")
    LOG.say("=" * 70)
    LOG.say(f"Cylinders: 0-{CYLINDERS - 1} | initial head: {HEAD_START} | direction: {DIRECTION}")
    LOG.say(f"Queue ({len(REQUESTS)} requests): {REQUESTS}")
    LOG.say(f"URGENT ALERT request at cylinder {ALERT_CYL}")
    LOG.say(f"Return jump counted as head movement: {COUNT_JUMP}\n")

    results = {a: evaluate(a) for a in ("FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK")}

    LOG.say(f"{'Algorithm':<9}{'Total movement':>16}{'Alert served as #':>19}{'Movement before alert':>23}")
    for a, r in results.items():
        LOG.say(f"{a:<9}{r['movement']:>16}{r['alert_order']:>16}/{len(REQUESTS)}{r['alert_move']:>20}")

    rec = rank(results)

    LOG.say(f"\nScore = {W_MOVE}*(movement/best) + {W_ALERT}*(alert wait/best)  [lower is better]")
    for a, r in sorted(results.items(), key=lambda kv: kv[1]["score"]):
        LOG.say(f"  {a:<8} {r['score']:.3f}")
    LOG.say(f"\nRECOMMENDED: {rec}")
    LOG.say(f"  Total head movement {results[rec]['movement']} cylinders, alert request "
            f"served as request #{results[rec]['alert_order']} of {len(REQUESTS)} after "
            f"{results[rec]['alert_move']} cylinders of movement.")
    if results[rec]["alert_order"] > len(REQUESTS) // 2:
        LOG.say("  Warning: even the best algorithm serves the alert late. A real station could")
        LOG.say("  add a priority rule (serve ALERT requests first) on top of the chosen algorithm.")
    LOG.say("  Notes: SSTF can starve far-away requests; SCAN/C-SCAN always travel to the")
    LOG.say("  disk end; LOOK/C-LOOK only go as far as the last request (less movement).\n")

    if show_paths:
        for a, r in results.items():
            LOG.say(f"{a} path: {r['path']}")
        LOG.say("")

    LOG.store("disk", {"alert_cyl": ALERT_CYL, "recommended": rec,
                       "results": {a: dict(movement=r["movement"], alert_move=r["alert_move"],
                                           alert_order=r["alert_order"])
                                   for a, r in results.items()}})
    return results


if __name__ == "__main__":
    import sys
    LOG.reset()
    run(show_paths="--paths" in sys.argv)
