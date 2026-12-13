# RSS updater report

## Selection behavior

The updater now uses a deliberately simple pipeline:

1. Fetch every configured feed.
2. Ignore entries without a title or URL.
3. Normalize URLs and remove duplicate URLs.
4. Remove duplicate normalized headlines.
5. Sort by publication date, newest first; undated entries sort last.
6. Select up to ten stories per section, with a maximum of two stories per
   configured publisher.

There are no importance, credibility, political perspective, or AI scores.
Configured publisher names are used consistently for publisher caps.

## Configured feeds

### World

- BBC World: `https://feeds.bbci.co.uk/news/world/rss.xml`
- The Guardian: `https://www.theguardian.com/world/rss`
- Al Jazeera: `https://www.aljazeera.com/xml/rss/all.xml`
- Deutsche Welle: `https://rss.dw.com/xml/rss-en-all`
- France 24: `https://www.france24.com/en/rss`
- NPR: `https://feeds.npr.org/1001/rss.xml`
- Sky News: `https://feeds.skynews.com/feeds/rss/world.xml`

### Sport

- BBC Sport: `https://feeds.bbci.co.uk/sport/rss.xml`
- Sky Sports: `https://www.skysports.com/rss/12040`
- ESPN: `https://www.espn.com/espn/rss/news`
- The Guardian Sport: `https://www.theguardian.com/uk/sport/rss`

### Tech & Science

- Ars Technica: `https://feeds.arstechnica.com/arstechnica/index`
- The Verge: `https://www.theverge.com/rss/index.xml`
- WIRED: `https://www.wired.com/feed/rss`
- TechCrunch: `https://techcrunch.com/feed/`

### Spain & Balearics

- BBC Mundo: `https://feeds.bbci.co.uk/mundo/rss.xml`
- El País: `https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada`
- Última Hora: `https://www.ultimahora.es/feed.rss`

RTVE is not configured because no verified official endpoint was supplied.

## Latest run

All 18 feeds returned successfully. The request timeout was 30 seconds.

| Category | Publisher | Entries |
|---|---|---:|
| World | BBC World | 27 |
| World | The Guardian | 45 |
| World | Al Jazeera | 25 |
| World | Deutsche Welle | 142 |
| World | France 24 | 24 |
| World | NPR | 10 |
| World | Sky News | 10 |
| Sport | BBC Sport | 55 |
| Sport | Sky Sports | 20 |
| Sport | ESPN | 28 |
| Sport | The Guardian Sport | 48 |
| Tech & Science | Ars Technica | 20 |
| Tech & Science | The Verge | 10 |
| Tech & Science | WIRED | 50 |
| Tech & Science | TechCrunch | 20 |
| Spain & Balearics | BBC Mundo | 34 |
| Spain & Balearics | El País | 144 |
| Spain & Balearics | Última Hora | 40 |

| Category key | Selected stories | Distinct publishers |
|---|---:|---:|
| `world` | 10 | 6 |
| `sport` | 8 | 4 |
| `tech_science` | 8 | 4 |
| `spanish_news` | 6 | 3 |

No feeds failed or returned empty during this run. The lower story counts in
Sport, Tech & Science, and Spain & Balearics result from duplicate removal and
the maximum-two-stories-per-publisher rule.

## Compatibility

The updater preserves the existing `world`, `sport`, `tech_science`, and
`spanish_news` keys, the existing story fields, and the existing weather
object. `index.html` and the GitHub Actions schedule were not changed.
