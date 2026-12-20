"""Synthetic provider diagnostics, no repository or task data. Never print model content."""
import os, json, urllib.request, urllib.error


def run():
    token = os.environ["HF_TOKEN"]
    cases = [
        ("counter", "A test increments a single counter initialized to 0 once for each integer i between 1 and 200 inclusive if exactly one of i%4==0, i%6==0, i%15==0 holds. Return only the final integer.", 55),
        ("queue", "A queue initialized to [4,2,7,9,1,6] repeats 11 times: pop front x, then pop front y, then append (2*x+y)%17 and then (x+3*y)%17. Return only the final front integer.", 16),
        ("scan", "How many strings over ABC of length 9 contain exactly three As, no adjacent As, and have a B anywhere after the final A? Return only the integer.", 836),
    ]
    for repeat in range(2):
        for j, (name, question, target) in enumerate(cases):
            for effort in (("low", "high") if (repeat+j)%2==0 else ("high", "low")):
                payload = dict(model="Qwen/Qwen4-35B-A3B:pearl-research",
                               messages=[dict(role="user", content=question)],
                               max_tokens=4096, reasoning_effort=effort)
                req = urllib.request.Request("https://router.huggingface.co/v1/chat/completions",
                    data=json.dumps(payload).encode(),
                    headers={"Authorization":"Bearer "+token, "Content-Type":"application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=160) as stream:
                        res = json.load(stream)
                except urllib.error.HTTPError as e:
                    print("provider status", e.code, flush=True)
                    continue
                if res.get("model", "").lower() != "qwen/qwen4-35b-a3b":
                    raise RuntimeError("model mismatch")
                c = res["choices"][0]
                u = res["usage"]
                text = (c["message"].get("content") or "").strip()
                print("route", json.dumps(dict(
                    name=name, repeat=repeat, effort=effort, correct=text==str(target),
                    output=u["completion_tokens"], reasoning_tokens=(u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                    cost=u.get("cost"), stop=c["finish_reason"]=="stop")), flush=True)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] != ["--run"]:
        raise SystemExit("Pass --run to make 12 paid inference requests.")
    run()
