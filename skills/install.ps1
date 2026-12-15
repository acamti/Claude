#Requires -Version 5.1
# Windows: links each skill folder here into ~/.claude/skills as a junction, so every session of every
# project sees the repo's current version. Runs in the built-in Windows PowerShell or in pwsh. Safe to re-run.
# macOS and Linux run install.sh.
$userSkills = Join-Path (Join-Path $HOME '.claude') 'skills'
New-Item -ItemType Directory -Force $userSkills | Out-Null

function Get-LinkTarget($item) { @($item.Target)[0] }

Get-ChildItem $PSScriptRoot -Directory | ForEach-Object {
    $link = Join-Path $userSkills $_.Name
    $existing = Get-Item $link -Force -ErrorAction SilentlyContinue
    if ($existing -and -not $existing.LinkType) { Write-Warning "$link is a real folder; move it aside, then re-run"; return }
    if ($existing -and (Get-LinkTarget $existing) -eq $_.FullName) { return }
    if ($existing) { $existing.Delete() }
    New-Item -ItemType Junction -Path $link -Target $_.FullName | Out-Null
    Write-Host "Linked $($_.Name)"
}

# Prune: links pointing into this folder whose skill was renamed or removed
Get-ChildItem $userSkills -Directory -Force | Where-Object {
    $_.LinkType -and (Get-LinkTarget $_) -like "$PSScriptRoot*" -and -not (Test-Path (Get-LinkTarget $_))
} | ForEach-Object {
    $_.Delete()
    Write-Host "Unlinked $($_.Name)"
}
