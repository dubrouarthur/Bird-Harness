"""An external, single-tool prompt contract for Bird's terminal loop.

Only the trusted test host supplies the prompt, tool description and completion
marker. No upstream module is imported. Commands still use the same executor.
"""
import json
from dataclasses import dataclass

from birds.harness import guard
from birds.harness.terminal_diagnostics import failures


@dataclass(frozen=True)
class ShellFormat:
    system: str
    schema: dict
    submit: str
    mini_reference: bool = False

    def __post_init__(self):
        if not (type(self.mini_reference) is bool and isinstance(self.system, str) and self.system.strip()
                and isinstance(self.schema, dict) and self.schema.get("type") == "function"
                and isinstance(self.schema.get("function"), dict)
                and self.schema["function"].get("name") == "bash"
                and isinstance(self.submit, str) and self.submit.startswith("echo ")
                and len(self.submit) <= 128 and self.submit[5:].isidentifier() and self.submit.isascii()):
            raise ValueError("Invalid single-tool format")

    def closed(self, command, receipt):
        return (command == self.submit and receipt["output"].strip() == command[5:]
                and receipt["returncode"] == 0 and not receipt.get("timed_out")
                and not receipt.get("capture_incomplete") and not receipt.get("exception_info"))

    @staticmethod
    def render(receipt):
        text = guard.defang(guard.redact(receipt["output"]))
        data = {"returncode": receipt["returncode"]}
        limit = 5000
        if len(text) >= 2 * limit:
            data.update(output_head=text[:limit], output_tail=text[-limit:],
                        elided_chars=len(text) - 2 * limit, warning="Output too long.")
            if receipt["returncode"] != 0:
                lines = failures(text[limit:-limit])
                if lines:
                    data["diagnostics"] = lines
        else:
            data["output"] = text
        if receipt.get("capture_incomplete"):
            data["capture_incomplete"] = True
        body = json.dumps(data, indent=2)
        detail = receipt.get("exception_info")
        if receipt.get("timed_out"):
            detail = "Timeout"
        if detail:
            body = body[:-2] + ', "exception_info": ' + json.dumps(guard.redact(str(detail))) + "\n}"
        return body.translate({ord(c): f"\\u{ord(c):04x}" for c in "<>&'"})
