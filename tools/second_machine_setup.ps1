# Sets up a laptop as a second machine for the PC's Claude Code work.
# The PC's `second_machine.py export` copies this file into the transfer folder
# (OneDrive\ClaudeTransfer) next to Setup-Laptop.cmd; double-click that.
# Safe to re-run: every step skips what is already done.
# Windows PowerShell 5.1 compatible, ASCII only.

$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$od = if ($env:OneDriveConsumer) { $env:OneDriveConsumer } else { Join-Path $HOME 'OneDrive' }

function Step($t) { Write-Host ''; Write-Host "== $t" -ForegroundColor Cyan }
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
              [Environment]::GetEnvironmentVariable('Path', 'User') + ";$HOME\.local\bin;$HOME\.fly\bin"
}
function Ask-Yes($q) { $a = Read-Host "$q [y/N]"; return ($a -match '^(y|j)') }

Step 'Disk encryption'
$bl = (New-Object -ComObject Shell.Application).NameSpace('C:').Self.ExtendedProperty('System.Volume.BitLockerProtection')
if ($bl -eq 1 -or $bl -eq 3) {
  Write-Host 'C: is encrypted.'
} else {
  Write-Host 'C: is NOT encrypted. Client data, mail logins and keys would sit readable on this' -ForegroundColor Yellow
  Write-Host 'laptop if it is lost or stolen. Turn on: Settings > Privacy & security > Device encryption.' -ForegroundColor Yellow
  if (-not (Ask-Yes 'Continue anyway?')) { exit 1 }
}

Step 'OneDrive'
if (-not (Test-Path (Join-Path $od 'Vault\app\vault.py'))) {
  Write-Host "The vault is not in $od yet. Sign in to OneDrive with the same Microsoft account, wait until" -ForegroundColor Yellow
  Write-Host 'the Vault folder appears, then run this again.' -ForegroundColor Yellow
  exit 1
}
foreach ($p in 'Vault', 'ClaudeMemory', 'ClaudeTransfer') {
  $d = Join-Path $od $p
  if (Test-Path $d) { attrib +P "$d" | Out-Null; attrib +P "$d\*" /S /D | Out-Null }
}
Write-Host 'Vault, memory and transfer folders set to stay on this device.'

Step 'Programs'
$winget = @{ git = 'Git.Git'; gh = 'GitHub.cli'; node = 'OpenJS.NodeJS.LTS'; code = 'Microsoft.VisualStudioCode' }
foreach ($c in $winget.Keys) {
  if (Have $c) { Write-Host "$c ok" } else {
    Write-Host "installing $c ..."
    winget install -e --id $winget[$c] --silent --accept-source-agreements --accept-package-agreements
  }
}
Refresh-Path
$scripts = @{ uv = 'https://astral.sh/uv/install.ps1'; flyctl = 'https://fly.io/install.ps1'; claude = 'https://claude.ai/install.ps1' }
foreach ($c in $scripts.Keys) {
  if (Have $c) { Write-Host "$c ok" } else {
    Write-Host "installing $c ..."
    powershell -NoProfile -ExecutionPolicy ByPass -Command "irm $($scripts[$c]) | iex"
  }
}
Refresh-Path
if (-not (Have vercel)) { Write-Host 'installing vercel ...'; npm install -g vercel }
if (-not (Have agent-browser)) { Write-Host 'installing agent-browser ...'; npm install -g agent-browser; agent-browser install }
Refresh-Path
if (Have code) { code --install-extension anthropic.claude-code --force | Out-Null; Write-Host 'Claude Code extension for VS Code ok' }
foreach ($c in 'git', 'gh', 'uv', 'node', 'claude') {
  if (-not (Have $c)) { Write-Host "$c is still missing: close this window, open a new one and run again." -ForegroundColor Red; exit 1 }
}

Step 'GitHub login'
gh auth status 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { gh auth login --hostname github.com --git-protocol https --web }
gh auth setup-git

Step 'Vault on this laptop'
$vault = Join-Path $od 'Vault\app\vault.py'
$st = uv run --quiet --with cryptography python "$vault" status 2>&1 | Out-String
if ($st -match 'remembered: yes') { Write-Host 'vault already unlocked on this laptop' } else {
  Write-Host 'Enter the vault master password once; this laptop then remembers it (Windows-protected).'
  uv run --quiet --with cryptography python "$vault" remember
  if ($LASTEXITCODE -ne 0) { Write-Host 'vault not unlocked; run this again' -ForegroundColor Red; exit 1 }
}

Step 'Repos, client files, memory, plugins'
uv run --quiet "$here\second_machine.py" verify --from "$here"
if ($LASTEXITCODE -ne 0) {
  Write-Host 'The transfer is not complete or not readable yet (see above). If OneDrive is still syncing, wait and run again.' -ForegroundColor Yellow
  exit 1
}
uv run --quiet "$here\second_machine.py" import --from "$here"
if ($LASTEXITCODE -ne 0) {
  Write-Host 'Import stopped (message above). Nothing is lost: fix that and run this again.' -ForegroundColor Red
  exit 1
}

Step 'Other logins'
flyctl auth whoami 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { flyctl auth login }
vercel whoami 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { vercel login }

Step 'Done'
Write-Host "Open VS Code, File > Open Folder > $HOME\Repo\agentic-ops1, open the Claude panel and sign in."
Write-Host 'Scheduled jobs (Meji, recon notify, Vinted watcher, repo sweep, Remote Control) stay on the PC.'
uv run --quiet "$HOME\Repo\agentic-ops1\tools\second_machine.py" status 2>$null

if (Ask-Yes "Delete the transfer folder now? It frees about 3 GB of OneDrive; the PC still has everything.") {
  Set-Location $HOME
  Remove-Item -Recurse -Force $here
  Write-Host 'Transfer folder deleted. OneDrive keeps it in its recycle bin for 30 days (that counts against'
  Write-Host 'the 5 GB); empty the recycle bin at onedrive.live.com to free the space now.'
}
