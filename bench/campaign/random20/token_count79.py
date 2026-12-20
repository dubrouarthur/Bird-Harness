"""Offline Qwen4-35B-A3B-FP8 tokenizer-compat, not a server cost estimator."""

import hashlib
import json
import os
from pathlib import Path

BASE = Path(os.environ["BIRD_TOKENIZER_DIR"])
os.environ.update(TOKENIZERS_PARALLELISM="false", HF_HUB_OFFLINE="1")

from jinja2 import nodes
from jinja2.ext import Extension
from jinja2.sandbox import ImmutableSandboxedEnvironment
from tokenizers import Tokenizer


class GenerationMask(Extension):
    # This tokenizer-only replay needs the rendered text and not a training mask.
    tags = frozenset({"generation"})

    def parse(self, parser):
        line = next(parser.stream).lineno
        body = parser.parse_statements(["name:endgeneration"], drop_needle=True)
        return nodes.CallBlock(self.call_method("_render"), [], [], body).set_lineno(
            line
        )

    def _render(self, caller):
        return caller()


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def reject(message):
    raise ValueError("Invalid compatibility template input")


def build(base):
    data = (base / "tokenizer.json").read_bytes()
    pointer = f"version https://git-lfs.github.com/spec/v1\noid sha256:{hashlib.sha256(data).hexdigest()}\nsize {len(data)}\n"
    assert git_blob(pointer.encode()) == "8821d31d718833ee360d57813b5663bf3b73a2f5"
    tmpl = base / "chat_template.jinja"
    assert git_blob(tmpl.read_bytes()) == "b197b4ac286fe3d94b5958305738eb4467f7fd0c"
    env = ImmutableSandboxedEnvironment(
        trim_blocks=True,
        lstrip_blocks=True,
        extensions=["jinja2.ext.loopcontrols", GenerationMask],
    )
    env.filters["tojson"] = lambda v, **kw: json.dumps(v, ensure_ascii=False, **kw)
    env.globals["raise_exception"] = reject
    template = env.from_string(tmpl.read_text())
    backend = Tokenizer.from_file(str(base / "tokenizer.json"))
    backend.no_truncation()
    backend.no_padding()

    def count(payload):
        messages = json.loads(json.dumps(payload["messages"]))
        for m in messages:
            for c in m.get("tool_calls", []):
                fn = c["function"]
                if isinstance(fn["arguments"], str):
                    fn["arguments"] = json.loads(fn["arguments"])
        prompt = template.render(
            messages=messages,
            tools=payload.get("tools") or [],
            reasoning_effort="high",
            add_generation_prompt=True,
        )
        return len(backend.encode(prompt, add_special_tokens=False).ids)

    return count


count = build(BASE)
