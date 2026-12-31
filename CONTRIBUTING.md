# Contributing to mageyuki skills

Thank you for helping improve these skills. Bug reports, ideas for new skills and pull
requests are all welcome. The project is maintained by one person on a best-effort basis,
so replies may take a while.

Everyone taking part is expected to follow the [Code of Conduct](./CODE_OF_CONDUCT.md).

## Security vulnerabilities

Do **not** open a public issue for a security vulnerability. Report it privately as
described in [SECURITY.md](./SECURITY.md).

## Keep secrets and private data out

Issues, pull requests and everything in this repository are public, and the skills
published here are loaded by other people's agents. Never include:

- credentials, tokens, API keys, private keys or `Authorization` headers;
- personal home directory paths, tenant or customer names, or other private data;
- private agent configuration or internal workflow details that only make sense in your
  own setup.

This applies to issues, pull requests, skill files, tests and test fixtures. Use
placeholders and small, made-up examples instead. The registry tests reject some of these
in skill files, but they cannot catch everything.

## Reporting bugs

1. Check the [README](./README.md) and the
   [existing issues](https://github.com/mageyuki/skills/issues).
2. Open a
   [bug report](https://github.com/mageyuki/skills/issues/new?template=bug_report.yml)
   and fill in the form: the affected skill, what happened, how to reproduce it, what you
   expected, the skill version or commit, and the agent and installation method you use.
   Sanitize any output as described above.

## Proposing enhancements or new skills

Open a
[feature request](https://github.com/mageyuki/skills/issues/new?template=feature_request.yml)
that describes the problem or use case. For larger changes, and for every new skill, please
agree on the approach in the issue before you start on a pull request. Proposals fit best
when they keep the design principles below.

## Design principles

- **Portable, public skills.** Each skill works on its own from its directory and makes no
  assumptions about a particular person's machine, tenant or private setup. When a skill
  relies on another skill or workflow, it names it and the README says so, as it does for
  `intent-discovery`, which uses `research-workflow` and hands off to a separately
  supplied `brainstorming` skill.
- **No external runtime dependencies.** Bundled helper scripts and the standard test suite
  use only the Python 3 standard library, so there is nothing to install. The optional
  OpenCode discovery test is skipped when `opencode` is not installed.
- **Explicit registry contract.** `index.json` lists every file of every skill, and
  `tests/test_registry.py` enforces it. Every change to a skill's files must bump that
  skill's semantic version in `index.json`, because OpenCode uses the version to decide
  when to refresh its cache. Skill directories contain no symlinks, relative links in a
  skill stay inside its directory, and each `SKILL.md` has frontmatter whose `name`
  matches its directory and whose `description` starts with `Use when`.
- **Focused tests.** Each skill and helper script has tests in `tests/` for the contract
  that users and the registry rely on.

## Development setup

You need Python 3 and Git. There are no packages to install.

```bash
git clone https://github.com/mageyuki/skills.git
cd skills
PYTHONDONTWRITEBYTECODE=1 REGISTRY_BASE_SHA=origin/main python3 -m unittest discover -s tests -v
```

This is the test command that CI runs for pull requests. `REGISTRY_BASE_SHA=origin/main`
makes the registry tests compare your working tree with `main` and fail if a skill's files
changed without a version bump.

If you cloned your fork, its `origin/main` can be behind this repository. Compare with
this repository's `main` instead:

```bash
git remote add upstream https://github.com/mageyuki/skills.git
git fetch upstream
PYTHONDONTWRITEBYTECODE=1 REGISTRY_BASE_SHA=upstream/main python3 -m unittest discover -s tests -v
```

If `REGISTRY_BASE_SHA` is not set, or does not resolve to a revision that contains
`index.json`, the version-bump check is skipped silently and the suite can still pass.

Two tests depend on your environment:

- `tests/test_opencode_discovery.py` runs real OpenCode discovery against a local copy of
  the registry. It is skipped when `opencode` is not on your `PATH`. When `opencode` is on
  your `PATH`, it must be the version pinned in that file (`EXPECTED_OPENCODE_VERSION`);
  any other version makes the test fail. To skip it, run the suite with a `PATH` that does
  not include `opencode`.
- `test_external_registry_when_configured` in the same file runs only when
  `REGISTRY_TEST_URL` is set. It then also needs `REGISTRY_EXPECTED_CATALOG`, a JSON
  object that maps each skill name to its expected version.

CI runs the `validate` job on `ubuntu-24.04` for every push and pull request. CI does not
install OpenCode, so the OpenCode discovery test is skipped there.

Where things live:

| Path | Contents |
| --- | --- |
| `index.json` | Registry index: each skill's name, version and payload files |
| `research-workflow/` | `research-workflow` skill, its reference documents and the `scripts/init_workspace.py` helper |
| `intent-discovery/` | `intent-discovery` skill |
| `design-pressure-test/` | `design-pressure-test` skill |
| `test-audit/` | `test-audit` skill and its `INVENTORY.md` and `RELIABILITY.md` guides |
| `verification-before-completion/` | `verification-before-completion` skill |
| `tests/` | `unittest` suites for the registry, each skill and OpenCode discovery; `tests/evals/` holds evaluation cases and rubrics |
| `docs/` | Design notes, implementation plans and evaluation records from earlier changes |
| `.github/` | CI workflow, the `protect-main` branch ruleset, issue and pull request templates, and Dependabot configuration |

## Submitting pull requests

1. Fork the repository and create a branch from `main`.
2. Keep each pull request focused on one change.
3. If you change any file of a skill, bump that skill's semantic version in `index.json`
   and update the version in the README's
   [Available skills](./README.md#available-skills) table. A new skill also needs the
   steps in [Adding a skill](./README.md#adding-a-skill).
4. Update `README.md` when skills, versions, installation steps or repository workflows
   change.
5. Add or update focused tests in `tests/` for changed behavior.
6. Run the test suite and make sure it passes.
7. Open the pull request against `main` and fill in the template.

By contributing, you agree that your contributions are licensed under the
[MIT License](./LICENSE).
