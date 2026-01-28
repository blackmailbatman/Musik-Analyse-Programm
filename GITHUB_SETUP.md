# GitHub Repository Setup - Schritt für Schritt

## 1. Repository auf GitHub erstellen

1. Gehe zu https://github.com und logge dich ein
2. Klicke auf das **"+"** Symbol oben rechts → **"New repository"**
3. Fülle die Felder aus:
   - **Repository name**: z.B. `DMDM` oder `Musik-Analyse`
   - **Description**: z.B. "Musik-Analyse Programm mit BPM-Erkennung, Taktart-Erkennung und Waveform-Visualisierung"
   - **Public** oder **Private** wählen
   - **WICHTIG**: Lasse "Initialize with README" **NICHT** aktiviert!
4. Klicke auf **"Create repository"**

## 2. Lokales Repository mit GitHub verbinden

Nach dem Erstellen des Repositories zeigt GitHub dir Befehle an. Verwende diese:

### Option A: Wenn du noch nichts gepusht hast (empfohlen)

```bash
git remote add origin https://github.com/DEIN-USERNAME/REPO-NAME.git
git branch -M main
git push -u origin main
```

### Option B: Wenn dein Branch "master" heißt

```bash
git remote add origin https://github.com/DEIN-USERNAME/REPO-NAME.git
git push -u origin master
```

## 3. Repository teilen

Nach dem Push ist dein Repository öffentlich verfügbar unter:
`https://github.com/DEIN-USERNAME/REPO-NAME`

Du kannst die URL mit anderen teilen!

## Alternative: GitHub CLI verwenden

Falls du GitHub CLI installiert hast:

```bash
gh repo create DMDM --public --source=. --remote=origin --push
```

## Wichtige Hinweise

- Stelle sicher, dass `.gitignore` die `venv/` und `__pycache__/` Ordner ignoriert
- Große Audio-Dateien sollten nicht ins Repository (sind bereits in `.gitignore`)
- Die `Music/` Ordner wird nicht versioniert (gut so!)
