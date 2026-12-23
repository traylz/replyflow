import json
import unittest

from app.assistant import TOOLS
from app.model import Chat, Tape


class Capture(Tape):
    def __init__(self):
        super().__init__()
        self.requests = []

    def complete(self, *, messages, tools):
        self.requests.append((messages, tools))
        return super().complete(messages=messages, tools=tools)


class ModelContractTest(unittest.TestCase):
    def test_planning_and_composition_are_separate(self):
        tape = Capture()
        chat = Chat(tape)
        plan = chat.plan("Thursday?", TOOLS)
        self.assertEqual(plan[0].name, "conversation")
        self.assertEqual(plan[0].arguments["thread"], "design-week")
        context = [{"subject": "Workshop", "body": "Thursday works."}]
        self.assertIn("Casey", chat.compose("Thursday?", context))
        self.assertEqual(len(tape.requests), 2)
        self.assertIn(json.dumps(context), tape.requests[1][0][1]["content"])
        self.assertEqual(tape.requests[1][1], [])

    def test_unknown_capability_is_ignored(self):
        tape = Tape()
        tape.samples["plan"]["tool_calls"][0]["function"]["name"] = "archive"
        self.assertEqual(Chat(tape).plan("Thursday?", TOOLS), [])
