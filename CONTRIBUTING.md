# Contributing to VibeVPN Python CLI

Thanks for helping improve the open-source **VibeVPN** Linux CLI.

## Before you start

1. Open an issue for large changes so we can align on design.
2. Keep this repository focused on the **Python client** (`vibevpn` package).
3. Prefer small, reviewable pull requests.

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Coding guidelines

- Python 3.10+, type hints where practical
- Pure Python for the OT proxy core — no shipping opaque native binaries
- Branding in user-facing strings: **VibeVPN** / `vibevpn`
- Do not commit `auth.json`, tokens, or real node passwords
- Prefer fixes that keep TCP and UDP SOCKS5 paths working together

## Pull request checklist

- [ ] `pytest` passes
- [ ] Docs / CLI help updated if behavior changed
- [ ] No secrets in the diff
- [ ] Commit messages explain *why*

## Reporting bugs

Include:

- OS / Python version
- Command you ran (redact credentials)
- Expected vs actual behavior
- Relevant logs with secrets removed

## Code of conduct

Be respectful. Harassment or abuse is not welcome in VibeVPN community spaces.
