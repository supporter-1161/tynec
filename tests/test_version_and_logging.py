import logging
import re
import tempfile
import unittest
from pathlib import Path

from app.application import TynecApp
from core.utils import get_logger, setup_logging


class VersionAndLoggingTests(unittest.TestCase):
    def test_application_has_versioned_title(self):
        self.assertRegex(TynecApp.TITLE, r"^Tynec — SSH Tunnel Manager v\d+\.\d+\.\d+$")

    def test_setup_logging_writes_timestamped_file(self):
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "tynec.log"
            setup_logging(str(log_path))
            logger = get_logger("test")
            logger.info("test file event")
            for handler in logging.getLogger("tynec").handlers:
                handler.flush()

            content = log_path.read_text(encoding="utf-8")
            self.assertIn("test file event", content)
            self.assertRegex(content, r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")

    def test_activity_log_has_timestamp_and_no_periodic_refresh_message(self):
        app = TynecApp()
        rendered = app._format_activity_message("Старт приложения", now=(12, 34, 56))
        self.assertEqual(rendered, "[12:34:56] Старт приложения")
        self.assertFalse(app.PERIODIC_REFRESH_MESSAGE)


if __name__ == "__main__":
    unittest.main()
