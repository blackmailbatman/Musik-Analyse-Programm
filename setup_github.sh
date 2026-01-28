#!/bin/bash
# GitHub Repository Setup Script
# Führe dieses Skript aus, nachdem du ein Repository auf GitHub erstellt hast

echo "GitHub Repository Setup"
echo "======================"
echo ""
echo "Bitte gib deine GitHub Repository URL ein:"
echo "Beispiel: https://github.com/username/repo-name.git"
read -p "URL: " REPO_URL

if [ -z "$REPO_URL" ]; then
    echo "Fehler: Keine URL eingegeben!"
    exit 1
fi

echo ""
echo "Verbinde lokales Repository mit GitHub..."
git remote add origin "$REO_URL" 2>/dev/null || git remote set-url origin "$REPO_URL"

echo "Prüfe Branch-Name..."
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" = "master" ]; then
    echo "Benenne Branch von 'master' zu 'main' um..."
    git branch -M main
    BRANCH_NAME="main"
else
    BRANCH_NAME="$CURRENT_BRANCH"
fi

echo ""
echo "Pushe zum Remote-Repository..."
git push -u origin "$BRANCH_NAME"

echo ""
echo "✅ Fertig! Dein Repository ist jetzt auf GitHub verfügbar!"
echo "URL: ${REPO_URL%.git}"
