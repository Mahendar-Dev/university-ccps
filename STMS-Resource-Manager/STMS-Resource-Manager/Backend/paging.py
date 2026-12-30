"""
STMS Resource Manager Simulator - Part 2: Paging and Page Replacement
Pure demand paging, page size 4 KB, all frames empty at the start.
Algorithms: FIFO, LRU, Optimal.  Frames tested: 3, 4, 5.
"""
import sys
from logger import LOG

PAGE_SIZE_KB = 4
PROCESS = "FrameGrabber"
FRAME_COUNTS = (3, 4, 5)

# Reference string for the camera-capture process FrameGrabber (page numbers 0-13).
# Justification (phases of the process):
#   0,1,2   : start-up code, camera-driver and configuration pages (touched at start)
#   3-7     : the capture loop (3,4 = ring frame buffer, 5,6 = capture/ISP code,
#             7 = timestamp code). It repeats for every batch of frames, so these
#             pages show strong LOCALITY and are reused many times.
#   8,9,10  : video-compression code, touched in bursts after each batch of frames
#   11,12   : network-upload buffers, touched in bursts when a clip is sent
#   13, 1   : event-log / shutdown pages, touched briefly now and then
REF_STRING = [
    0, 1, 2, 0, 1, 4, 3, 5, 6, 7, 6, 6, 4, 3, 6, 4,
    3, 7, 5, 7, 3, 3, 6, 10, 9, 9, 10, 10, 9, 4, 5, 7,
    3, 6, 6, 7, 5, 7, 11, 12, 12, 11, 12, 4, 7, 3, 6, 5,
    4, 4, 6, 7, 4, 13, 1, 1, 1, 7, 3, 5, 6, 4, 6, 4,
    5, 5, 9, 9, 10, 9, 8, 11, 12, 12, 11, 6, 5, 3, 7, 4,
    3, 7, 4, 13, 1, 13,
]


def fifo(refs, n):
    frames, faults, trace = [], 0, []
    for p in refs:
        hit = p in frames
        if not hit:
            faults += 1
            if len(frames) == n:
                frames.pop(0)
            frames.append(p)
        trace.append((p, list(frames), not hit))
    return faults, trace


def lru(refs, n):
    frames, faults, trace = [], 0, []   # frames[0] = least recently used
    for p in refs:
        hit = p in frames
        if hit:
            frames.remove(p)
        else:
            faults += 1
            if len(frames) == n:
                frames.pop(0)
        frames.append(p)
        trace.append((p, list(frames), not hit))
    return faults, trace


def optimal(refs, n):
    frames, faults, trace = [], 0, []
    for i, p in enumerate(refs):
        hit = p in frames
        if not hit:
            faults += 1
            if len(frames) < n:
                frames.append(p)
            else:
                def next_use(q):
                    try:
                        return refs.index(q, i + 1)
                    except ValueError:
                        return float("inf")
                victim = max(frames, key=next_use)
                frames[frames.index(victim)] = p
        trace.append((p, list(frames), not hit))
    return faults, trace


ALGOS = {"FIFO": fifo, "LRU": lru, "Optimal": optimal}


def print_trace(name, refs, n):
    faults, trace = ALGOS[name](refs, n)
    LOG.say(f"\nTrace: {name}, {n} frames")
    LOG.say(f"  {'Ref':>3}  {'Frames':<18} Result")
    for p, fr, fault in trace:
        LOG.say(f"  {p:>3}  {str(fr):<18} {'FAULT' if fault else 'hit'}")
    LOG.say(f"  Total faults = {faults}")


def run(show_trace=False):
    refs = REF_STRING
    LOG.say("=" * 70)
    LOG.say("PART 2: PAGING AND PAGE REPLACEMENT")
    LOG.say("=" * 70)
    distinct = len(set(refs))
    LOG.say(f"Process: {PROCESS} | page size {PAGE_SIZE_KB} KB | "
            f"{distinct} distinct pages ({distinct * PAGE_SIZE_KB} KB) | "
            f"{len(refs)} references")
    LOG.say("Reference string: " + " ".join(map(str, refs)))
    LOG.say(f"Pure demand paging: minimum (compulsory) faults = {distinct}\n")

    results = {a: {} for a in ALGOS}
    for a, fn in ALGOS.items():
        for n in FRAME_COUNTS:
            faults, _ = fn(refs, n)
            results[a][n] = (faults, (len(refs) - faults) / len(refs))

    LOG.say(f"{'Algorithm':<10}" + "".join(f"{str(n)+' frames':>18}" for n in FRAME_COUNTS))
    LOG.say(f"{'':<10}" + "".join(f"{'faults  hit-ratio':>18}" for _ in FRAME_COUNTS))
    for a in ALGOS:
        cells = "".join(f"{results[a][n][0]:>8}   {results[a][n][1]*100:6.2f}%" for n in FRAME_COUNTS)
        LOG.say(f"{a:<10}{cells}")

    LOG.say("\nDo more frames always mean fewer faults?")
    for a in ALGOS:
        seq = [results[a][n][0] for n in FRAME_COUNTS]
        increased = any(seq[i + 1] > seq[i] for i in range(len(seq) - 1))
        LOG.say(f"  {a:<8} faults {' -> '.join(map(str, seq))}  : "
                + ("INCREASED with more frames (Belady's anomaly)" if increased
                   else "never increased"))
    LOG.say("  Note: LRU and Optimal are 'stack algorithms', so they can never show")
    LOG.say("  Belady's anomaly. FIFO can, depending on the reference string.")

    # Belady demonstration on the classic textbook string
    classic = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    f3, _ = fifo(classic, 3)
    f4, _ = fifo(classic, 4)
    LOG.say(f"\n  Belady demo (classic string {' '.join(map(str, classic))}):")
    LOG.say(f"  FIFO with 3 frames = {f3} faults, with 4 frames = {f4} faults "
            f"-> {'more frames gave MORE faults' if f4 > f3 else 'no anomaly'}")

    best_per_n = {n: min(ALGOS, key=lambda a: results[a][n][0]) for n in FRAME_COUNTS}
    LOG.say("\n  Fewest faults per frame count: "
            + ", ".join(f"{n} frames: {best_per_n[n]}" for n in FRAME_COUNTS))
    LOG.say("  Optimal is a theoretical lower bound (needs future knowledge);")
    LOG.say("  LRU is the best practical choice for this looping process.\n")

    if show_trace:
        for a in ALGOS:
            print_trace(a, refs, 3)

    LOG.store("paging", {"process": PROCESS, "refs": len(refs),
                         "frames": FRAME_COUNTS, "results": results})
    return results


if __name__ == "__main__":
    LOG.reset()
    run(show_trace="--trace" in sys.argv)
