import json
import os
import sys
import threading
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runner_backends import create_runner  # noqa: E402


class _Flaky(BaseHTTPRequestHandler):
    codes: list = []
    bodies: list = []

    def do_POST(self):
        self.bodies.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        code = self.codes.pop(0) if self.codes else 200
        self.send_response(code)
        self.end_headers()
        if code == 200:
            self.wfile.write(json.dumps({"choices": [{"message": {"content": "hi"}}]}).encode())

    def log_message(self, *a):
        pass


class OpenAIBackendTest(unittest.TestCase):
    def setUp(self):
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), _Flaky)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        _Flaky.codes, _Flaky.bodies = [], []
        env = {"OPENAI_BASE_URL": f"http://127.0.0.1:{self.srv.server_port}/v1",
               "ZEN_REMOTE_EXTRA_BODY": '{"chat_template_kwargs": {"enable_thinking": false}}'}
        with mock.patch.dict(os.environ, env):
            self.runner = create_runner("", "openai")
        self.runner.backoff = 0

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_extra_body_and_retry(self):
        _Flaky.codes = [429, 503]
        texts, _ = self.runner.generate_batch_text(["x"])
        self.assertEqual(texts, ["hi"])
        self.assertEqual(len(_Flaky.bodies), 3)
        self.assertFalse(_Flaky.bodies[0]["chat_template_kwargs"]["enable_thinking"])

    def test_client_error_is_not_retried(self):
        _Flaky.codes = [401]
        with self.assertRaises(urllib.error.HTTPError):
            self.runner.generate_batch_text(["x"])
        self.assertEqual(len(_Flaky.bodies), 1)

    def test_rpm_pacing_waits_for_the_window(self):
        clock = [0.0]
        with mock.patch("runner_backends.time.monotonic", lambda: clock[0]), \
             mock.patch("runner_backends.time.sleep", lambda s: clock.__setitem__(0, clock[0] + s)):
            self.runner.rpm = 2
            for _ in range(3):
                self.runner._pace()
        self.assertGreaterEqual(clock[0], 60)


if __name__ == "__main__":
    unittest.main()
