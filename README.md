# The Archives of Avalor

The **player-facing Scholar's Edition of the World of Avalor** — a static, illustrated fantasy encyclopedia published on GitHub Pages. It is not a DM repository or a transcription of secret campaign material.

**Live site / Archive Home:** https://yoshi3309.github.io/avalor-wiki/

**Start Here (new readers):** https://yoshi3309.github.io/avalor-wiki/start/

**Content editor:** https://app.pagescms.org/ (repository: yoshi3309/avalor-wiki)


**Publication history:** [Public Canon Release Log](docs/CANON_PUBLIC_RELEASE_LOG.md). Editorial intake and Keeper materials should be maintained privately; only approved player-facing records belong in this repository.

## What's inside?

The repository contains **more than 140 public encyclopedia articles** across five collections, alongside curated illustrations and historical exhibits. The exact totals change as editors publish new material.

| Explore | URL | Purpose |
|---|---|---|
| Archivist's Welcome | /start/ | Four introductory pathways for new readers |
| Archive Home | / | Main archive entrance for regular readers |
| Encyclopedia | /articles/ | Discover and search public records |
| Living Chronicle | /chronicle/ | 18 historically qualified entries |
| Podcast Hall | /podcast/ | The History of Avalor, Portraits, The Misfits Managed, and published specials |
| Royal Gazette | /gazette/ | Dated source-linked editorial circulars |
| Interactive Atlas | /map/ | Approved public map pins, regions, and landmarks |
| Atlas Through Time | /map/#atlas-history | Six documented geographic links to Chronicle events |
| Connections Explorer | /connections/ | Curated, source-backed relationships |
| Character Comparison Dossiers | /compare/ | 17 reviewed people, with cited facts and shareable comparisons |
| Reading Journeys | /journeys/ | Curated reading sequences |
| Illustration Gallery | /gallery/ | Public character artwork and landscape exhibits |
| Historical Exhibits | /exhibits/ | Five explicitly modern editorial reconstructions |
| My Reading Desk | /reading-desk/ | Browser-local bookmarks and progress |

Additional features include responsive WebP artwork, preserved originals in the CMS repository, Discord preview cards for published pages, the search command (Cmd/Ctrl + K), chapter navigation, and reading comfort settings for font size, typeface, contrast, and motion.

## Edit public material through Pages CMS

Sign in to [Pages CMS](https://app.pagescms.org/), open **yoshi3309/avalor-wiki**, and choose an editorial collection. Saving creates a GitHub commit and triggers publishing checks.

- **Articles:** Source Markdown is under content/articles/. Use unique lowercase-hyphenated filenames. Supply a public title, category, summary, provenance, and body. Markdown links and public wiki links support named articles and chapter headings.
- **Illustrations:** Upload only approved public JPG, PNG, or WebP files to assets/uploads through Pages CMS. Provide meaningful alternative text. WebP previews are regenerated automatically. Original uploads remain intact in GitHub and Pages CMS, but the published website ships optimized artwork instead; the official high-detail map remains available in full resolution.
- **Welcome banner:** In Pages CMS open **Welcome page hero banner** (a single settings file), choose/upload an approved wide image, optionally choose its horizontal crop, and Save. This updates the Start Here hero at /start/ without editing CSS. The previous skyline illustration remains if the image field is empty. Keep upload files around 3 MB or less; the site preserves a legible text overlay.
- **Atlas:** data/avalor-map.yml is editable under Map settings & locations. Open /map/?edit=1 to preview positions, then copy both X and Y into Pages CMS and save. Clicking the map alone does NOT publish coordinates. Never invent a marker position for convenience.
- **Gallery:** Records under content/gallery/ include title, collection, caption, image, and related sources. Renaming an artwork does not automatically change its gallery collection; update that field separately.
- **Podcast episodes:** In Pages CMS, choose **Podcast series settings** to update the show cover and description, then the relevant podcast collection to add a reviewed release. Keep a stable lowercase-hyphenated ID, select its series, enter the chronological number (required for History; optional for Portraits and Specials), date, actual runtime and full public episode description. Assign the same volume number to each History episode in a volume; use the established title or leave it blank to inherit it, and optionally a short library title. Use the bare volume name (e.g. The Age of Founders); a matching 'Volume 1:' prefix is accepted automatically. Older 'Volume N: Volume title - Episode title' records group automatically; unnumbered series appear as their own collection. Keep episode numbers unique across the whole series, except that The Misfits Managed restarts numbering each season. The library uses one cover per volume and native audio controls; listeners can search, sort, filter, and opt into continuous playback. Playback position is stored only on the listener's device. Enter a separate optional link preview title and short link preview description for Discord/iMessage and the generated social card. If left blank, the page title and full synopsis excerpt are used; the episode body always uses the full description. Upload a square approved episode cover and enter alt text, or inherit the series cover. Upload the final compressed MP3/M4A in `assets/uploads/podcast/` (the editor opens that folder), or use a stable direct public HTTPS audio URL instead of an upload. Include optional public show notes, reviewed transcript and related article slugs, then set Published true. Each release automatically receives a dedicated `/podcast/<id>/` URL, native playback, a share link, and a 1200×630 social image using the episode cover. The latest release appears first, and linked encyclopedia articles point back to the episode.
- **Podcast storage and approvals:** The public repository and all uploaded audio/images are visible even when an episode is not published. Keep recording drafts, master scripts, private notes, unreleased episodes and unapproved artwork elsewhere. Use compressed audio (for example 128 kbps MP3) to stay within the editor's configured 60 MB file limit and the site's existing total size guard. Prefer externally hosted direct audio URLs for large files or as the collection grows; check that the URL is public, serves audio and allows seeking. The wiki provides the listening experience and link previews; it does not yet submit or syndicate a feed to podcast directories.
- **Royal Gazette:** Edit issues in content/gazette/ via Pages CMS. Publication dates are editorial and do not date in-world events. Set published true only when reviewed; every dispatch must link to an existing public article.
- **Historical exhibits:** Records under content/exhibits/ are labeled editorial reconstructions. Do not claim their wording, parchment, or modern archive crest are genuine recovered manuscripts.
- **Historical and comparison datasets:** Source-controlled YAML under data/ requires valid public article IDs and, where applicable, verified chapter anchors.


## NotebookLM: complete public source edition

Adding only the Archive Home URL to NotebookLM does **not** import linked biographies.
The build now publishes five **text-only, public-lore-only** source pages at
[`/notebooklm/`](https://yoshi3309.github.io/avalor-wiki/notebooklm/),
one for each encyclopedia collection:

- `https://yoshi3309.github.io/avalor-wiki/notebooklm/people-legends/`
- `https://yoshi3309.github.io/avalor-wiki/notebooklm/kingdoms-places/`
- `https://yoshi3309.github.io/avalor-wiki/notebooklm/organizations-factions/`
- `https://yoshi3309.github.io/avalor-wiki/notebooklm/history-chronicles/`
- `https://yoshi3309.github.io/avalor-wiki/notebooklm/faith-magic-cosmology/`

In NotebookLM, use **Add source → Website** for each of these five URLs.
If a very long category cannot be imported as one URL, use the individual
published biography URL or a smaller curated source instead. The export
does not guarantee search-engine indexing, and does not require Google to
index each article for NotebookLM to read the supplied source URL.

Each edition includes article headings and original canonical URLs, is
regenerated from the **published public search index** during each build,
and is marked `noindex` to prevent duplicated content in search engines.
It does not include secret Keeper notes, private histories or unpublished drafts.

The ordinary encyclopedia already has per-article canonical URLs and a
generated sitemap plus `robots.txt`. Search engines decide when or whether
to index them. The site's sitemap is at
`https://yoshi3309.github.io/avalor-wiki/sitemap.xml`.

## Preview locally

Requires Python 3.12. Install the requirements from requirements.txt, build with Python, then serve _site with any static HTTP server. Example commands:

    python -m pip install -r requirements.txt
    python build.py
    python tests/check_site_quality.py
    python -m http.server 8000 --directory _site

Then visit http://localhost:8000/. No paid hosting or local database is required. The build writes _site/sitemap.xml, _site/quality-report.json, and _site/media-report.json.

To reproduce the complete publishing checks, follow [.github/workflows/publish.yml](.github/workflows/publish.yml). The workflow validates public canon, internal links and chapter anchors, generated HTML, image alternative text, previews, historical references, and accessibility smoke checks.

## Search engine and quality safeguards

Each build creates a canonical sitemap at /sitemap.xml and a robots.txt sitemap pointer. Retired articles remain accessible through redirects but are excluded from the sitemap.

The build's quality report checks actual generated pages and references: local links, destination chapters, resources, duplicate IDs, missing image alt attributes and top-level headings. The publishing test fails if unresolved issues remain. Off-site links are not fetched and require separate human verification.

The site audit is **not** a formal WCAG certification, an automated screen-reader test, or a guarantee of live mobile speed. Manually test iPhone Safari, Android Chrome, keyboard navigation, high browser zoom and assistive technology after major visual changes.

## GitHub Pages and domain notes

This repository publishes to https://yoshi3309.github.io/avalor-wiki/ through GitHub Actions.

The builder uses that actual HTTPS base for canonical links, sitemap entries, and absolute Discord preview image URLs. If the site moves to a custom domain, configure AVALOR_SITE_URL to match the **real deployed HTTPS address**, and test the deployment and crawler metadata. Do not merely change URLs in documentation.

Discord can cache older link previews. Curated paired comparisons have independent preview cards; arbitrary selector combinations use the general comparison-page image.

## Non-negotiable canon and privacy boundary

**Everything committed to this public repository can be viewed by players.** That includes all source Markdown and YAML, images, datasets, generated HTML, and search metadata. Hiding an entry in the interface does not keep it secret in GitHub.

Keep Master Canon Bibles, Keeper volumes, private encounters, undisclosed lore, secret maps, unreleased character art, and future campaign plans in a **separate private repository or local folder**. Never publish DM-only information in public-source metadata.

Do not invent missing genealogies, personal relationships, ancient political borders, exact historical event locations, fake document provenance, character abilities, dates, or map coordinates just to populate an interactive feature.

## Operating cost

The public site is static and does not need a database, paid CDN, account system or purchased domain. GitHub Pages is publicly accessible and does not provide private player-only access through a public repository. Pages CMS is a third-party service; review its current access permissions and pricing before granting repository access.


### Podcast Hall

The public `/podcast/` hub links to `/podcast/history/`, `/podcast/portraits/` and `/podcast/misfits-managed/`. Published episode URLs remain `/podcast/<id>/`. Use the History & legacy collection for existing records, the Portraits collection for character profiles, and The Misfits Managed collection for campaign commentary. The latter restarts episode numbering in each season (season 1 is Escape from Blackwater Bay). Existing History volumes inherit their established titles when the repeated title field is omitted; a new volume requires its title. Keep all scripts, production notes and Keeper-only material outside the public repository. The Hall never renders unpublished episodes. Browser-local playback progress remains available across the new pages.

Permanent cover artwork is managed under **Podcast series settings**: each main show cover appears on the Hall and its series landing page. Episode artwork remains separate and takes priority for individual episodes and volume/season artwork. Upload approved square artwork only.
