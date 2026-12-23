"""Run every test here, spread over the processor cores; the speed test runs alone at the end. Run: python3 evals/explain/run_tests.py"""
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALONE = "test_hook_time_in_a_big_project"


def names(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from names(test)
        else:
            yield test.id()


def run(tests):
    return subprocess.run([sys.executable, "-B", "-m", "unittest", *tests], cwd=HERE, capture_output=True, text=True)


sys.dont_write_bytecode = True
found = list(names(unittest.defaultTestLoader.discover(str(HERE))))
together, alone = [t for t in found if ALONE not in t], [t for t in found if ALONE in t]
workers = max(2, (os.cpu_count() or 2) // 2)
with ThreadPoolExecutor(workers) as pool:
    results = list(pool.map(run, [together[i::workers * 2] for i in range(workers * 2)]))
results.append(run(alone))
bad = [r for r in results if r.returncode]
print("\n".join(r.stderr for r in bad) + f"{len(found)} tests: " + (f"{len(bad)} groups FAILED" if bad else "all OK"))
sys.exit(bool(bad))
