#!/usr/bin/env bash
set -euo pipefail

REPO_NAME=${1:-clipforge-ai}
CREATE_REMOTE=${2:-false}

if ! command -v git >/dev/null 2>&1; then
  echo "git is required" >&2
  exit 1
fi

git init

if [ "$CREATE_REMOTE" = "true" ] && command -v gh >/dev/null 2>&1; then
  gh repo create "$REPO_NAME" --public --source . --remote origin --push
fi

if ! git branch --list develop >/dev/null; then git checkout -b develop; fi
if ! git branch --list staging >/dev/null; then git checkout -b staging; fi
if ! git branch --list main >/dev/null; then git checkout -b main; fi

git checkout develop
