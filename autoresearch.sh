#!/usr/bin/env bash
# Offline benchmark of skills/prompt-audit: grades recorded answers, never calls a model.
# After editing the skill, record new answers first: python3 evals/audit_score.py --capture
set -euo pipefail
cd "$(dirname "$0")"
python=.venv/bin/python # has PyYAML, which validate_skills.py needs
[ -x "$python" ] || python=python3
"$python" scripts/validate_skills.py >&2
"$python" evals/run.py --check >&2
"$python" evals/audit_score.py
