#!/usr/bin/env python3
"""
STMS Resource Manager Simulator (Smart Traffic Monitoring Station)
Operating Systems - Complex Computing Problem

Usage:
    python3 main.py            interactive menu
    python3 main.py --all      run everything + monitoring summary (no menu)
    python3 main.py --all --trace   also print the page-replacement traces
"""
import sys
import memory_alloc
import paging
import file_mgmt
import disk_sched
from logger import LOG

MENU = """
==================== STMS RESOURCE MANAGER SIMULATOR ====================
  1. Contiguous memory allocation (First/Best/Worst-Fit)
  2. Paging and page replacement (FIFO / LRU / Optimal)
  3. File management (contiguous vs indexed allocation)
  4. Disk scheduling (FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK)
  5. Monitoring summary (shows results of the parts already run)
  6. Run everything + summary
  0. Exit
==========================================================================
"""


def run_all(trace=False):
    memory_alloc.run()
    paging.run(show_trace=trace)
    file_mgmt.run()
    disk_sched.run()
    LOG.print_summary()


def menu():
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        if choice == "1":
            memory_alloc.run()
        elif choice == "2":
            paging.run(show_trace=input("Show step-by-step trace? (y/n): ").lower() == "y")
        elif choice == "3":
            file_mgmt.run()
        elif choice == "4":
            disk_sched.run(show_paths=input("Show head paths? (y/n): ").lower() == "y")
        elif choice == "5":
            if LOG.summary:
                LOG.print_summary()
            else:
                print("Nothing to summarise yet - run options 1-4 first.")
        elif choice == "6":
            run_all()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Invalid choice, try again.")


if __name__ == "__main__":
    LOG.reset()
    if "--all" in sys.argv:
        run_all(trace="--trace" in sys.argv)
    else:
        menu()
