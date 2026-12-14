#Requires -Version 7
# Links each skill folder here into ~/.claude/skills (a junction on Windows, a symlink elsewhere), so every
# session of every project sees the repo's current version. Safe to re-run.
$userSkills = Join-Path $HOME '.claude' 'skills'
New-Item -ItemType Directory -Force $userSkills | Out-Null
$linkType = if ($IsWindows) { 'Junction' } else { 'SymbolicLink' }

Get-ChildItem $PSScriptRoot -Directory | ForEach-Object {
    $link = Join-Path $userSkills $_.Name
    $existing = Get-Item $link -Force -ErrorAction SilentlyContinue
    if ($existing -and -not $existing.LinkType) { Write-Warning "$link is a real folder; move it aside, then re-run"; return }
    if ($existing -and $existing.Target -eq $_.FullName) { return }
    if ($existing) { $existing.Delete() }
    New-Item -ItemType $linkType -Path $link -Target $_.FullName | Out-Null
    Write-Host "Linked $($_.Name)"
}

# Prune: links pointing into this folder whose skill was renamed or removed
Get-ChildItem $userSkills -Directory -Force | Where-Object { $_.LinkType -and $_.Target -like "$PSScriptRoot*" -and -not (Test-Path $_.Target) } | ForEach-Object {
    $_.Delete()
    Write-Host "Unlinked $($_.Name)"
}
