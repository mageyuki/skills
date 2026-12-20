# Security Policy

## Supported versions

Security fixes are made on `main`. When a fix changes a skill's files, that skill's
semantic version in `index.json` is bumped so that OpenCode refreshes its cached copy, and
reviewed release tags are added where applicable.

| Version | Supported |
| --- | --- |
| `main` | Yes |

If you installed a local copy of a skill, update it as described in the README's
[Updates and versions](./README.md#updates-and-versions) section to receive a fix.

## Reporting a vulnerability

**Please do not report security vulnerabilities through public GitHub issues, pull
requests or discussions.**

Report them privately through GitHub's private vulnerability reporting instead:
[report a vulnerability](https://github.com/mageyuki/skills/security/advisories/new)
(also available from the repository's **Security** tab). The report stays private
to you, the repository maintainers and any authorized collaborators.

Please include:

- the affected skill name and its version from `index.json`, or the commit SHA you used;
- the impact: what an attacker can achieve, and under which conditions (for example,
  which agent or installation method);
- minimal steps to reproduce, ideally with a small, made-up example.

Never include real credentials, tokens, private keys, raw secret state, or personal or
tenant data in the report or its attachments. Use placeholders and made-up examples
instead.

This project is maintained by one person on a best-effort basis, so there are no
guaranteed response or fix times. Confirming the issue, preparing the fix and coordinating
disclosure all happen in the private advisory.

## Security model

Skills are executable instructions. Once an agent discovers a skill, the skill's text can
direct the agent's tool use: which commands it runs, which files it reads and writes and
which sites it contacts. Review a skill's content, and any change to it or to `index.json`,
before you enable or update it. OpenCode users who register this repository as a remote
registry receive whatever is listed in `index.json` on `main`.

### Registry integrity

`tests/test_registry.py` validates the registry in the `validate` CI job for every push
and pull request:

- **Closed schema.** `index.json` may contain only a `skills` list, and each entry only
  `name`, `version` and `files`. Versions must be plain semantic versions such as `1.2.3`.
- **Safe names and paths.** Skill names may use only letters, digits, `.`, `_` and `-`,
  and cannot be `.` or `..`. Listed files must be relative POSIX paths without empty, `.`
  or `..` segments, backslashes or NUL characters.
- **Exact payload.** Every file in a skill directory must be listed in `index.json`, and
  every listed file must exist as a regular file.
- **No symlinks.** A symlink anywhere in a served skill directory, including the skill
  directory itself, is rejected by registry validation, and a symlinked skill directory is
  not traversed.
- **No escaping links.** Relative Markdown links in a skill must resolve to an existing
  path inside the same skill directory.
- **No private data.** Skill files are checked for private workflow markers, user-specific
  home directory paths and credential-like literals such as bearer `Authorization`
  headers, GitHub tokens, API keys and PEM private-key headers. Errors name the category
  and the file, never the matched value.
- **Version bumps.** If a skill's files or file list differ from the base revision that CI
  compares against (`REGISTRY_BASE_SHA`), the skill's version in `index.json` must change
  too, so that OpenCode refreshes cached copies.

### Helper scripts

`research-workflow/scripts/init_workspace.py` creates or resumes a research workspace
under a research root: `~/.research` by default, or the path given by the `RESEARCH_HOME`
environment variable or the `--root` option. It uses only the Python standard library and
runs `git` only to read the current repository's top-level directory and `origin` URL.

- It reduces the topic slug and project key to lowercase letters, digits, `.`, `_` and `-`.
- Before it creates a directory or writes a file, it resolves the path, following any
  symlinks, and refuses to continue if the result is outside the research root.
- It validates an existing `manifest.json` before reusing it, and it does not overwrite
  existing workspace notes.

## Scope

Examples of what counts as a vulnerability in this repository:

- skill instructions that direct an agent to do something harmful or unexpected for the
  skill's stated purpose, for example sending data to a third party or running destructive
  commands that the user did not ask for;
- registry metadata or skill files that let a consumer read or write outside the skill's
  own directory or cache, for example through path traversal, absolute paths or symlinks;
- a way to get credentials, private workflow markers or personal paths past the registry
  validation into a published skill;
- a helper script, such as `research-workflow/scripts/init_workspace.py`, creating or
  writing files outside its workspace boundary.

Not considered vulnerabilities in this repository:

- **The third-party Vercel Labs `skills` CLI.** Please report CLI issues to
  [vercel-labs/skills](https://github.com/vercel-labs/skills).
- **Host coding agents**, such as OpenCode, Claude Code, Codex, Gemini CLI, GitHub
  Copilot, Cursor and Grok Build, including how they discover, cache, sandbox or approve
  a skill's actions. Please report those to their maintainers.
- **Local users who can already write to your machine or workspace.** This covers someone
  who can already change your installed skill copies, agent configuration or research
  root, or rename directories while a helper script runs. The helper scripts' path checks
  are not an atomic guarantee against such concurrent changes.
- **Vulnerabilities in Python or Git themselves.** Please report those to their
  maintainers.
