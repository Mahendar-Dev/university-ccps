"""
STMS Resource Manager Simulator - Part 1: Contiguous Memory Allocation
Algorithms: First-Fit, Best-Fit, Worst-Fit.   All sizes in KB.
Edit HOLES / PROCESSES to use your own group data.
"""
import copy
from logger import LOG

# ---- Input data (change these to your group's own values) ----
# (hole_id, start_address_KB, size_KB)
HOLES = [
    ("H1", 10, 145), ("H2", 175, 105), ("H3", 330, 90), ("H4", 480, 175),
    ("H5", 695, 120), ("H6", 905, 275), ("H7", 1280, 300), ("H8", 1610, 390),
    ("H9", 2120, 220), ("H10", 2430, 290), ("H11", 2810, 310), ("H12", 3180, 335),
    ("H13", 3595, 155), ("H14", 3810, 25), ("H15", 3875, 335), ("H16", 4260, 75),
]

# (process_name, size_KB)
PROCESSES = [
    ("FrameGrabber", 290), ("PlateOCR", 40), ("EventWriter", 90),
    ("SirenAlert", 170), ("NightlyReport", 185), ("ClipCompressor", 285),
    ("BlacklistSync", 265), ("VehicleCounter", 125), ("NetUplink", 250),
    ("ClockSync", 155), ("LogRotator", 115), ("WatchdogSvc", 80),
    ("SettingsMgr", 40), ("FrameBuffer", 425), ("SpeedRadar", 20),
    ("SensorPoller", 230), ("UpdateAgent", 230),
]


def allocate(holes, processes, algo):
    holes = copy.deepcopy([list(h) for h in holes])  # [id, start, size]
    placements, waiting = [], []
    for name, size in processes:
        candidates = [h for h in holes if h[2] >= size]
        if not candidates:
            waiting.append((name, size))
            continue
        if algo == "First-Fit":
            h = candidates[0]
        elif algo == "Best-Fit":
            h = min(candidates, key=lambda x: x[2])
        else:  # Worst-Fit
            h = max(candidates, key=lambda x: x[2])
        placements.append((name, size, h[0], h[1]))
        h[1] += size
        h[2] -= size
    return placements, waiting, holes


def external_fragmentation(holes_left, waiting):
    """External fragmentation exists when the TOTAL free memory could fit a
    waiting process but no SINGLE hole can."""
    total_free = sum(h[2] for h in holes_left)
    largest = max((h[2] for h in holes_left), default=0)
    ext = any(total_free >= w[1] for w in waiting)
    return total_free, largest, ext


def run():
    LOG.say("=" * 70)
    LOG.say("PART 1: CONTIGUOUS MEMORY ALLOCATION")
    LOG.say("=" * 70)
    LOG.say(f"Holes: {len(HOLES)} | Total free: {sum(h[2] for h in HOLES)} KB")
    LOG.say(f"Processes: {len(PROCESSES)} | Total demand: {sum(p[1] for p in PROCESSES)} KB\n")
    results = {}
    for algo in ("First-Fit", "Best-Fit", "Worst-Fit"):
        placed, waiting, left = allocate(HOLES, PROCESSES, algo)
        free, largest, ext = external_fragmentation(left, waiting)
        results[algo] = dict(placed=len(placed), waiting=len(waiting), free=free,
                             largest=largest, ext_frag=ext)
        LOG.say("-" * 60)
        LOG.say(algo)
        LOG.say("-" * 60)
        for name, size, hid, addr in placed:
            LOG.say(f"  {name:<15}{size:>5} KB -> {hid:<4} @ {addr} KB")
        for name, size in waiting:
            LOG.say(f"  {name:<15}{size:>5} KB -> WAITING (no hole large enough)")
        LOG.say(f"  Allocated: {len(placed)} | Waiting: {len(waiting)}")
        LOG.say(f"  Remaining free: {free} KB | Largest hole: {largest} KB")
        LOG.say(f"  External fragmentation present: {'YES' if ext else 'NO'}\n")

    LOG.say("COMPARISON")
    LOG.say(f"{'Algorithm':<12}{'Placed':>8}{'Waiting':>9}{'Free KB':>9}{'Largest':>9}{'ExtFrag':>9}")
    for a, r in results.items():
        LOG.say(f"{a:<12}{r['placed']:>8}{r['waiting']:>9}{r['free']:>9}"
                f"{r['largest']:>9}{('Yes' if r['ext_frag'] else 'No'):>9}")
    # best = fewest waiting processes, then least leftover free memory scattered
    best = min(results, key=lambda a: (results[a]["waiting"], results[a]["free"]))
    LOG.say(f"\nBest algorithm for this data: {best} "
            f"(fewest waiting processes, least wasted free memory)\n")
    LOG.store("memory", {"results": results, "best": best})
    return results


if __name__ == "__main__":
    LOG.reset()
    run()
