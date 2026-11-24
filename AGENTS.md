# Repository Guidelines

## to-spec and to-ticket

When the user invokes the `to-spec` or `to-tickets` skill, ask them where to save the output based on the task scope:

- **GitHub Issue**: For large tasks or work requiring team collaboration.
- **`docs/.scratch/`**: For small tasks that can be solved quickly. Once the task is completed, rename the `spec.md` file and archive it in `docs/adr/`.

## Governance

### Issue tracker

Issues and specs are tracked as GitHub Issues in `wayne0208/Programming-Repository` via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five canonical triage roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
