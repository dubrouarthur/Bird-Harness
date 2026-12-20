"""Count typed integer offsets on public file reads without exporting any paths."""

from random20 import sequence100 as seq, phases100 as p
import concurrent.futures as cf
import csv, sys, json, collections, hashlib, time

expected = {(r["harness"], r["slot"], r["attempt"]): r["sha256"] for r in p.read()}


def read(row):
    r = row[0]
    key = (r["harness"], str(seq.TASKS[r["task"]]), str(r["attempt"]))
    for attempt in range(3):
        try:
            body = seq.ap.fetch(r)
            break
        except (ValueError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if hashlib.sha256(body).hexdigest() != expected[key]:
        raise ValueError("trajectory changed")
    out = collections.Counter()
    for step in json.loads(body)["steps"]:
        for call in step.get("tool_calls") or []:
            name = call.get("function_name", "").lower()
            if name not in ("read", "read_file", "readfile", "file_read"):
                continue
            args = call.get("arguments") or {}
            if not isinstance(args, dict):
                continue
            out["reads"] += 1
            for attr in ("offset", "limit"):
                val = args.get(attr)
                if type(val) == int:
                    out[attr] += 1
                    if val == 0:
                        out[attr + "_zero"] += 1
    return list(key) + [out[k] for k in ("reads", "offset", "offset_zero", "limit")]


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(4) as pool:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(
            ["harness", "slot", "attempt", "reads", "offset", "offset_zero", "limit"]
        )
        inputs = [
            v
            for v in seq.sources()
            if v[0]["harness"] in ["qwen-code", "deepseek-harness", "claude-code"]
        ]
        if len(inputs) != 99:
            raise ValueError("incomplete panel")
        for row in pool.map(read, inputs):
            writer.writerow(row)
