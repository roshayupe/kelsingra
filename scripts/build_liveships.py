"""Render the two static Liveship Traders galleries from their shared catalogue."""

import json
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CATALOGUE = ROOT / "catalogue" / "liveships.json"
GROUPS = ("ships", "characters", "pairs", "scenes")


def options(items):
    return "\n".join(
        f'              <option value="{escape(value)}">{escape(label)}</option>'
        for value, label in items
    )


def field(key, label, default, items, match=None):
    matching = f' data-match="{match}"' if match else ""
    return f'''          <label for="collection-{key}">
            {escape(label)}
            <select name="{key}" id="collection-{key}"{matching}>
              <option value="">{escape(default)}</option>
{options(items)}
            </select>
          </label>'''


def render_card(work, language, base):
    category, stem = work["category"], work["stem"]
    asset = f"assets/liveships/{category}/{stem}"
    ships = work["ships"][:1] if category == "scenes" else work["ships"]
    ship_tags = escape(" ".join(ships))
    character_tags = escape(" ".join(work["characters"]))
    book = escape(work.get("book", ""))
    width, height = work["thumb_size"]
    heading = "h4" if category == "scenes" else "h3"
    sources = [
        f'<a href="{escape(source["url"])}">{escape(source["label"][language])}</a>'
        for source in work.get("sources", [])
    ]
    source_row = (
        '\n            <p class="card-source">' + " ".join(sources) + "</p>" if sources else ""
    )
    return f'''          <article class="card" id="{escape(stem)}" data-collection-item data-ships="{ship_tags}" data-characters="{character_tags}" data-book="{book}">
            <a class="card-link" href="{base}{asset}.webp" data-gallery-link>
              <div class="card-image">
                <img src="{base}{asset}-thumb.webp" width="{width}" height="{height}" alt="{escape(work["alt"][language])}" loading="lazy" decoding="async">
              </div>
              <div class="card-copy">
                <p class="card-detail">{escape(work["detail"][language])}</p>
                <{heading}>{escape(work["title"][language])}</{heading}>
                <span class="card-open" aria-hidden="true">↗</span>
              </div>
            </a>{source_row}
          </article>'''


def render_grid(works, layout, language, base):
    cards = "\n".join(render_card(work, language, base) for work in works)
    return f'''        <div class="cards {layout}" data-gallery-group>
{cards}
        </div>'''


def render_scene_series(works, ship, title, language, base):
    scenes = [work for work in works if work["ships"][0] == ship]
    if not scenes:
        return ""
    scenes.sort(key=lambda work: work.get("sequence", 0))
    grid = render_grid(scenes, "scene-cards", language, base)
    return f'''        <section class="liveship-series" id="liveship-scenes-{ship}" data-collection-series aria-labelledby="liveship-scenes-{ship}-title">
          <h3 id="liveship-scenes-{ship}-title">{escape(title)}</h3>
{grid}
        </section>'''


def render_group(catalogue, group, labels, language, base):
    _, title, description = labels["groups"][group]
    works = [work for work in catalogue["works"] if work["category"] == group]
    if group == "scenes":
        grid = "\n".join(
            render_scene_series(works, ship, names[language], language, base)
            for ship, names in catalogue["ships"].items()
        )
    else:
        layout = "model-cards" if group == "characters" else "scene-cards"
        grid = render_grid(works, layout, language, base)
    return f'''      <section class="rain-wilds-group liveship-group" id="liveship-{group}" data-collection-group="{group}" aria-labelledby="liveship-{group}-title">
        <div class="section-head">
          <h2 id="liveship-{group}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{grid}
      </section>'''


def viewer_markup(language):
    # Reuse the matching locale's viewer to keep controls identical across collections.
    existing = DOCS / ("index.html" if language == "en" else "ru/index.html")
    document = existing.read_text(encoding="utf-8")
    start = document.index('  <dialog class="viewer"')
    end = document.index("</dialog>", start) + len("</dialog>")
    return document[start:end]


def render_page(catalogue, language):
    labels = catalogue["text"][language]
    en = language == "en"
    base = "../" if en else "../../"
    other = "../ru/liveships/" if en else "../../liveships/"
    english = "./" if en else other
    russian = other if en else "./"
    language_switch = (
        f'<span class="language-option" lang="en" aria-current="page">EN</span>\n'
        f'        <a class="language-option" href="{russian}" hreflang="ru" lang="ru" aria-label="Русский" data-language-link>RU</a>'
        if en else
        f'<a class="language-option" href="{english}" hreflang="en" lang="en" aria-label="English" data-language-link>EN</a>\n'
        '        <span class="language-option" lang="ru" aria-current="page">RU</span>'
    )
    navigation = "\n".join(
        f'        <a href="#liveship-{group}" data-collection-link="{group}">{escape(labels["groups"][group][0])}</a>'
        for group in GROUPS
    )

    def localized_ids(key):
        return sorted(((slug, text[language]) for slug, text in catalogue[key].items()), key=lambda item: item[1].casefold())

    fields = "\n".join([
        field("collection", *labels["filters"]["collection"], [(group, labels["groups"][group][1]) for group in GROUPS]),
        field("ship", *labels["filters"]["ship"], localized_ids("ships"), "ships"),
        field("character", *labels["filters"]["character"], localized_ids("characters"), "characters"),
        field("book", *labels["filters"]["book"], localized_ids("books"), "book"),
    ])
    groups = "\n\n".join(
        render_group(catalogue, group, labels, language, base) for group in GROUPS
    )
    hero = f'{base}assets/liveships/{catalogue["hero"]["asset"]}'
    width, height = catalogue["hero"]["size"]
    viewer = viewer_markup(language)
    return f'''<!doctype html>
<!-- Generated from catalogue/liveships.json by scripts/build_liveships.py. -->
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(labels["description"])}">
  <meta name="theme-color" content="#151a1a">
  <title>{escape(labels["project"])} · {escape(labels["title"])}</title>
  <link rel="alternate" hreflang="en" href="{english}">
  <link rel="alternate" hreflang="ru" href="{russian}">
  <link rel="alternate" hreflang="x-default" href="{english}">
  <link rel="stylesheet" href="{base}styles.css?v=10">
  <script src="{base}gallery.js?v=8" defer></script>
</head>
<body id="top">
  <a class="skip-link" href="#liveship-gallery">{escape(labels["jump"])}</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="wordmark" href="../">{escape(labels["project"])}</a>
      <nav class="main-nav" aria-label="{escape(labels["sections_label"])}">
{navigation}
      </nav>
      <nav class="language-nav" aria-label="{escape(labels["language_label"])}">
        {language_switch}
      </nav>
    </div>
    <nav class="wrap world-nav" aria-label="{escape(labels["collections_label"])}">
      <a href="../">{escape(labels["rain_wilds"])}</a>
      <a href="#liveship-gallery" aria-current="page">{escape(labels["title"])}</a>
    </nav>
  </header>

  <main>
    <section class="hero hero-liveships" aria-labelledby="title">
      <img class="hero-image" src="{hero}" width="{width}" height="{height}" fetchpriority="high" alt="">
      <div class="wrap hero-inner">
        <p class="eyebrow">{escape(labels["eyebrow"])}</p>
        <h1 id="title">{escape(labels["title"])}</h1>
        <p class="hero-description">{escape(labels["description"])}</p>
        <div class="hero-actions">
          <a class="button button-primary" href="#liveship-gallery">{escape(labels["browse"])}</a>
          <a class="button button-secondary" href="#liveship-scenes" data-collection-link="scenes">{escape(labels["groups"]["scenes"][1])}</a>
        </div>
      </div>
    </section>

    <section class="wrap gallery-section" id="liveship-gallery" aria-labelledby="liveship-gallery-title" data-collection>
      <div class="section-head">
        <h2 id="liveship-gallery-title">{escape(labels["gallery_title"])}</h2>
      </div>
      <form class="collection-filters" data-collection-form hidden>
        <div class="collection-fields">
{fields}
        </div>
        <div class="collection-status">
          <p class="gallery-count" aria-live="polite" data-collection-count></p>
          <button type="button" data-collection-clear>{escape(labels["clear"])}</button>
        </div>
      </form>
      <p class="collection-empty" data-collection-empty hidden>{escape(labels["empty"])}</p>

{groups}
    </section>
  </main>

  <footer class="site-footer">
    <div class="wrap footer-inner">
      <p>{escape(labels["footer"])}</p>
      <a href="#top">{escape(labels["back"])}</a>
    </div>
  </footer>

{viewer}
</body>
</html>
'''


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    stems = set()
    for work in catalogue["works"]:
        category, stem = work["category"], work["stem"]
        if category not in GROUPS or stem in stems:
            raise ValueError(f"Invalid category or repeated work ID: {category}/{stem}")
        stems.add(stem)
        if not work["ships"] or not set(work["ships"]) <= catalogue["ships"].keys() or not set(work["characters"]) <= catalogue["characters"].keys():
            raise ValueError(f"Unknown filter value for {stem}")
        if work.get("book") and work["book"] not in catalogue["books"]:
            raise ValueError(f"Unknown book for {stem}")
        for suffix in (".webp", "-thumb.webp"):
            asset = DOCS / "assets" / "liveships" / category / (stem + suffix)
            if not asset.is_file():
                raise FileNotFoundError(asset)
    if not (DOCS / "assets" / "liveships" / catalogue["hero"]["asset"]).is_file():
        raise FileNotFoundError(catalogue["hero"]["asset"])
    for language, folder in (("en", DOCS / "liveships"), ("ru", DOCS / "ru" / "liveships")):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(render_page(catalogue, language), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
