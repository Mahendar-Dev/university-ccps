"""
STMS Resource Manager Simulator - Part 3: File Management
Disk of N blocks, a directory table and a bit vector (0 = free, 1 = used).
The same operation sequence is run with CONTIGUOUS and INDEXED allocation.
Indexed files use one extra block as the index block.
"""
from logger import LOG

DISK_BLOCKS = 48

# Operation sequence on station files: (operation, file, blocks)
#   create -> new file of `blocks` data blocks
#   append -> add `blocks` more data blocks
#   read   -> read the whole file
#   delete -> remove the file
OPS = [
    ("create", "plate_db", 6),
    ("create", "event_log", 3),
    ("create", "clip_101", 6),
    ("create", "clip_102", 4),
    ("create", "clip_103", 6),
    ("create", "clip_104", 5),
    ("append", "clip_101", 4),
    ("delete", "clip_101", 0),
    ("read", "clip_104", 0),
    ("delete", "clip_103", 0),
    ("delete", "clip_102", 0),
    ("create", "clip_105", 10),
    ("create", "clip_106", 12),
    ("read", "plate_db", 0),
    ("delete", "clip_105", 0),
    ("create", "clip_107", 9),
    ("create", "clip_108", 12),
    ("delete", "clip_106", 0),
]


class Disk:
    method = ""

    def __init__(self, n):
        self.n = n
        self.bits = [0] * n
        self.dir = {}
        self.frag_failures = 0
        self.read_accesses = 0

    # ---- helpers ----
    def free_blocks(self):
        return self.bits.count(0)

    def free_runs(self):
        runs, start = [], None
        for i, b in enumerate(self.bits + [1]):
            if b == 0 and start is None:
                start = i
            elif b == 1 and start is not None:
                runs.append((start, i - start))
                start = None
        return runs

    def largest_run(self):
        return max((l for _, l in self.free_runs()), default=0)

    def bitvector(self):
        s = "".join(map(str, self.bits))
        return " ".join(s[i:i + 8] for i in range(0, len(s), 8))

    def execute(self, op, name, k):
        if op == "create":
            return self.create(name, k)
        if op == "append":
            return self.append(name, k) if name in self.dir else (False, "file not found")
        if op == "read":
            return self.read(name) if name in self.dir else (False, "file not found")
        if op == "delete":
            return self.delete(name) if name in self.dir else (False, "file not found")


class ContiguousDisk(Disk):
    method = "Contiguous"

    def create(self, name, size):
        if name in self.dir:
            return False, "file already exists"
        for start, length in self.free_runs():          # first-fit
            if length >= size:
                for b in range(start, start + size):
                    self.bits[b] = 1
                self.dir[name] = [start, size]
                return True, f"blocks {start}-{start + size - 1}"
        free = self.free_blocks()
        if free >= size:
            self.frag_failures += 1
            return False, (f"EXTERNAL FRAGMENTATION: {free} blocks free but largest "
                           f"contiguous run is {self.largest_run()} (need {size})")
        return False, f"DISK FULL: need {size}, only {free} free"

    def append(self, name, k):
        start, length = self.dir[name]
        end = start + length
        if end + k <= self.n and all(self.bits[b] == 0 for b in range(end, end + k)):
            for b in range(end, end + k):
                self.bits[b] = 1
            self.dir[name][1] += k
            return True, f"extended in place to blocks {start}-{end + k - 1}"
        if self.free_blocks() >= k:
            self.frag_failures += 1
        return False, (f"CANNOT EXTEND: blocks after {end - 1} are occupied/out of disk "
                       f"(file would need to be moved)")

    def read(self, name):
        start, length = self.dir[name]
        self.read_accesses += length
        return True, f"1 seek + {length} sequential block reads"

    def delete(self, name):
        start, length = self.dir.pop(name)
        for b in range(start, start + length):
            self.bits[b] = 0
        return True, f"freed {length} blocks"

    def meta_blocks(self):
        return 0

    def dir_table(self):
        return [f"{n:<14} start={s:<3} length={l}" for n, (s, l) in self.dir.items()]


class IndexedDisk(Disk):
    method = "Indexed"

    def _take(self, count):
        got = []
        for i, b in enumerate(self.bits):
            if b == 0:
                got.append(i)
                if len(got) == count:
                    break
        for b in got:
            self.bits[b] = 1
        return got

    def create(self, name, size):
        if name in self.dir:
            return False, "file already exists"
        need = size + 1                                  # +1 index block
        if self.free_blocks() < need:
            return False, (f"DISK FULL: need {size} data + 1 index = {need}, "
                           f"only {self.free_blocks()} free")
        blocks = self._take(need)
        self.dir[name] = {"index": blocks[0], "data": blocks[1:]}
        return True, f"index block {blocks[0]}, data blocks {blocks[1:]}"

    def append(self, name, k):
        if self.free_blocks() < k:
            return False, f"DISK FULL: need {k}, only {self.free_blocks()} free"
        blocks = self._take(k)
        self.dir[name]["data"].extend(blocks)
        return True, f"added blocks {blocks}"

    def read(self, name):
        n = len(self.dir[name]["data"])
        self.read_accesses += n + 1
        return True, f"1 index-block read + {n} data block reads (scattered)"

    def delete(self, name):
        f = self.dir.pop(name)
        for b in [f["index"]] + f["data"]:
            self.bits[b] = 0
        return True, f"freed {len(f['data'])} data + 1 index block"

    def meta_blocks(self):
        return len(self.dir)                             # one index block per file

    def dir_table(self):
        return [f"{n:<14} index={f['index']:<3} data={len(f['data'])} blocks {f['data']}"
                for n, f in self.dir.items()]


def run_sequence(disk):
    LOG.say("-" * 70)
    LOG.say(f"{disk.method.upper()} ALLOCATION  (disk = {disk.n} blocks)")
    LOG.say("-" * 70)
    LOG.say(f"{'#':>2}  {'Operation':<28}{'Result':<8}{'Free':>5}  Detail")
    ok = failed = 0
    failures = []
    for i, (op, name, k) in enumerate(OPS, 1):
        success, msg = disk.execute(op, name, k)
        label = f"{op} {name}" + (f" ({k})" if k else "")
        LOG.say(f"{i:>2}  {label:<28}{'OK' if success else 'FAIL':<8}{disk.free_blocks():>5}  {msg}")
        if success:
            ok += 1
        else:
            failed += 1
            failures.append((i, label, msg))
    LOG.say("\nBit vector after all operations (0=free, 1=used):")
    LOG.say("  " + disk.bitvector())
    LOG.say("Directory table:")
    for line in disk.dir_table():
        LOG.say("  " + line)
    LOG.say("")
    return dict(ok=ok, failed=failed, free=disk.free_blocks(),
                largest_run=disk.largest_run(), meta=disk.meta_blocks(),
                frag_failures=disk.frag_failures, reads=disk.read_accesses,
                failures=failures)


def run():
    LOG.say("=" * 70)
    LOG.say("PART 3: FILE MANAGEMENT")
    LOG.say("=" * 70)
    results = {}
    for cls in (ContiguousDisk, IndexedDisk):
        d = cls(DISK_BLOCKS)
        results[d.method] = run_sequence(d)

    c, ix = results["Contiguous"], results["Indexed"]
    LOG.say("COMPARISON")
    LOG.say(f"{'Metric':<40}{'Contiguous':>12}{'Indexed':>10}")
    rows = [
        ("Operations succeeded", c["ok"], ix["ok"]),
        ("Operations failed", c["failed"], ix["failed"]),
        ("Failures caused by fragmentation", c["frag_failures"], ix["frag_failures"]),
        ("Free blocks at end", c["free"], ix["free"]),
        ("Largest free contiguous run at end", c["largest_run"], ix["largest_run"]),
        ("Metadata (index) blocks used", c["meta"], ix["meta"]),
        ("Block accesses for all reads", c["reads"], ix["reads"]),
    ]
    for label, a, b in rows:
        LOG.say(f"{label:<40}{a:>12}{b:>10}")
    LOG.say("\nObservations:")
    LOG.say("  * Contiguous: fast sequential reads (one seek) but suffers external")
    LOG.say("    fragmentation and cannot grow a file when the next block is taken.")
    LOG.say("  * Indexed: no external fragmentation and files can grow anywhere, but")
    LOG.say("    every file costs one extra index block and reads need an extra access.")
    LOG.say("")
    LOG.store("files", results)
    return results


if __name__ == "__main__":
    LOG.reset()
    run()
