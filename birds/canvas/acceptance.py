from __future__ import annotations

import re

MIN, MAX = (3, 5)
STEPS = 8
_KEY = re.compile(
    "[A-Za-z0-9]|F[0-9]{1,2}|Arrow(?:Up|Down|Left|Right)|Enter|Space|Escape|Tab|Backspace|Delete|Home|End|PageUp|PageDown|Shift|Control|Alt|Key[A-Z]|Digit[0-9]|[-+=,./;'\\[\\]]"
)
_PAGE = re.compile("[A-Za-z0-9_][A-Za-z0-9_./-]{0,79}\\.html?")


def clean(raw) -> list[dict]:
    out: list[dict] = []
    for c in raw if isinstance(raw, list) else []:
        if not isinstance(c, dict):
            continue
        steps = []
        for st in c.get("steps") if isinstance(c.get("steps"), list) else []:
            if not isinstance(st, dict):
                continue
            do = st.get("do")
            if do == "press":
                key = "Space" if st.get("key") in (" ", "Spacebar") else st.get("key")
                if isinstance(key, str) and len(key) == 1:
                    key = key.lower() if key.isalpha() else key
                times = st.get("times", 1)
                times = times if isinstance(times, int) and (not isinstance(times, bool)) else 1
                if isinstance(key, str) and _KEY.fullmatch(key):
                    steps.append({"do": "press", "key": key, "times": max(1, min(20, times))})
            elif do == "wait":
                ms = st.get("ms", 300)
                ms = ms if isinstance(ms, int) and (not isinstance(ms, bool)) else 300
                steps.append({"do": "wait", "ms": max(0, min(1500, ms))})
            elif do == "click" and str(st.get("target") or "").strip():
                steps.append({"do": "click", "target": str(st["target"])[:120]})
            elif do == "type":
                steps.append(
                    {
                        "do": "type",
                        "target": str(st.get("target") or "")[:120],
                        "text": str(st.get("text") or "")[:200],
                        "enter": st.get("enter") is True,
                    }
                )
        ex = c.get("expect") if isinstance(c.get("expect"), dict) else {}
        expect = {k: str(ex[k])[:120] for k in ("text", "gone") if isinstance(ex.get(k), str) and ex[k].strip()}
        if ex.get("changed") is True:
            expect["changed"] = True
        if isinstance(ex.get("moving"), bool):
            expect["moving"] = ex["moving"]
        if not steps[:STEPS] or not expect:
            continue
        page = str(c.get("page") or "").strip().removeprefix("./")
        page = page if _PAGE.fullmatch(page) and ".." not in page else ""
        out.append(
            {
                "name": " ".join(str(c.get("name") or "").split())[:80] or f"check {len(out) + 1}",
                "steps": steps[:STEPS],
                "expect": expect,
                **({"page": page} if page else {}),
                **({"at": "phone"} if c.get("at") == "phone" else {}),
            }
        )
        if len(out) > MAX:
            break
    return out
