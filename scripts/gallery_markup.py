"""Shared markup for the bilingual site."""

import json
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SITE_NAME = {"en": "Realm of the Elderlings", "ru": "Мир Элдерлингов"}
STYLE_VERSION = 19
SCRIPT_VERSION = 13
READING_ORDER = json.loads((ROOT / "catalogue/reading-order.json").read_text(encoding="utf-8"))
DIRECTORY = {
    "reading-order/": {"en": "Reading order", "ru": "Порядок чтения"},
    "objects/": {"en": "Browse by object", "ru": "По объектам"},
    "site-map/": {"en": "Site map", "ru": "Карта сайта"},
}
STORIES_PATH = "stories/"
STORIES_TITLE = {"en": "Stories", "ru": "Истории"}
STORIES = {
    "": SITE_NAME,
    "sea-serpents/": {"en": "Sea serpents and pirates", "ru": "Морские змеи и пираты"},
    "rain-wild-towns/": {"en": "Rain Wilds Towns", "ru": "Города Дождевых чащоб"},
}


def localized_items(items, language):
    return sorted(
        ((slug, names[language]) for slug, names in items.items()),
        key=lambda item: item[1].casefold(),
    )


def field(key, label, default, items, match=None):
    matching = f' data-match="{match}"' if match else ""
    options = "\n".join(
        f'              <option value="{escape(value)}">{escape(name)}</option>'
        for value, name in items
    )
    return f'''          <label for="collection-{key}">
            {escape(label)}
            <select name="{key}" id="collection-{key}"{matching}>
              <option value="">{escape(default)}</option>
{options}
            </select>
          </label>'''


def render_card(work, language, asset_dir, tags, heading, *, asset=None):
    category, stem = work["category"], work["stem"]
    asset = asset or f"{asset_dir}/{category}/{stem}"
    width, height = work["thumb_size"]
    attributes = "".join(f' data-{key}="{escape(value)}"' for key, value in tags.items())
    sources = [
        f'<a href="{escape(source["url"])}">{escape(source["label"][language])}</a>'
        for source in work.get("sources", [])
    ]
    source_row = (
        '\n            <p class="card-source">' + " ".join(sources) + "</p>" if sources else ""
    )
    description = escape(work["alt"][language])
    card_class = "card"
    image_link_attributes = ""
    picture_label = ""
    player = ""
    video_row = ""
    if video := work.get("video"):
        card_class += " card--video"
        image_link_attributes = f' data-gallery-alt="{description}"'
        video_folder = asset.rsplit("/", 1)[0]
        original_url = escape(f'{video_folder}/{video["file"]}')
        video_url = original_url
        loop_attribute = ""
        original_link = ""
        if loop_file := video.get("loop_file"):
            video_url = escape(f"{video_folder}/{loop_file}")
            loop_attribute = " loop"
            original_label = "Original MP4" if language == "en" else "Исходный MP4"
            original_link = f' <a href="{original_url}">{original_label}</a>'
        clip_width, clip_height = video["size"]
        clip_title = escape(video["title"][language])
        play, view_image, credit = (
            ("Play", "View image", "Generated with Kling AI") if language == "en"
            else ("Смотреть", "Открыть кадр", "Создано в Kling AI")
        )
        credit = escape(video.get("credit", {}).get(language, credit))
        player = f'''
            <div class="card-image card-video" id="{escape(stem)}-video" data-card-player>
              <video controls playsinline{loop_attribute} preload="none" width="{clip_width}" height="{clip_height}" poster="{asset}-thumb.webp" aria-label="{clip_title}">
                <source src="{video_url}" type="video/mp4">
              </video>
              <button class="card-play" type="button" data-card-play aria-label="{play} {clip_title}" hidden>
                <span class="card-play-icon" aria-hidden="true"></span>
              </button>
            </div>'''
        picture_label = f'\n                <span class="card-view-image">{view_image}</span>'
        video_row = f'\n            <p class="card-source"><a href="{video_url}">MP4</a>{original_link} <span>{credit}</span></p>'
        image = ""
    else:
        image = f'''
              <div class="card-image">
                <img src="{asset}-thumb.webp" width="{width}" height="{height}" alt="{description}" loading="lazy" decoding="async">
              </div>'''
    return f'''          <article class="{card_class}" id="{escape(stem)}" data-collection-item{attributes}>{player}
            <a class="card-link" href="{asset}.webp" data-gallery-link{image_link_attributes}>{image}
              <div class="card-copy">
                <p class="card-detail">{escape(work["detail"][language])}</p>
                <{heading}>{escape(work["title"][language])}</{heading}>{picture_label}
                <span class="card-open" aria-hidden="true">↗</span>
              </div>
            </a>{source_row}{video_row}
          </article>'''


def render_grid(cards, layout):
    items = "\n".join(cards)
    return f'''        <div class="cards {layout}" data-gallery-group>
{items}
        </div>'''


def render_book_links(books, language, anchor, title, intro):
    section_id = f"{anchor.removesuffix('-gallery')}-books"
    links = "\n".join(
        f'        <li class="reading-cycle"><a href="?collection=scenes&amp;book={slug}#{anchor}">{escape(names[language])}</a></li>'
        for slug, names in books.items()
    )
    return f'''
    <section class="wrap reading-order" id="{section_id}" aria-labelledby="{section_id}-title">
      <div class="section-head">
        <h2 id="{section_id}-title">{escape(title)}</h2>
        <p>{escape(intro)}</p>
      </div>
      <ol class="reading-cycles">
{links}
      </ol>
    </section>'''


def viewer_markup(language):
    existing = DOCS / ("index.html" if language == "en" else "ru/index.html")
    document = existing.read_text(encoding="utf-8")
    start = document.index('  <dialog class="viewer"')
    end = document.index("</dialog>", start) + len("</dialog>")
    return document[start:end]


def navigation_links(items, language, home, current, indent):
    rows = []
    for route, title in items:
        selected = ' aria-current="page"' if current == route else ""
        rows.append(f'{indent}<a href="{escape(home + route)}"{selected}>{escape(title[language])}</a>')
    return "\n".join(rows)


def render_directory_navigation(language, home, current=""):
    label = "Site directories" if language == "en" else "Указатели сайта"
    links = navigation_links(DIRECTORY.items(), language, home, current, "          ")
    return f'''        <nav class="utility-nav" aria-label="{label}">
{links}
        </nav>'''


def render_site_navigation(language, home, current="", navigation="", sections_label=""):
    sagas = ((cycle["path"] + "/", cycle["title"]) for cycle in READING_ORDER["cycles"])
    primary_label, story_label = (
        ("Main sections", "Story collections") if language == "en" else ("Главные разделы", "Подборки историй")
    )
    books = navigation_links(sagas, language, home, current, "      ")
    story_current = ' aria-current="page"' if current == STORIES_PATH else ""
    if current in STORIES:
        story_current = ' aria-current="location"'
    primary = f'''    <nav class="wrap world-nav" aria-label="{primary_label}">
{books}
      <a class="stories-entry" href="{escape(home + STORIES_PATH)}"{story_current}>{escape(STORIES_TITLE[language])}</a>
    </nav>'''
    rows = [primary]
    if story_current:
        links = navigation_links(STORIES.items(), language, home, current, "      ")
        rows.append(f'''    <nav class="wrap site-subnav story-nav" aria-label="{story_label}">
{links}
    </nav>''')
    if navigation:
        rows.append(f'''    <nav class="wrap site-subnav main-nav" aria-label="{escape(sections_label)}">
{navigation}
    </nav>''')
    return "\n".join(rows)


def render_language_switch(language, english, russian):
    if language == "en":
        return (
            '<span class="language-option" lang="en" aria-current="page">EN</span>\n'
            f'        <a class="language-option" href="{russian}" hreflang="ru" lang="ru" aria-label="Русский" data-language-link>RU</a>'
        )
    return (
        f'<a class="language-option" href="{english}" hreflang="en" lang="en" aria-label="English" data-language-link>EN</a>\n'
        '        <span class="language-option" lang="ru" aria-current="page">RU</span>'
    )


def render_page(catalogue, language, *, slug, anchor, navigation, fields, groups, actions="", intro="",
                book_filter_all=False, build_script=None):
    labels = catalogue["text"][language]
    en = language == "en"
    base = "../" if en else "../../"
    english = "./" if en else f"../../{slug}/"
    russian = f"../ru/{slug}/" if en else "./"
    language_switch = render_language_switch(language, english, russian)
    hero = f'{base}assets/{slug}/{catalogue["hero"]["asset"]}'
    width, height = catalogue["hero"]["size"]
    source = build_script or f'build_{slug.replace("-", "_")}.py'
    viewer = viewer_markup(language)
    directory = render_directory_navigation(language, "../")
    world = render_site_navigation(language, "../", slug + "/", navigation, labels["sections_label"])
    project = escape(SITE_NAME[language])
    book_filter = ' data-book-filter="all"' if book_filter_all else ""
    hero_actions = f'''
        <div class="hero-actions">
{actions}
        </div>''' if actions else ""
    return f'''<!doctype html>
<!-- Generated from catalogue/{slug}.json by scripts/{source}. -->
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(labels["description"])}">
  <meta name="theme-color" content="#151a1a">
  <title>{project} · {escape(labels["title"])}</title>
  <link rel="alternate" hreflang="en" href="{english}">
  <link rel="alternate" hreflang="ru" href="{russian}">
  <link rel="alternate" hreflang="x-default" href="{english}">
  <link rel="stylesheet" href="{base}styles.css?v={STYLE_VERSION}">
  <script src="{base}gallery.js?v={SCRIPT_VERSION}" defer></script>
</head>
<body id="top">
  <a class="skip-link" href="#{anchor}">{escape(labels["jump"])}</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="wordmark" href="../">{project}</a>
      <div class="header-tools">
{directory}
        <nav class="language-nav" aria-label="{escape(labels["language_label"])}">
          {language_switch}
        </nav>
      </div>
    </div>
{world}
  </header>

  <main>
    <section class="hero hero-{slug}" aria-labelledby="title">
      <img class="hero-image" src="{hero}" width="{width}" height="{height}" fetchpriority="high" alt="">
      <div class="wrap hero-inner">
        <p class="eyebrow">{escape(labels["eyebrow"])}</p>
        <h1 id="title">{escape(labels["title"])}</h1>
        <p class="hero-description">{escape(labels["description"])}</p>{hero_actions}
      </div>
    </section>
{intro}

    <section class="wrap gallery-section" id="{anchor}" aria-labelledby="{anchor}-title" data-collection>
      <div class="section-head">
        <h2 id="{anchor}-title">{escape(labels["gallery_title"])}</h2>
      </div>
      <form class="collection-filters" data-collection-form{book_filter} hidden>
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


def write_pages(catalogue, slug, render):
    locales = (("en", DOCS / slug), ("ru", DOCS / "ru" / slug))
    for language, folder in locales:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(render(catalogue, language), encoding="utf-8", newline="\n")
