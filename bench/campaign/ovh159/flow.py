"""One fixed symbol per dispatched action, grouped by provider response.

Embedded in the host, after the agent returns, outside its deadline. This
never exports model text, tool arguments, file names, test names or outputs.
Uppercase means a revision changed, not that a task was solved.
"""


def projection159(record):
    n = record.get("requests")
    if type(n) is not int or not 1 <= n <= 2048 or record.get("dropped") != 0:
        return ""
    groups = []
    for row in record["events"]:
        event = row["event"]
        if event == "request":
            groups.append("")
        if not groups or row["request"] != len(groups):
            return ""
        if event in ("request", "recovery", "graph"):
            continue
        if event in ("refused", "rejected"):
            symbol = "d" if event == "refused" else "b"
        elif event == "action":
            tool, outcome = row["tool"], row["outcome"]
            if outcome in ("denied", "tool_error"):
                symbol = "f"
            elif tool == "project_run":
                symbol = {"exit_zero": "x", "nonzero": "e", "timeout": "t"}.get(outcome, "u")
            else:
                symbol = {"project_read": "r", "project_output": "p", "project_write": "w",
                          "project_edit": "a", "project_commit": "c"}.get(tool, "o")
            if row["revision"] == "changed":
                symbol = symbol.upper()
        else:
            return ""
        groups[-1] += symbol
    sequence = ".".join(group or "-" for group in groups)
    return sequence if len(groups) == n and len(sequence) <= 3000 else ""
