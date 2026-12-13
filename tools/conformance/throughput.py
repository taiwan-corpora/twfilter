# /// script
# requires-python = ">=3.14"
# ///

import json
import sys
import time
from itertools import islice

import twfilter

path = sys.argv[1]
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 100_000
with open(path, encoding="utf-8") as source:
    texts = [json.loads(line)["text"] for line in islice(source, limit)]
policy = twfilter.Policy.corpus()
for text in texts[:1000]:
    twfilter.examine(text, policy=policy)
started = time.perf_counter()
kept = sum(twfilter.examine(text, policy=policy).ok for text in texts)
elapsed = time.perf_counter() - started
print(
    json.dumps(
        {
            "python": sys.version.split()[0],
            "sentences": len(texts),
            "kept": kept,
            "seconds": round(elapsed, 3),
            "per_second": round(len(texts) / elapsed),
        }
    )
)
