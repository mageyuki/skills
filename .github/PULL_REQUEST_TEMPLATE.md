## Summary

<!-- What does this change do, and why? -->

## Related issue

<!-- For example "Closes #123". Write "None" if there is no issue. -->

## Testing

<!-- How did you check this change? List the commands you ran and any manual checks,
for example trying a changed skill in an agent with a small, made-up example. -->

## Checklist

- [ ] The test command in `CONTRIBUTING.md` passes locally with `REGISTRY_BASE_SHA` pointing at this repository's `main` (`origin/main` in a direct clone, `upstream/main` in a fork).
- [ ] If any skill payload changed, its semantic version in `index.json` was bumped and `README.md` reflects the updated version.
- [ ] Focused tests in `tests/` were added or updated for changed behavior.
- [ ] `README.md` is updated if skills, installation steps, or repository workflows changed.
- [ ] No credentials, tokens, private keys, personal home paths, or private/tenant data are included in code, skills, tests, fixtures, or this description.
