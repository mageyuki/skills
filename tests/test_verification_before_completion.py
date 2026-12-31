import re
import unittest

from test_registry import ROOT, load_index


SKILL_NAME = "verification-before-completion"
# An installed skill cannot depend on the source project's layout or agent host.
PROJECT_FILE_REFERENCE = re.compile(
    r"`(?:\./)?(?:tests|integrations|scripts|src|Makefile)\b[^`\n]*`"
)
PROJECT_FILE_NAME = re.compile(r"`[\w.*?/-]+\.(?:py|mjs|js|ts|sh)`")
HOST_TERM = re.compile(r"\b(?:Controller|Workers?|send_message)\b", re.IGNORECASE)
PINNED_SOURCE = re.compile(
    r"https://github\.com/obra/superpowers/blob/[0-9a-f]{40}/"
    r"skills/verification-before-completion/SKILL\.md\)"
)


class VerificationBeforeCompletionContractTests(unittest.TestCase):
    def setUp(self) -> None:
        catalog = {entry["name"]: entry for entry in load_index(ROOT)["skills"]}
        self.assertIn(SKILL_NAME, catalog)
        self.assertIn("SKILL.md", catalog[SKILL_NAME]["files"])
        self.skill = (ROOT / SKILL_NAME / "SKILL.md").read_text(encoding="utf-8")

    def test_payload_stands_alone_in_any_project(self) -> None:
        for pattern in (PROJECT_FILE_REFERENCE, PROJECT_FILE_NAME, HOST_TERM):
            self.assertEqual(pattern.findall(self.skill), [], pattern.pattern)

    def test_adapted_guidance_keeps_pinned_attribution(self) -> None:
        self.assertRegex(self.skill, PINNED_SOURCE)


if __name__ == "__main__":
    unittest.main()
