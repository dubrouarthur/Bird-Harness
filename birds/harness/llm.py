from __future__ import annotations

import re


class EndpointError(Exception):
    paused = False
    unsent = False
    retry_after = None

    def __init__(
        self,
        kind: str,
        message: str,
        status: int | None = None,
        context: int | None = None,
        input_tokens: int | None = None,
    ):
        super().__init__(message)
        self.kind, self.status = (kind, status)
        self.context, self.input_tokens = (context, input_tokens)


_CTX = re.compile(
    'maximum context length is (\\d+)|available context size \\((\\d+) tokens\\)|\\"n_ctx\\": ?(\\d+)', re.I
)
_INPUT = re.compile(
    '(\\d+) input tokens|(\\d+) in the messages|prompt contains at least (\\d+)|request \\((\\d+) tokens\\) exceeds|\\"n_prompt_tokens\\": ?(\\d+)',
    re.I,
)


def context_numbers(detail: str) -> tuple[int | None, int | None]:
    c, i = (_CTX.search(detail or ""), _INPUT.search(detail or ""))
    ctx = next((int(g) for g in c.groups() if g), None) if c else None
    inp = next((int(g) for g in i.groups() if g), None) if i else None
    return (ctx, inp)
