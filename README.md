# UAAT Story-Generator — Vercel-Deployment

Dieser Ordner enthält den Story-Generator als deploybare Vercel-Funktion.
Sobald die Funktion läuft, kann sie aus Wix Velo aufgerufen werden,
um automatisch Instagram-/Facebook-Story-Bilder für Events zu erzeugen.

---

## Was du brauchst

- Einen kostenlosen Account auf https://vercel.com (mit GitHub-Login geht es am schnellsten)
- Diesen Ordner als ZIP heruntergeladen oder das Projekt auf GitHub gepusht

---

## Deployment in 5 Schritten

### 1) Account erstellen
- Gehe auf https://vercel.com/signup
- Wähle „Continue with GitHub" (oder „Continue with Email")
- Bestätige deine E-Mail-Adresse

### 2) Projekt anlegen
- Klicke auf „Add New… → Project" im Vercel-Dashboard
- Wenn du GitHub verwendest:
  - Lade dieses Verzeichnis als neues GitHub-Repo hoch
  - In Vercel auf das Repo klicken → „Import"
- Wenn du nicht GitHub verwendest:
  - Installiere die Vercel CLI: `npm install -g vercel`
  - Im Terminal in diesem Ordner: `vercel`
  - Folge den Anweisungen (alle Defaults sind richtig)

### 3) Build-Einstellungen
Vercel erkennt automatisch:
- Framework Preset: **Other**
- Build Command: (leer lassen)
- Output Directory: (leer lassen)
- Install Command: `pip install -r requirements.txt`

Auf „Deploy" klicken.

### 4) Token setzen (Sicherheit)
Damit nicht jeder im Internet deine Funktion aufrufen kann:
- Im Vercel-Dashboard das Projekt öffnen
- „Settings" → „Environment Variables"
- Neue Variable hinzufügen:
  - Name: `UAAT_API_TOKEN`
  - Value: ein langer, zufälliger String (z.B. `K9mPx2nB7vQ4tR8jL5wY3zN6cF1dHs`)
  - Notiere dir diesen Wert! Du brauchst ihn später in Wix Velo.
- Speichern → die Funktion wird automatisch neu deployed

### 5) URL notieren
Nach dem Deployment siehst du oben die URL deiner Funktion, z.B.:
`https://uaat-stories.vercel.app`

Der Story-Endpoint ist dann:
`https://uaat-stories.vercel.app/api/generate`

Schick mir diese URL und den Token — ich baue damit den Wix-Velo-Code,
der die Funktion aus deinem Wix-Backend aufruft.

---

## Test (optional, ohne Wix)

Du kannst die Funktion direkt mit `curl` testen:

```bash
curl -X POST https://DEINE-URL.vercel.app/api/generate \
  -H "Content-Type: application/json" \
  -H "X-UAAT-Token: DEIN-TOKEN" \
  -d '{
    "title_uk": "Марш Вишиванок",
    "title_de": "Marsch der Wyschywanky",
    "date_str": "22. April 2026",
    "date_uk":  "22 квітня 2026",
    "time_str": "18:00",
    "address":  "Heldenplatz, 1010 Wien",
    "organizer": "UAAT",
    "format":    "Офлайн",
    "recurrence": "",
    "price_str": "Безкоштовно",
    "poster_url": "https://i.imgur.com/EINBELIEBIGES-PLAKAT.jpg"
  }' \
  --output test-story.png
```

Wenn `test-story.png` erzeugt wird und das gewohnte Design zeigt, läuft alles.

---

## Was läuft im Hintergrund

- Die Funktion empfängt Eventdaten als JSON
- Lädt das Eventplakat von der angegebenen URL (z.B. aus Wix Media)
- Setzt den UAAT-Markenrahmen drumherum, fügt Titel/Datum/Adresse etc. ein
- Sendet das fertige PNG zurück (1080×1920, ca. 500 KB)
- Pro Aufruf: ~2-5 Sekunden, ~5 MB Bandbreite
- Free-Tier von Vercel: 100 GB Bandbreite/Monat = ~20.000 Stories/Monat

UAAT wird die Free-Grenzen niemals erreichen.

---

## Bei Problemen

- Schau in „Vercel-Logs" im Dashboard (Deployments → Functions → generate)
- Schick mir den Fehlertext, ich helfe weiter.
# updated
