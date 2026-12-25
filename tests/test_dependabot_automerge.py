from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

try:
    import yaml  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover - stdlib-only CI fallback
    yaml = None


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = ROOT / ".github" / "workflows"
CI_WORKFLOW = WORKFLOWS_DIR / "ci.yml"
AUTOMERGE_WORKFLOW = WORKFLOWS_DIR / "dependabot-automerge.yml"

USES_LINE = re.compile(r"^\s*(?:-\s+)?uses:\s*(.+?)\s*$")
PINNED_ACTION = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*@[0-9a-f]{40}\s+#\s+v\d+\.\d+\.\d+$"
)


def extract_indented_block(lines: list[str], header_line: str) -> list[str]:
    header_indent = len(header_line) - len(header_line.lstrip(" "))
    for idx, line in enumerate(lines):
        if line == header_line:
            block: list[str] = []
            for follow in lines[idx + 1 :]:
                if follow.strip() == "":
                    block.append(follow)
                    continue
                follow_indent = len(follow) - len(follow.lstrip(" "))
                if follow_indent <= header_indent:
                    break
                block.append(follow)
            return block
    raise AssertionError(f"Missing YAML block header {header_line!r}")


def extract_top_level_block(text: str, key: str) -> list[str]:
    return extract_indented_block(text.splitlines(), f"{key}:")


def parse_direct_mapping(block_lines: list[str], indent: int) -> dict[str, str]:
    prefix = " " * indent
    result: dict[str, str] = {}
    for line in block_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        line_indent = len(line) - len(line.lstrip(" "))
        if line_indent != indent:
            continue
        if not line.startswith(prefix) or ":" not in stripped:
            raise AssertionError(f"Expected mapping entry at indent {indent}: {line!r}")
        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        if key in result:
            raise AssertionError(f"Duplicate YAML key {key!r} at indent {indent}")
        result[key] = raw_value.strip()
    return result


def extract_run_block(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    run_indices = [i for i, line in enumerate(lines) if line == "        run: |"]
    if len(run_indices) != 1:
        raise AssertionError(f"Expected exactly 1 step 'run: |' block, found {len(run_indices)}")
    run_index = run_indices[0]
    step_start = max(
        i for i in range(run_index) if lines[i].startswith("      - ")
    )

    env_map: dict[str, str] = {}
    for idx in range(step_start, run_index):
        if lines[idx] != "        env:":
            continue
        for env_line in lines[idx + 1 : run_index]:
            if not env_line.startswith("          "):
                break
            k, v = env_line.strip().split(":", 1)
            env_map[k.strip()] = v.strip()

    script_lines: list[str] = []
    for line in lines[run_index + 1 :]:
        if line == "":
            script_lines.append("")
            continue
        if not line.startswith("          "):
            break
        script_lines.append(line[10:])

    return env_map, "\n".join(script_lines) + "\n"


def write_fake_gh(
    bin_dir: Path,
    pages: list[list[dict[str, object]]],
    views: dict[int, dict[str, object]],
    *,
    fail_view_prs: set[int] | None = None,
    fail_merge_prs: set[int] | None = None,
) -> tuple[Path, Path]:
    data_dir = bin_dir / "fixtures"
    data_dir.mkdir(parents=True, exist_ok=True)
    pages_file = data_dir / "pages.json"
    views_file = data_dir / "views.json"
    view_calls_file = data_dir / "view_calls.jsonl"
    merge_calls_file = data_dir / "merge_calls.jsonl"
    pages_file.write_text(json.dumps(pages), encoding="utf-8")
    views_file.write_text(json.dumps({str(k): v for k, v in views.items()}), encoding="utf-8")
    fail_view_set = sorted(fail_view_prs or set())
    fail_merge_set = sorted(fail_merge_prs or set())

    gh_script = f"""#!/usr/bin/env python3
import json
import sys
from pathlib import Path

args = sys.argv[1:]
pages = json.loads(Path({str(pages_file)!r}).read_text(encoding="utf-8"))
views = json.loads(Path({str(views_file)!r}).read_text(encoding="utf-8"))
view_calls_file = Path({str(view_calls_file)!r})
merge_calls_file = Path({str(merge_calls_file)!r})
fail_view_prs = set({fail_view_set!r})
fail_merge_prs = set({fail_merge_set!r})

if args[:2] == ["api", "--paginate"]:
    for page in pages:
        sys.stdout.write(json.dumps(page) + "\\n")
    sys.exit(0)

if args[:2] == ["pr", "view"]:
    num = args[2]
    with view_calls_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(args) + "\\n")
    if int(num) in fail_view_prs:
        sys.stderr.write(f"simulated view failure for PR #{{num}}\\n")
        sys.exit(1)
    if num not in views:
        sys.stderr.write(f"PR #{{num}} not found\\n")
        sys.exit(1)
    sys.stdout.write(json.dumps(views[num]) + "\\n")
    sys.exit(0)

if args[:2] == ["pr", "merge"]:
    num = int(args[2])
    with merge_calls_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(args) + "\\n")
    if num in fail_merge_prs:
        sys.stderr.write(f"simulated merge failure for PR #{{num}}\\n")
        sys.exit(1)
    sys.exit(0)

sys.stderr.write(f"unexpected gh invocation: {{args!r}}\\n")
sys.exit(2)
"""
    gh_path = bin_dir / "gh"
    gh_path.write_text(gh_script, encoding="utf-8")
    gh_path.chmod(gh_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return view_calls_file, merge_calls_file


class WorkflowPinningTests(unittest.TestCase):
    def test_ci_workflow_pins_every_action_to_full_sha_with_version_comment(self) -> None:
        text = CI_WORKFLOW.read_text(encoding="utf-8")
        if yaml is not None:
            parsed = yaml.safe_load(text)
            self.assertIsInstance(parsed, dict)

        uses_values = [
            match.group(1)
            for line in text.splitlines()
            if (match := USES_LINE.match(line)) is not None
        ]
        self.assertGreater(len(uses_values), 0, "Expected at least one uses: entry in ci.yml")
        for value in uses_values:
            self.assertRegex(
                value,
                PINNED_ACTION,
                f"Action in ci.yml must be pinned to 40-hex SHA with '# vX.Y.Z' comment: {value!r}",
            )


class DependabotAutomergeWorkflowTests(unittest.TestCase):
    def require_tool(self, name: str) -> str:
        executable = shutil.which(name)
        if executable is not None:
            return executable
        if os.environ.get("CI", "").lower() == "true":
            self.fail(f"{name} is required in CI to validate the workflow script")
        self.skipTest(f"{name} is unavailable")

    def test_workflow_triggers_permissions_concurrency_and_guard_invariants(self) -> None:
        self.assertTrue(
            AUTOMERGE_WORKFLOW.is_file(),
            f"Missing workflow file: {AUTOMERGE_WORKFLOW}",
        )
        text = AUTOMERGE_WORKFLOW.read_text(encoding="utf-8")
        self.assertNotIn("pull_request_target", text)

        # Stdlib-only exact structural invariants (enforced even when PyYAML is absent).
        on_block = extract_top_level_block(text, "on")
        on_keys = parse_direct_mapping(on_block, indent=2)
        self.assertEqual(set(on_keys.keys()), {"schedule", "workflow_dispatch"})
        schedule_lines = [
            line.strip()
            for line in extract_indented_block(on_block, "  schedule:")
            if line.strip() and not line.strip().startswith("#")
        ]
        self.assertEqual(schedule_lines, ['- cron: "0 */6 * * *"'])
        dispatch_block = extract_indented_block(on_block, "  workflow_dispatch:")
        dispatch_keys = parse_direct_mapping(dispatch_block, indent=4)
        self.assertEqual(set(dispatch_keys.keys()), {"inputs"})
        inputs_block = extract_indented_block(dispatch_block, "    inputs:")
        input_keys = parse_direct_mapping(inputs_block, indent=6)
        self.assertEqual(set(input_keys.keys()), {"dry_run"})
        dry_run_props = parse_direct_mapping(
            extract_indented_block(inputs_block, "      dry_run:"), indent=8
        )
        self.assertEqual(dry_run_props.get("type"), "boolean")
        self.assertEqual(dry_run_props.get("default"), "false")

        concurrency_map = parse_direct_mapping(
            extract_top_level_block(text, "concurrency"), indent=2
        )
        self.assertEqual(
            concurrency_map,
            {"group": "dependabot-automerge", "cancel-in-progress": "false"},
        )

        top_permissions = parse_direct_mapping(
            extract_top_level_block(text, "permissions"), indent=2
        )
        self.assertEqual(top_permissions, {"contents": "read"})

        jobs_block = extract_top_level_block(text, "jobs")
        job_keys = parse_direct_mapping(jobs_block, indent=2)
        self.assertEqual(set(job_keys.keys()), {"automerge"})

        automerge_block = extract_indented_block(jobs_block, "  automerge:")
        automerge_props = parse_direct_mapping(automerge_block, indent=4)
        self.assertEqual(automerge_props.get("if"), "github.ref == 'refs/heads/main'")
        self.assertEqual(automerge_props.get("runs-on"), "ubuntu-24.04")
        self.assertEqual(automerge_props.get("timeout-minutes"), "10")

        job_permissions = parse_direct_mapping(
            extract_indented_block(automerge_block, "    permissions:"), indent=6
        )
        self.assertEqual(
            job_permissions,
            {"contents": "write", "pull-requests": "write"},
        )

        steps_block = extract_indented_block(automerge_block, "    steps:")
        step_headers = [line for line in steps_block if line.startswith("      - ")]
        self.assertEqual(len(step_headers), 1, f"Expected single step, found: {step_headers}")

        if yaml is not None:
            parsed = yaml.safe_load(text)
            self.assertIsInstance(parsed, dict)
            # PyYAML 1.1 parses bare `on` as boolean True.
            triggers = parsed.get("on", parsed.get(True))
            self.assertIsInstance(triggers, dict)
            self.assertEqual(set(triggers.keys()), {"schedule", "workflow_dispatch"})
            self.assertEqual(triggers["schedule"], [{"cron": "0 */6 * * *"}])
            dry_run = triggers["workflow_dispatch"]["inputs"]["dry_run"]
            self.assertEqual(dry_run["type"], "boolean")
            self.assertIs(dry_run["default"], False)

            self.assertEqual(
                parsed["concurrency"],
                {"group": "dependabot-automerge", "cancel-in-progress": False},
            )
            self.assertEqual(parsed["permissions"], {"contents": "read"})
            self.assertEqual(list(parsed["jobs"].keys()), ["automerge"])
            job = parsed["jobs"]["automerge"]
            self.assertEqual(job["if"], "github.ref == 'refs/heads/main'")
            self.assertEqual(job["runs-on"], "ubuntu-24.04")
            self.assertEqual(job["timeout-minutes"], 10)
            self.assertEqual(
                job["permissions"],
                {"contents": "write", "pull-requests": "write"},
            )
            self.assertEqual(len(job["steps"]), 1)
            self.assertNotIn("uses", job["steps"][0])

    def test_workflow_has_zero_external_actions_and_safe_bash_script(self) -> None:
        text = AUTOMERGE_WORKFLOW.read_text(encoding="utf-8")
        uses_lines = [line for line in text.splitlines() if USES_LINE.match(line)]
        self.assertEqual(uses_lines, [], f"Zero external actions allowed, found: {uses_lines}")

        env_map, script = extract_run_block(text)
        self.assertEqual(
            env_map,
            {
                "GH_TOKEN": "${{ secrets.GITHUB_TOKEN }}",
                "REPO": "${{ github.repository }}",
                "DRY_RUN": "${{ inputs.dry_run == true }}",
            },
        )
        self.assertNotIn("${{", script, "Workflow expressions must not be interpolated in run:")
        self.assertNotIn("}}", script, "Workflow expressions must not be interpolated in run:")
        for required_token in (
            "dependabot[bot]",
            "isCrossRepository",
            "baseRefName",
            '"main"',
            "--auto --squash",
        ):
            self.assertIn(required_token, script)

        bash = self.require_tool("bash")
        result = subprocess.run(
            [bash, "-n"],
            input=script,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"bash -n failed:\nstdout={result.stdout}\nstderr={result.stderr}",
        )

    def test_automerge_script_filters_strictly_supports_dry_run_and_propagates_failures(
        self,
    ) -> None:
        bash = self.require_tool("bash")
        self.require_tool("jq")
        _, script = extract_run_block(AUTOMERGE_WORKFLOW.read_text(encoding="utf-8"))
        repo = "example-org/example-repo"

        def make_rest_pr(
            number: int,
            *,
            login: str = "dependabot[bot]",
            user_type: str = "Bot",
            draft: bool = False,
            base_ref: str = "main",
            head_repo: dict[str, str] | None = None,
            base_repo: dict[str, str] | None = None,
            auto_merge: dict[str, str] | None = None,
        ) -> dict[str, object]:
            return {
                "number": number,
                "user": {"login": login, "type": user_type},
                "draft": draft,
                "base": {
                    "ref": base_ref,
                    "repo": {"full_name": repo} if base_repo is None else base_repo,
                },
                "head": {
                    "repo": {"full_name": repo} if head_repo is None else head_repo,
                },
                "auto_merge": auto_merge,
            }

        def make_view(
            *,
            state: str = "OPEN",
            is_draft: bool = False,
            is_cross_repo: bool = False,
            base_ref: str = "main",
            is_bot: bool = True,
            author_login: str = "app/dependabot",
            auto_merge_request: dict[str, str] | None = None,
        ) -> dict[str, object]:
            return {
                "state": state,
                "isDraft": is_draft,
                "isCrossRepository": is_cross_repo,
                "baseRefName": base_ref,
                "author": {"is_bot": is_bot, "login": author_login},
                "autoMergeRequest": auto_merge_request,
            }

        page1 = [
            make_rest_pr(101),  # eligible (app/dependabot)
            make_rest_pr(201, login="octocat", user_type="User"),  # non-dependabot
            make_rest_pr(202, user_type="User"),  # non-Bot type
            make_rest_pr(203, draft=True),  # REST draft
            make_rest_pr(204, base_ref="develop"),  # wrong base ref
            make_rest_pr(205, head_repo={"full_name": "attacker/example-repo"}),  # fork PR
            {
                **make_rest_pr(206),
                "head": {"repo": None},  # deleted fork repo
            },
            make_rest_pr(207, auto_merge={"merge_method": "squash"}),  # already auto-merge (REST)
        ]
        page2 = [
            make_rest_pr(102),  # eligible (dependabot[bot])
            make_rest_pr(103),  # eligible (dependabot)
            make_rest_pr(208),  # GraphQL cross-repo
            make_rest_pr(209),  # GraphQL draft
            make_rest_pr(210),  # GraphQL wrong baseRefName
            make_rest_pr(211),  # GraphQL author.is_bot == false
            make_rest_pr(212),  # GraphQL wrong author.login
            make_rest_pr(213),  # GraphQL autoMergeRequest already set
            make_rest_pr(214),  # GraphQL state != OPEN
        ]
        views = {
            101: make_view(author_login="app/dependabot"),
            102: make_view(author_login="dependabot[bot]"),
            103: make_view(author_login="dependabot"),
            208: make_view(is_cross_repo=True),
            209: make_view(is_draft=True),
            210: make_view(base_ref="release"),
            211: make_view(is_bot=False),
            212: make_view(author_login="app/renovate"),
            213: make_view(auto_merge_request={"enabledAt": "2026-12-25T00:00:00Z"}),
            214: make_view(state="CLOSED"),
        }
        expected_viewed_prs = [101, 102, 103, 208, 209, 210, 211, 212, 213, 214]

        cases = (
            ("live_all_eligible", [page1, page2], "false", set(), set(), 0, expected_viewed_prs, [101, 102, 103]),
            ("dry_run_no_merge", [page1, page2], "true", set(), set(), 0, expected_viewed_prs, []),
            ("partial_merge_failure_exits_nonzero", [page1, page2], "false", set(), {101}, 1, expected_viewed_prs, [101, 102, 103]),
            ("partial_view_failure_exits_nonzero", [page1, page2], "false", {101}, set(), 1, expected_viewed_prs, [102, 103]),
            ("empty_open_prs", [[]], "false", set(), set(), 0, [], []),
        )

        for (
            label,
            case_pages,
            dry_run,
            fail_view_prs,
            fail_merge_prs,
            expected_exit,
            expected_viewed,
            expected_merged,
        ) in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    bin_dir = tmp_path / "bin"
                    bin_dir.mkdir()
                    view_calls_file, merge_calls_file = write_fake_gh(
                        bin_dir,
                        case_pages,
                        views,
                        fail_view_prs=fail_view_prs,
                        fail_merge_prs=fail_merge_prs,
                    )
                    env = {
                        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
                        "HOME": str(tmp_path),
                        "TMPDIR": str(tmp_path),
                        "GH_TOKEN": "synthetic-token",
                        "REPO": repo,
                        "DRY_RUN": dry_run,
                    }
                    result = subprocess.run(
                        [bash, "-c", script],
                        env=env,
                        text=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        check=False,
                    )
                    self.assertEqual(
                        result.returncode,
                        expected_exit,
                        f"{label} exited {result.returncode} (expected {expected_exit}):\nstdout={result.stdout}\nstderr={result.stderr}",
                    )
                    recorded_views = (
                        [
                            int(json.loads(line)[2])
                            for line in view_calls_file.read_text(encoding="utf-8").splitlines()
                            if line.strip()
                        ]
                        if view_calls_file.exists()
                        else []
                    )
                    self.assertEqual(
                        recorded_views,
                        expected_viewed,
                        f"{label}: REST filter must skip ineligible PRs before gh pr view",
                    )

                    recorded_merges = (
                        [
                            json.loads(line)
                            for line in merge_calls_file.read_text(encoding="utf-8").splitlines()
                            if line.strip()
                        ]
                        if merge_calls_file.exists()
                        else []
                    )
                    expected_merge_calls = [
                        ["pr", "merge", str(n), "-R", repo, "--auto", "--squash"]
                        for n in expected_merged
                    ]
                    self.assertEqual(recorded_merges, expected_merge_calls)

                    if dry_run == "true":
                        for n in (101, 102, 103):
                            self.assertIn(
                                f"[dry-run] Would enable squash auto-merge on PR #{n}",
                                result.stdout,
                            )
                    if fail_merge_prs:
                        self.assertIn(
                            "::warning::Failed to enable squash auto-merge on PR #101; continuing.",
                            result.stdout,
                        )
                        self.assertIn(
                            "::error::Failed to process 1 eligible Dependabot PR(s).",
                            result.stdout,
                        )
                    if fail_view_prs:
                        self.assertIn(
                            "::warning::Failed to inspect PR #101; skipping.",
                            result.stdout,
                        )
                        self.assertIn(
                            "::error::Failed to process 1 eligible Dependabot PR(s).",
                            result.stdout,
                        )


if __name__ == "__main__":
    unittest.main()
