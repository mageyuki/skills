# mageyuki skills

## Overview

This repository is a public Agent Skills-compatible collection maintained by mageyuki. OpenCode can consume it as a remote registry; other supported agents can install the same skill directories locally.

## Install

### Install one skill with the CLI

Choose the command for the skill you want to install with the third-party [Vercel Labs `skills` CLI](https://github.com/vercel-labs/skills/blob/main/README.md). Each command selects one skill.

**`research-workflow`**

```bash
npx skills add mageyuki/skills --skill research-workflow
```

**`intent-discovery`**

```bash
npx skills add mageyuki/skills --skill intent-discovery
```

**`design-pressure-test`**

```bash
npx skills add mageyuki/skills --skill design-pressure-test
```

**`test-audit`**

```bash
npx skills add mageyuki/skills --skill test-audit
```

**`verification-before-completion`**

```bash
npx skills add mageyuki/skills --skill verification-before-completion
```

`--skill` selects one registered skill. The CLI can prompt for the target agent, or you can specify one with `-a`:

```bash
npx skills add mageyuki/skills --skill intent-discovery -a opencode
```

Installation defaults to the current project. Add `-g` for a user-wide installation. Do not combine a local CLI installation with remote registration of the same skill below.

Selecting a skill does not install workflows it references. `intent-discovery` calls `research-workflow` when research is needed and hands off to a separately supplied `brainstorming` skill; install those separately when needed. This repository does not supply `brainstorming`.

### OpenCode: register all listed skills remotely

As an alternative to selecting individual local copies with `--skill`, add the raw registry root to your OpenCode configuration. This registers every skill listed in this repository's remote index; it does not perform `--skill` selection:

```jsonc
{
  "skills": {
    "urls": [
      "https://raw.githubusercontent.com/mageyuki/skills/main/"
    ]
  }
}
```

Do not combine this with local copies of the same skills. Fully quit and restart OpenCode after changing its configuration.

### Native install for Claude Code, Codex, Gemini CLI, GitHub Copilot, Cursor, and Grok Build

Clone the repository and copy the complete skill directory so its `scripts/` and `references/` remain available:

```bash
git clone --depth 1 https://github.com/mageyuki/skills.git mageyuki-skills
skill=intent-discovery
```

The other valid values are `research-workflow`, `design-pressure-test`, `test-audit`, and `verification-before-completion`. In the same shell, the selected `skill` value applies to whichever one agent-group pair you run below.

| Agent | Project directory | User directory | Reload or check |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | Changes are watched; restart only if the directory was created after startup. |
| [Codex](https://developers.openai.com/codex/build-skills) | `.agents/skills/` | `~/.agents/skills/` | Restart if the skill does not appear. |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills/` | `~/.agents/skills/` | Run `/skills reload`. |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `.agents/skills/` | `~/.agents/skills/` | CLI: run `/skills reload`; cloud agent: commit the project skill. |
| [Cursor](https://cursor.com/docs/context/skills) | `.agents/skills/` | `~/.agents/skills/` | Restart Cursor if the skill is not discovered. |
| [Grok Build](https://docs.x.ai/build/features/skills-plugins-marketplaces) | `.grok/skills/` | `~/.grok/skills/` | Run `grok inspect`; disk changes reload automatically. |

For a project installation, run only the pair for your agent group:

```bash
# Claude Code
mkdir -p .claude/skills
cp -R "mageyuki-skills/${skill:?Select a skill first}" .claude/skills/

# Codex, Gemini CLI, GitHub Copilot, or Cursor
mkdir -p .agents/skills
cp -R "mageyuki-skills/${skill:?Select a skill first}" .agents/skills/

# Grok Build
mkdir -p .grok/skills
cp -R "mageyuki-skills/${skill:?Select a skill first}" .grok/skills/
```

For a user installation, run only the pair for your agent group:

```bash
# Claude Code
mkdir -p "$HOME/.claude/skills"
cp -R "mageyuki-skills/${skill:?Select a skill first}" "$HOME/.claude/skills/"

# Codex, Gemini CLI, GitHub Copilot, or Cursor
mkdir -p "$HOME/.agents/skills"
cp -R "mageyuki-skills/${skill:?Select a skill first}" "$HOME/.agents/skills/"

# Grok Build
mkdir -p "$HOME/.grok/skills"
cp -R "mageyuki-skills/${skill:?Select a skill first}" "$HOME/.grok/skills/"
```

`Grok Build` means the official xAI `grok` coding agent from [x.ai/cli](https://x.ai/cli/).

## Available skills

| Skill | Version | Purpose |
|---|---:|---|
| `research-workflow` | `0.1.1` | Durable, evidence-first workflows for multi-source research, comparisons, estimates, architecture research, incidents, and refreshes. |
| `intent-discovery` | `0.1.0` | Gentle, evidence-aware discovery when product intent remains materially unresolved. |
| `design-pressure-test` | `0.1.0` | Focused adversarial testing of material assumptions in an approved design when explicitly requested or risk-triggered. |
| `test-audit` | `0.1.0` | Contract-first judgment on whether a test is needed, reliable test authoring, and explicitly scoped inventory or pruning. |
| `verification-before-completion` | `0.1.0` | Fresh checks and evidence-backed completion claims before reporting, committing, or creating pull requests. |

## Updates and versions

The `main` branch is the latest channel. Every change to a skill payload must bump that skill's semantic version in `index.json`, because OpenCode uses the version to decide when to refresh its cache. Reviewed release tags preserve immutable source revisions.

Local installations are updated with `npx skills update` when installed by the optional CLI, or by pulling the source clone and copying the skill directory again.

Updates reach `main` only through pull requests. The `protect-main` ruleset requires the `validate` check to pass on an up-to-date pull request branch before it can be merged.

## Adding a skill

Add a skill in its own directory with a `SKILL.md`, list every payload file in `index.json`, assign an initial semantic version, add focused tests, and add a catalog entry above. Removing or renaming a skill requires an explicit migration note.

## Contributing

Bug reports, skill ideas, and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, the test command, and the pull request checklist. Everyone taking part is expected to follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Availability

OpenCode needs network access to fetch the registry index at startup. If the registry is unavailable, OpenCode does not enumerate a stale remote-skill cache; consumers should treat the skill as unavailable and retry after service is restored. Local agent installations continue using their installed copy until explicitly updated.

## Security

Skills are executable instructions that can direct tool use. Review a skill before enabling it and report unsafe instructions or path-handling vulnerabilities as described in [SECURITY.md](SECURITY.md).

## License

This repository is licensed under the [MIT License](LICENSE).
