"""Recorded chat-completion transport. Provider requests stay inside the fixture."""
import json
from pathlib import Path
from typing import Protocol

from .context import Call

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class CompletionPort(Protocol):
    def complete(self, *, messages: list[dict], tools: list[dict]) -> dict: ...


class Tape:
    def __init__(self, fixture="completion.json"):
        self.samples = json.loads((FIXTURES / fixture).read_text())

    def complete(self, *, messages, tools):
        key = "plan" if tools else "compose"
        return self.samples[key]


class Chat:
    def __init__(self, provider: CompletionPort):
        self.provider = provider

    def plan(self, prompt, tools):
        result = self.provider.complete(
            messages=[{"role": "user", "content": prompt}],
            tools=[{"type": "function", "function": {"name": name, "parameters": schema}}
                   for name, schema in tools.items()])
        selected = []
        for item in result.get("tool_calls", [])[:2]:
            function = item["function"]
            if function["name"] in tools:
                selected.append(Call(function["name"], json.loads(function["arguments"])))
        return selected

    def compose(self, prompt, context):
        result = self.provider.complete(
            messages=[
                {"role": "user", "content": prompt},
                {"role": "user", "content": "Mail context: " + json.dumps(context)}
            ], tools=[])
        return result.get("content", "")
