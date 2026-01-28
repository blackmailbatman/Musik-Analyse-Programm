# GitHub Repository Setup Script für PowerShell
# Führe dieses Skript aus, nachdem du ein Repository auf GitHub erstellt hast

Write-Host "GitHub Repository Setup" -ForegroundColor Cyan
Write-Host "======================" -ForegroundColor Cyan
Write-Host ""

$repoUrl = Read-Host "Bitte gib deine GitHub Repository URL ein (z.B. https://github.com/username/repo-name.git)"

if ([string]::IsNullOrWhiteSpace($repoUrl)) {
    Write-Host "Fehler: Keine URL eingegeben!" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Verbinde lokales Repository mit GitHub..." -ForegroundColor Yellow

# Prüfe ob Remote bereits existiert
$remoteExists = git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "Remote 'origin' existiert bereits. Aktualisiere URL..." -ForegroundColor Yellow
    git remote set-url origin $repoUrl
} else {
    Write-Host "Füge Remote 'origin' hinzu..." -ForegroundColor Yellow
    git remote add origin $repoUrl
}

Write-Host "Prüfe Branch-Name..." -ForegroundColor Yellow
$currentBranch = git branch --show-current

if ($currentBranch -eq "master") {
    Write-Host "Benenne Branch von 'master' zu 'main' um..." -ForegroundColor Yellow
    git branch -M main
    $branchName = "main"
} else {
    $branchName = $currentBranch
}

Write-Host ""
Write-Host "Pushe zum Remote-Repository..." -ForegroundColor Yellow
git push -u origin $branchName

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Fertig! Dein Repository ist jetzt auf GitHub verfügbar!" -ForegroundColor Green
    $repoUrlWithoutGit = $repoUrl -replace '\.git$', ''
    Write-Host "URL: $repoUrlWithoutGit" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "❌ Fehler beim Pushen. Bitte prüfe die Fehlermeldung oben." -ForegroundColor Red
}
