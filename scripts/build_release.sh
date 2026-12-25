#!/usr/bin/env bash
# Build VibeVPN wheel + sdist into ./dist
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m pip install -U build twine >/dev/null
rm -rf dist build *.egg-info vibevpn.egg-info
python3 -m build
python3 -m twine check dist/*
echo
echo "Artifacts:"
ls -la dist/
echo
echo "Install locally:  pip install dist/vibevpn-*.whl"
echo "Tag a release:    git tag v$(python3 -c 'from vibevpn.version import __version__; print(__version__)')"
