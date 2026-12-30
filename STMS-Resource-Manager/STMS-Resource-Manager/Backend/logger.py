"""
STMS Resource Manager Simulator - Part 5: Monitoring and Logging
A tiny logger shared by all modules. Everything printed with LOG.say() is also
written to logs/stms_run.log, and each module stores its key numbers in
LOG.summary so that print_summary() can show one combined report at the end.
"""
import os
import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, "logs", "stms_run.log")


class Logger:
    def __init__(self, path=LOG_PATH):
        self.path = path
        self.summary = {}
        os.makedirs(os.path.dirname(self.path), exist_ok=True)

    def reset(self):
        """Start a fresh log file and clear the summary."""
        self.summary = {}
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(f"STMS Resource Manager Simulator - run at "
                    f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n\n")

    def say(self, text=""):
        print(text)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def store(self, section, data):
        self.summary[section] = data

    # ------------------------------------------------------------------
    def print_summary(self):
        s = self.summary
        say = self.say
        say("\n" + "#" * 70)
        say("#  STMS MONITORING SUMMARY")
        say("#" * 70)

        if "memory" in s:
            say("\n[1] Memory allocation / fragmentation")
            say(f"    {'Algorithm':<12}{'Placed':>7}{'Waiting':>9}{'Free KB':>9}{'ExtFrag':>9}")
            for a, r in s["memory"]["results"].items():
                say(f"    {a:<12}{r['placed']:>7}{r['waiting']:>9}{r['free']:>9}"
                    f"{('Yes' if r['ext_frag'] else 'No'):>9}")
            say(f"    Best algorithm: {s['memory']['best']}")

        if "paging" in s:
            say("\n[2] Page faults (hit ratio %) - process "
                f"{s['paging']['process']}, {s['paging']['refs']} references")
            frames = s["paging"]["frames"]
            say("    " + f"{'Algorithm':<10}" + "".join(f"{str(f)+' frames':>16}" for f in frames))
            for a, row in s["paging"]["results"].items():
                cells = "".join(f"{row[f][0]:>7} ({row[f][1]*100:5.1f}%)" for f in frames)
                say(f"    {a:<10}{cells}")

        if "files" in s:
            say("\n[3] File operations / free blocks")
            say(f"    {'Method':<12}{'OK':>4}{'Failed':>8}{'FreeBlk':>9}{'LargestRun':>12}{'MetaBlk':>9}")
            for m, r in s["files"].items():
                say(f"    {m:<12}{r['ok']:>4}{r['failed']:>8}{r['free']:>9}"
                    f"{r['largest_run']:>12}{r['meta']:>9}")

        if "disk" in s:
            say("\n[4] Disk scheduling / head movement "
                f"(alert at cylinder {s['disk']['alert_cyl']})")
            say(f"    {'Algorithm':<9}{'Movement':>10}{'Alert served #':>16}{'Alert wait(cyl)':>17}")
            for a, r in s["disk"]["results"].items():
                say(f"    {a:<9}{r['movement']:>10}{r['alert_order']:>16}{r['alert_move']:>17}")
            say(f"    Recommended: {s['disk']['recommended']}")

        say("\nFull log saved to: " + os.path.relpath(self.path, BASE_DIR))
        say("#" * 70)


LOG = Logger()
