"""
STMS Resource Manager Simulator - engine for the web app.
Takes the input data as a plain dict, runs all four simulations using the same
modules as the command-line version, and returns everything as JSON-friendly data.
"""
import datetime
import memory_alloc as M
import paging as P
import file_mgmt as F
import disk_sched as D

MEM_ALGOS = ("First-Fit", "Best-Fit", "Worst-Fit")
DISK_ALGOS = ("FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK")
OPS_ALLOWED = ("create", "append", "read", "delete")


def defaults():
    return {
        "holes": [list(h) for h in M.HOLES],
        "processes": [list(p) for p in M.PROCESSES],
        "process_name": P.PROCESS,
        "refs": list(P.REF_STRING),
        "disk_blocks": F.DISK_BLOCKS,
        "ops": [list(o) for o in F.OPS],
        "cylinders": D.CYLINDERS,
        "head": D.HEAD_START,
        "direction": D.DIRECTION,
        "requests": list(D.REQUESTS),
        "alert": D.ALERT_CYL,
    }


# ---------------------------------------------------------------- validation
def _int(v, label, errors, lo=None, hi=None):
    try:
        n = int(v)
    except (TypeError, ValueError):
        errors.append(f"{label}: '{v}' is not a whole number.")
        return None
    if lo is not None and n < lo:
        errors.append(f"{label}: {n} is too small (minimum {lo}).")
    if hi is not None and n > hi:
        errors.append(f"{label}: {n} is too large (maximum {hi}).")
    return n


def clean(inp):
    """Validate and normalise the input. Returns (data, errors)."""
    errors = []
    d = {}

    holes = []
    for i, h in enumerate(inp.get("holes", []), 1):
        if len(h) != 3:
            errors.append(f"Hole line {i}: use  id, start, size")
            continue
        start = _int(h[1], f"Hole {h[0]} start", errors, 0)
        size = _int(h[2], f"Hole {h[0]} size", errors, 1)
        holes.append((str(h[0]).strip(), start, size))
    ids = [h[0] for h in holes]
    if len(set(ids)) != len(ids):
        errors.append("Hole ids must be unique.")
    d["holes"] = holes

    procs = []
    for i, p in enumerate(inp.get("processes", []), 1):
        if len(p) != 2:
            errors.append(f"Process line {i}: use  name, size")
            continue
        procs.append((str(p[0]).strip(), _int(p[1], f"Process {p[0]} size", errors, 1)))
    d["processes"] = procs

    d["process_name"] = str(inp.get("process_name", "Process")).strip() or "Process"
    refs = [_int(r, "Reference", errors, 0) for r in inp.get("refs", [])]
    d["refs"] = refs

    d["disk_blocks"] = _int(inp.get("disk_blocks"), "Disk blocks", errors, 8, 512)
    ops = []
    for i, o in enumerate(inp.get("ops", []), 1):
        if len(o) != 3 or str(o[0]).lower() not in OPS_ALLOWED:
            errors.append(f"Operation {i}: use  create|append|read|delete  name  blocks")
            continue
        k = _int(o[2], f"Operation {i} blocks", errors, 0)
        op = str(o[0]).lower()
        if k is not None and op in ("create", "append") and k < 1:
            errors.append(f"Operation {i}: {op} needs at least 1 block.")
        ops.append((op, str(o[1]).strip(), k))
    d["ops"] = ops

    cyl = _int(inp.get("cylinders"), "Cylinders", errors, 10, 100000)
    head = _int(inp.get("head"), "Head position", errors, 0, (cyl or 1) - 1)
    d["cylinders"], d["head"] = cyl, head
    direction = str(inp.get("direction", "up")).lower()
    if direction not in ("up", "down"):
        errors.append("Direction must be up or down.")
    d["direction"] = direction
    reqs = [_int(r, "Request", errors, 0, (cyl or 1) - 1) for r in inp.get("requests", [])]
    d["requests"] = reqs
    d["alert"] = _int(inp.get("alert"), "Alert cylinder", errors, 0, (cyl or 1) - 1)
    if d["alert"] is not None and d["alert"] not in reqs:
        errors.append("The alert cylinder must also appear in the request list.")
    if len(set(reqs)) != len(reqs):
        errors.append("Request cylinders must be distinct (so the alert can be identified).")
    if not holes or not procs or not refs or not ops or not reqs:
        errors.append("Every input list needs at least one entry.")
    if any(x is None for x in [d["disk_blocks"], cyl, head, d["alert"]]) or None in refs or \
            None in reqs or any(None in (h[1], h[2]) for h in holes) or any(p[1] is None for p in procs):
        errors.append("Fix the numbers above and run again.")
    return d, errors


def task_warnings(d, mem_results):
    """Checks against the CCP statement (not errors - the simulation still runs)."""
    w = []
    if len(d["holes"]) < 15:
        w.append(f"Task asks for at least 15 holes (you have {len(d['holes'])}).")
    if len(d["processes"]) < 15:
        w.append(f"Task asks for at least 15 processes (you have {len(d['processes'])}).")
    if not any(r["waiting"] for r in mem_results.values()):
        w.append("No process is left waiting under any algorithm; the task wants at least one.")
    if len(d["refs"]) < 50:
        w.append(f"Task asks for at least 50 page references (you have {len(d['refs'])}).")
    if not 32 <= d["disk_blocks"] <= 64:
        w.append("Task asks for a disk of 32 to 64 blocks.")
    if len(d["ops"]) < 10:
        w.append(f"Task asks for at least 10 file operations (you have {len(d['ops'])}).")
    if not 200 <= d["cylinders"] <= 1000:
        w.append("Task asks for 200 to 1,000 cylinders.")
    if len(d["requests"]) < 30:
        w.append(f"Task asks for at least 30 disk requests (you have {len(d['requests'])}).")
    return w


# ---------------------------------------------------------------- simulations
def memory_results(holes, procs):
    out = {}
    for a in MEM_ALGOS:
        placed, waiting, left = M.allocate(holes, procs, a)
        free, largest, ext = M.external_fragmentation(left, waiting)
        by_hole = {h[0]: [] for h in holes}
        for name, size, hid, _addr in placed:
            by_hole[hid].append({"name": name, "size": size})
        left_map = {h[0]: h[2] for h in left}
        rows = [{"id": h[0], "start": h[1], "size": h[2],
                 "segments": by_hole[h[0]], "free": left_map[h[0]]} for h in holes]
        out[a] = {"rows": rows, "placed": len(placed),
                  "waiting": [{"name": n, "size": s} for n, s in waiting],
                  "free": free, "largest": largest, "ext_frag": ext}
    best = min(out, key=lambda a: (len(out[a]["waiting"]), out[a]["free"]))
    return {"algos": out, "best": best,
            "total_free": sum(h[2] for h in holes),
            "total_demand": sum(p[1] for p in procs)}


def _slots(trace, n):
    """Turn a replacement trace into fixed frame slots (like the textbook chart)."""
    slots, out = [None] * n, []
    for page, frames, fault in trace:
        if fault:
            if None in slots:
                slots[slots.index(None)] = page
            else:
                victim = next(x for x in slots if x not in frames)
                slots[slots.index(victim)] = page
        out.append({"page": page, "slots": list(slots), "fault": fault})
    return out


def paging_results(refs, process_name):
    frame_counts = list(P.FRAME_COUNTS)
    algos = {}
    for name, fn in P.ALGOS.items():
        algos[name] = {}
        for n in frame_counts:
            faults, trace = fn(refs, n)
            algos[name][str(n)] = {"faults": faults,
                                   "hit_ratio": (len(refs) - faults) / len(refs),
                                   "trace": _slots(trace, n)}
    classic = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    f3, f4 = P.fifo(classic, 3)[0], P.fifo(classic, 4)[0]
    monotone = {}
    for name in P.ALGOS:
        seq = [algos[name][str(n)]["faults"] for n in frame_counts]
        monotone[name] = {"faults": seq,
                          "increased": any(seq[i + 1] > seq[i] for i in range(len(seq) - 1))}
    best_per_n = {str(n): min(P.ALGOS, key=lambda a: algos[a][str(n)]["faults"]) for n in frame_counts}
    return {"process": process_name, "refs": refs, "frames": frame_counts,
            "page_kb": P.PAGE_SIZE_KB, "distinct": len(set(refs)),
            "algos": algos, "monotone": monotone, "best_per_n": best_per_n,
            "belady": {"string": classic, "f3": f3, "f4": f4}}


def _owners(disk):
    own = [None] * disk.n
    if disk.method == "Contiguous":
        for name, (start, length) in disk.dir.items():
            for b in range(start, start + length):
                own[b] = name
    else:
        for name, f in disk.dir.items():
            own[f["index"]] = "~" + name           # '~' marks an index block
            for b in f["data"]:
                own[b] = name
    return own


def files_results(nblocks, ops):
    out = {}
    for cls in (F.ContiguousDisk, F.IndexedDisk):
        disk = cls(nblocks)
        rows, snaps = [], [_owners(disk)]
        for i, (op, name, k) in enumerate(ops, 1):
            ok, msg = disk.execute(op, name, k)
            rows.append({"i": i, "op": op, "name": name, "k": k, "ok": ok,
                         "msg": msg, "free": disk.free_blocks()})
            snaps.append(_owners(disk))
        out[disk.method] = {
            "rows": rows, "snaps": snaps,
            "ok": sum(r["ok"] for r in rows), "failed": sum(not r["ok"] for r in rows),
            "free": disk.free_blocks(), "largest_run": disk.largest_run(),
            "meta": disk.meta_blocks(), "frag_failures": disk.frag_failures,
            "reads": disk.read_accesses, "bitvector": disk.bitvector(),
            "dir_table": disk.dir_table(),
        }
    return {"blocks": nblocks, "methods": out}


def disk_results(d):
    res = {a: D.evaluate(a, d["head"], d["requests"], d["direction"], d["cylinders"], d["alert"])
           for a in DISK_ALGOS}
    rec = D.rank(res)
    return {"cylinders": d["cylinders"], "head": d["head"], "direction": d["direction"],
            "requests": d["requests"], "alert": d["alert"], "algos": res,
            "recommended": rec, "w_move": D.W_MOVE, "w_alert": D.W_ALERT,
            "count_jump": D.COUNT_JUMP}


def build_log(mem, pag, fil, dsk):
    now = datetime.datetime.now().strftime("%H:%M:%S")
    lines = []

    def add(section, text, level="info"):
        lines.append({"time": now, "section": section, "text": text, "level": level})

    for a, r in mem["algos"].items():
        add("Memory", f"{a}: {r['placed']} placed, {len(r['waiting'])} waiting, "
                      f"{r['free']} KB free, largest hole {r['largest']} KB, "
                      f"external fragmentation {'yes' if r['ext_frag'] else 'no'}",
            "warn" if r["waiting"] else "ok")
    add("Memory", f"Best algorithm for this data: {mem['best']}", "ok")
    for a, per in pag["algos"].items():
        txt = ", ".join(f"{n} frames: {per[str(n)]['faults']} faults "
                        f"({per[str(n)]['hit_ratio'] * 100:.1f}% hits)" for n in pag["frames"])
        add("Paging", f"{a}: {txt}")
    for a, m in pag["monotone"].items():
        if m["increased"]:
            add("Paging", f"{a}: faults went UP with more frames (Belady's anomaly)", "warn")
    for method, r in fil["methods"].items():
        for row in r["rows"]:
            if not row["ok"]:
                add("Files", f"{method} op {row['i']} ({row['op']} {row['name']}) failed: {row['msg']}", "bad")
        add("Files", f"{method}: {r['ok']} ok, {r['failed']} failed, {r['free']} blocks free at the end",
            "warn" if r["failed"] else "ok")
    for a, r in dsk["algos"].items():
        add("Disk", f"{a}: head moved {r['movement']} cylinders, alert served as request "
                    f"#{r['alert_order']} after {r['alert_move']} cylinders")
    add("Disk", f"Recommended algorithm: {dsk['recommended']}", "ok")
    return lines


def run(inp):
    d, errors = clean(inp)
    if errors:
        return {"errors": errors}
    mem = memory_results(d["holes"], d["processes"])
    pag = paging_results(d["refs"], d["process_name"])
    fil = files_results(d["disk_blocks"], d["ops"])
    dsk = disk_results(d)
    return {"errors": [], "warnings": task_warnings(d, mem["algos"]),
            "memory": mem, "paging": pag, "files": fil, "disk": dsk,
            "log": build_log(mem, pag, fil, dsk)}
