"""Exercise the log-only guard without an X server or a trading account."""
import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path

report_missing_dialogs = runpy.run_path(str(Path(__file__).with_name("input-guard.py")))[
    "report_missing_dialogs"
]


def warnings(*scans):
    output = io.StringIO()
    with redirect_stdout(output):
        report_missing_dialogs(scans)
    return output.getvalue().splitlines()


class DialogGuardTest(unittest.TestCase):
    def test_brief_redraw_or_different_process_does_not_alert(self):
        self.assertEqual(warnings("20:aa", "", "20:aa", "21:aa", ""), [])

    def test_each_persistent_dialog_warns_once_until_restored(self):
        lines = warnings("20:aa", "20:aa 20:bb", "20:bb 20:aa", "20:bb", "20:aa", "20:aa")
        self.assertEqual(len(lines), 3)
        for line, hwnd in zip(lines, ("aa", "bb", "aa")):
            self.assertIn(f"pid=20 hwnd=0x{hwnd}", line)

    def test_unexpected_output_interrupts_confirmation_and_stays_private(self):
        lines = warnings("20:aa", "unexpected output", "20:aa", "", "20:bb", "20:bb")
        self.assertEqual(len(lines), 1)
        self.assertIn("hwnd=0xbb", lines[0])
        self.assertNotIn("unexpected", lines[0])
