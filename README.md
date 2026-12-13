# Mallorca Newsroom

A small GitHub Pages newsroom that publishes a daily edition for Mallorca.

## Local use

```powershell
python -m pip install -r requirements.txt
python update_edition.py
```

The updater retrieves Inca weather from [Open-Meteo](https://open-meteo.com/)
and five stories per section from the configured RSS feeds. It writes the
result to `edition.json`; `index.html` renders that file without a server.

## GitHub Pages

1. Create a public repository named `mallorca-newsroom`.
2. Push this directory to its default branch.
3. In **Settings → Pages**, select **Deploy from a branch**, the default
   branch, and `/ (root)`.
4. Run **Actions → Update daily edition → Run workflow** once to populate the
   first live edition.

The scheduled workflow runs at both possible UTC offsets and checks the local
Europe/Madrid time, so it remains at 06:17 through daylight-saving changes.
RSS publishers remain the source of truth for article content; links open the
original articles.
