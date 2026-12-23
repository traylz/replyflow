import os
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.settings import load_settings


class SettingsTest(unittest.TestCase):
    def test_environment_values_are_typed(self):
        env = {"REPLYFLOW_AUTOMATIC_REPLIES": "false", "REPLYFLOW_MAX_REVIEW_DAYS": "3"}
        with patch.dict(os.environ, env, clear=True):
            settings = load_settings()
        self.assertIs(settings["automatic_replies"], False)
        self.assertEqual(settings["max_review_days"], 3)
        self.assertTrue(settings["member_import"])

    def test_local_override_does_not_leak_between_runs(self):
        with patch.dict(os.environ, {"REPLYFLOW_LOG_LEVEL": "INFO"}, clear=True):
            self.assertEqual(load_settings({"log_level": "WARNING"})["log_level"], "WARNING")
            self.assertEqual(load_settings()["log_level"], "INFO")

    def test_invalid_options_fail_at_startup(self):
        for values in [{"max_review_days": 0}, {"member_import": "maybe"}, {"unknown": True}]:
            with self.subTest(values=values), self.assertRaises(ValidationError):
                load_settings(values)
