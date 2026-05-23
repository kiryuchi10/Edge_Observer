# SmartInspect / SmartPick 1-Year Weekly Branch Development Pack

This pack converts the uploaded SmartInspect 1-month guide into a 1-year weekly branch plan.

## Main Files

- `docs/ONE_YEAR_WEEKLY_BRANCH_PLAN.md` — 52-week branch plan
- `docs/JIRA_1YEAR_AGILE_PLAN.md` — Jira Agile board/epic/sprint plan
- `scripts/create_52_week_branches.sh` — Git Bash branch creation script
- `scripts/create_52_week_branches.ps1` — PowerShell branch creation script
- `prompts/WEEKLY_PROMPT_INDEX.md` — Cursor/Claude weekly prompt index
- `.kiro/specs/smartinspect-1year-scaleup/` — Kiro-style requirements/design/tasks

## Usage

```bash
bash scripts/create_52_week_branches.sh develop
```

PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/create_52_week_branches.ps1 -BaseBranch develop
```

Start with:

```bash
git checkout feature/w01-project-foundation-import-docs
```

Then paste `prompts/cursor/w01-project-foundation-import-docs.md` into Cursor.
