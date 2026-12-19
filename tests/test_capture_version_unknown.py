"""A missing server version is disclosed without refusing the capture (#190)."""

import io
import json
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from test_capture_seed_no_dir import ACCOUNT_ID

from tools import capture


class UnknownVersionTest(unittest.TestCase):
    def test_capture_writes_unknown_and_warns_once(self) -> None:
        def fetch(url: str, cap: int) -> bytes:
            if "/accounts/" in url:
                return json.dumps({"account_id": ACCOUNT_ID, "last_modified_ledger": 1}).encode()
            return json.dumps({"network_passphrase": capture.PASSPHRASES["public"]}).encode()

        stderr = io.StringIO()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(capture, "fetch", fetch),
            redirect_stderr(stderr),
        ):
            directory = capture.capture(
                "sample", ACCOUNT_ID, "a scenario", "public", Path(tmp), False
            )
            sidecar = tomllib.loads((directory / "fixture.toml").read_text())
            self.assertEqual(sidecar["horizon_version"], "unknown")
        self.assertEqual(
            stderr.getvalue(),
            "capture warning: server reports no coreversion or horizon_version; "
            "recording horizon_version='unknown'\n",
        )
