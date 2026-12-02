import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
SOURCES = [
    "Inbox/Raw capture.md",
    "Projects/Handoff validation.md",
    "Knowledge/Normalize status before aggregation.md",
]


class ReviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.vault = self.root / "vault"
        shutil.copytree(REPO / "demo-vault", self.vault)
        self.packet = self.root / "packet.json"
        self.packet.write_text(self.run_review("packet", "--mode", "triage", *SOURCES).stdout)
        self.proposals = self.root / "proposals.json"
        shutil.copyfile(REPO / "examples/triage-proposals.json", self.proposals)
        self.token = self.review("preview").stdout.split("Review token: ", 1)[1].strip()

    def run_review(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(REPO / "tools/review.py"), "--vault", str(self.vault), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def review(self, command, *args, code=0):
        if command == "apply":
            args += ("--review-token", self.token)
        return self.run_review(
            command, "--packet", str(self.packet), "--proposals", str(self.proposals), *args, code=code
        )

    def update_proposals(self, update):
        data = json.loads(self.proposals.read_text())
        update(data["proposals"])
        self.proposals.write_text(json.dumps(data))

    def test_preview_and_selective_apply_keep_sources(self):
        before = {path: (self.vault / path).read_bytes() for path in SOURCES}
        output = self.review("preview").stdout
        self.assertIn("## P2 · link", output)
        self.assertFalse(list((self.vault / "Reviews").glob("*.md")))
        name = self.review("apply", "--name", "sample", "--accept", "P1", "--accept", "P3").stdout.strip()
        self.assertEqual(name, "Reviews/sample.md")
        notes = (self.vault / name).read_text()
        self.assertIn("## P1 ", notes)
        self.assertIn("## P3 ", notes)
        self.assertNotIn("## P2 ", notes)
        self.assertIn("../Inbox/Raw%20capture.md", notes)
        self.assertEqual(before, {path: (self.vault / path).read_bytes() for path in SOURCES})
        self.review("apply", "--name", "sample", "--accept", "P2", code=1)
        self.assertEqual(notes, (self.vault / name).read_text())

    def test_weekly_retrieval_and_closeout_examples(self):
        cases = {
            "weekly": (["Projects/Weekly report template.md", SOURCES[1]], "## W2 "),
            "retrieve": ([SOURCES[2]], "## R1 "),
            "closeout": (
                ["Projects/Weekly report template.md", "Projects/Trial record.md", SOURCES[2]],
                "## C3 · lesson",
            ),
        }
        for mode, (sources, heading) in cases.items():
            with self.subTest(mode=mode):
                self.packet.write_text(self.run_review("packet", "--mode", mode, *sources).stdout)
                shutil.copyfile(REPO / "examples" / f"{mode}-proposals.json", self.proposals)
                self.assertIn(heading, self.review("preview").stdout)

    def test_team_handoff_keeps_canonical_card_and_sources_intact(self):
        self.vault = self.root / "team"
        shutil.copytree(REPO / "team-demo", self.vault)
        name = "Projects/Weekly status.md"
        summary = "Updates/Approved excerpts.md"
        notes = {path: (self.vault / path).read_bytes() for path in (name, summary)}
        self.packet.write_text(self.run_review("packet", "--mode", "handoff", name, summary).stdout)
        shutil.copyfile(REPO / "examples/handoff-proposals.json", self.proposals)
        preview = self.review("preview").stdout
        self.assertIn("## H1 · decision", preview)
        self.token = preview.split("Review token: ", 1)[1].strip()
        path = self.review("apply", "--name", "handoff", "--accept", "H1", "--accept", "H2").stdout.strip()
        saved = (self.vault / path).read_text()
        self.assertIn("## H2 · question", saved)
        self.assertNotIn("## H3 ", saved)
        self.assertEqual(notes, {path: (self.vault / path).read_bytes() for path in (name, summary)})

    def test_stale_source_stops_apply(self):
        path = self.vault / SOURCES[0]
        path.write_text(path.read_text() + "\nUpdated")
        result = self.review("apply", "--name", "stale", "--accept", "P1", code=1)
        self.assertIn("stale or altered source", result.stderr)
        self.assertFalse(list((self.vault / "Reviews").glob("*.md")))

    def test_unverified_quote_stops_preview(self):
        self.update_proposals(lambda items: items[0]["evidence"][0].update(quote="Made-up quote"))
        self.assertIn("outside its stated source", self.review("preview", code=1).stderr)

    def test_short_quote_and_wrong_json_type_are_rejected(self):
        self.update_proposals(lambda items: items[0]["evidence"][0].update(quote="字段"))
        self.assertIn("at least eight", self.review("preview", code=1).stderr)
        self.update_proposals(lambda items: items[0].update(kind=[]))
        self.assertIn("Unknown kind or basis", self.review("preview", code=1).stderr)

    def test_changed_proposal_needs_a_new_preview_token(self):
        self.update_proposals(lambda items: items[0].update(text="Different proposed action"))
        result = self.review("apply", "--name", "changed", "--accept", "P1", code=1)
        self.assertIn("Preview token does not match", result.stderr)
        self.assertFalse(list((self.vault / "Reviews").glob("*.md")))

    def test_link_requires_two_selected_sources(self):
        self.update_proposals(lambda items: items[1]["evidence"].pop())
        self.assertIn("two distinct sources", self.review("preview", code=1).stderr)

    def test_unknown_or_duplicate_acceptance_is_rejected(self):
        for values in (["P9"], ["P1", "P1"]):
            with self.subTest(values=values):
                flags = [arg for value in values for arg in ("--accept", value)]
                result = self.review("apply", "--name", "invalid", *flags, code=1)
                self.assertIn("Acceptance IDs", result.stderr)

    def test_paths_cannot_leave_vault(self):
        outside = self.root / "outside.md"
        outside.write_text("Secret")
        (self.vault / "alias.md").symlink_to(outside)
        for name in ("../outside.md", "alias.md", str(outside)):
            with self.subTest(name=name):
                self.run_review("packet", "--mode", "retrieve", name, code=1)
        self.review("apply", "--name", "../invalid", "--accept", "P1", code=1)
        self.assertEqual("Secret", outside.read_text())

    def test_invalid_schema_and_duplicate_ids_are_rejected(self):
        self.update_proposals(lambda items: items.append(dict(items[0])))
        self.assertIn("duplicate proposal ID", self.review("preview", code=1).stderr)
        self.proposals.write_text('{"version": 1, "version": 1, "proposals": []}')
        self.assertIn("Duplicate JSON key", self.review("preview", code=1).stderr)

    def test_proposal_markup_is_rendered_as_text(self):
        self.update_proposals(lambda items: items[0].update(text="![[evil]] <script>"))
        self.assertIn(r"\!\[\[evil\]\] \<script\>", self.review("preview").stdout)


if __name__ == "__main__":
    unittest.main()
