param(
    [string]$RepoName = "clipforge-ai",
    [switch]$CreateRemote
)

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git is required"
}

git init

if ($CreateRemote -and (Get-Command gh -ErrorAction SilentlyContinue)) {
    gh repo create $RepoName --public --source . --remote origin --push
}

if (-not (git branch --list develop)) { git checkout -b develop }
if (-not (git branch --list staging)) { git checkout -b staging }
if (-not (git branch --list main)) { git checkout -b main }

git checkout develop
