"""Offline regression tests for the loopback Ollama client."""

from contextlib import redirect_stderr, redirect_stdout
from functools import partial
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from ollama_local import suggest  # noqa: E402
import review  # noqa: E402


MODEL = "qwen-local:latest"
QUESTION = "Where should this note go?"
PACKET = {
    "version": 1,
    "mode": "triage",
    "sources": [
        {
            "path": "Inbox/capture.md",
            "sha256": "example-hash",
            "text": "A bounded excerpt from the selected note.",
        }
    ],
}
KINDS = ("route", "action", "question")
BASES = ("source", "suggestion")
MODEL_REPLY = {
    "done": True,
    "message": {
        "role": "assistant",
        "content": '{"version":1,"proposals":[]}',
    },
}


class FakeOllamaHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        self.server.requests.append(("GET", self.path, None))
        if self.path != "/api/tags":
            self.send_error(404)
            return
        self.send_json(self.server.tags_reply)

    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(size)
        try:
            payload = json.loads(raw)
        except (ValueError, UnicodeError):
            payload = None
        self.server.requests.append(("POST", self.path, payload))
        if self.path != "/api/chat":
            self.send_error(404)
            return
        if self.server.chat_reply is None:
            self.send_error(500)
            return
        self.send_json(self.server.chat_reply)

    def send_json(self, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class LocalClientTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), FakeOllamaHandler)
        self.server.tags_reply = {"models": [{"name": MODEL, "model": MODEL}]}
        self.server.chat_reply = MODEL_REPLY
        self.server.requests = []
        self.thread = Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)
        self.port = self.server.server_address[1]

    def close_server(self):
        self.server.shutdown()
        self.thread.join(timeout=2)
        self.server.server_close()

    def suggest(self, model=MODEL):
        return suggest(model, PACKET, QUESTION, KINDS, BASES, port=self.port)

    def test_success_sends_only_packet_to_loopback_with_schema(self):
        result = self.suggest()

        self.assertEqual(result, MODEL_REPLY["message"]["content"])
        self.assertEqual(
            [(method, path) for method, path, _ in self.server.requests],
            [("GET", "/api/tags"), ("POST", "/api/chat")],
        )
        request = self.server.requests[1][2]
        self.assertEqual(request["model"], MODEL)
        self.assertIs(request["stream"], False)
        self.assertEqual(request["options"]["temperature"], 0)
        schema = request["format"]
        self.assertEqual(schema["type"], "object")
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["required"], ["version", "proposals"])
        proposal_schema = schema["properties"]["proposals"]["items"]
        self.assertEqual(proposal_schema["properties"]["kind"]["enum"], list(KINDS))
        self.assertEqual(proposal_schema["properties"]["basis"]["enum"], list(BASES))
        user_message = request["messages"][1]
        self.assertEqual(user_message["role"], "user")
        self.assertEqual(
            json.loads(user_message["content"]),
            {"question": QUESTION, "packet": PACKET},
        )
        self.assertNotIn("other", user_message["content"])

    def test_unlisted_model_stops_before_chat(self):
        self.server.tags_reply = {"models": [{"name": "some-other-model"}]}

        with self.assertRaisesRegex(ValueError, "not listed locally"):
            self.suggest()

        self.assertEqual(
            [(method, path) for method, path, _ in self.server.requests],
            [("GET", "/api/tags")],
        )

    def test_remote_model_entry_is_rejected_before_chat(self):
        self.server.tags_reply = {
            "models": [{"name": MODEL, "model": MODEL, "remote_model": True}]
        }

        with self.assertRaisesRegex(ValueError, "not listed locally"):
            self.suggest()

        self.assertEqual(
            [(method, path) for method, path, _ in self.server.requests],
            [("GET", "/api/tags")],
        )

    def test_malformed_chat_envelope_is_rejected(self):
        self.server.chat_reply = {"message": {"content": "{}"}, "done": False}

        with self.assertRaisesRegex(ValueError, "incomplete or missing"):
            self.suggest()

        self.assertEqual(
            [(method, path) for method, path, _ in self.server.requests],
            [("GET", "/api/tags"), ("POST", "/api/chat")],
        )

    def test_cli_draft_validates_actual_quotes_without_writing_reviews(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            notes = root / "vault"
            notes.mkdir()
            source = notes / "capture.md"
            source.write_text("Evidence for a trial result.\n", encoding="utf-8")
            packet_path = root / "packet.json"
            packet_path.write_text(json.dumps(review.packet(notes, "triage", [source.name])))
            args = [
                "review.py", "--vault", str(notes), "suggest-local",
                "--model", MODEL, "--packet", str(packet_path),
            ]
            for evidence in ("Evidence for a trial result.", "Unsupported quotation."):
                with self.subTest(evidence=evidence):
                    proposal = {
                        "version": 1,
                        "proposals": [{
                            "id": "P1", "kind": "question", "basis": "suggestion", "text": "Review trial scope.",
                            "evidence": [{"source": source.name, "quote": evidence}],
                        }],
                    }
                    self.server.chat_reply = {"done": True, "message": {"content": json.dumps(proposal)}}
                    stdout, stderr = StringIO(), StringIO()
                    with patch.object(sys, "argv", args), patch.object(review, "suggest", partial(suggest, port=self.port)):
                        with redirect_stdout(stdout), redirect_stderr(stderr):
                            if evidence.startswith("Unsupported"):
                                with self.assertRaises(SystemExit) as caught:
                                    review.main()
                                self.assertEqual(caught.exception.code, 1)
                                self.assertIn("outside its stated source", stderr.getvalue())
                                self.assertEqual(stdout.getvalue(), "")
                            else:
                                review.main()
                                self.assertEqual(json.loads(stdout.getvalue()), proposal)
                    self.assertFalse((notes / "Reviews").exists())
                    self.assertEqual(source.read_text(), "Evidence for a trial result.\n")


if __name__ == "__main__":
    unittest.main()
