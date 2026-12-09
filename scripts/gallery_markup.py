"""Shared markup for the bilingual collection pages."""

from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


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
    video_row = ""
    if video := work.get("video"):
        video_url = escape(f'{asset.rsplit("/", 1)[0]}/{video["file"]}')
        clip_width, clip_height = video["size"]
        clip_title = escape(video["title"][language])
        watch, credit = (
            ("Watch video", "Generated with Kling AI") if language == "en"
            else ("Смотреть ролик", "Создано в Kling AI")
        )
        video_row = f'''
            <details class="card-video" id="{escape(stem)}-video">
              <summary>{watch}</summary>
              <video controls playsinline preload="none" width="{clip_width}" height="{clip_height}" poster="{asset}-thumb.webp" aria-label="{clip_title}">
                <source src="{video_url}" type="video/mp4">
              </video>
              <p class="card-source"><a href="{video_url}">MP4</a> <span>{credit}</span></p>
            </details>'''
    return f'''          <article class="card" id="{escape(stem)}" data-collection-item{attributes}>
            <a class="card-link" href="{asset}.webp" data-gallery-link>
              <div class="card-image">
                <img src="{asset}-thumb.webp" width="{width}" height="{height}" alt="{escape(work["alt"][language])}" loading="lazy" decoding="async">
              </div>
              <div class="card-copy">
                <p class="card-detail">{escape(work["detail"][language])}</p>
                <{heading}>{escape(work["title"][language])}</{heading}>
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


def render_world_nav(language, slug, anchor):
    if language == "en":
        names = ("The Farseer Trilogy", "Liveship Traders", "The Tawny Man", "Rain Wild Chronicles", "Rain Wilds Towns", "Fitz and the Fool")
    else:
        names = ("Сага о Видящих", "Живые корабли", "Шут и убийца", "Хроники Дождевых чащоб", "Города Дождевых чащоб", "Фитц и Шут")
    paths = ("farseer", "liveships", "tawny-man", "rain-wild-chronicles", "rain-wild-towns", "fitz-fool")
    items = []
    for path, name in zip(paths, names):
        if path == slug:
            items.append(f'      <a href="#{anchor}" aria-current="page">{name}</a>')
        else:
            href = f"../{path}/"
            items.append(f'      <a href="{href}">{name}</a>')
    return "\n".join(items)


def render_page(catalogue, language, *, slug, anchor, navigation, fields, groups, actions, intro="",
                book_filter_all=False, build_script=None):
    labels = catalogue["text"][language]
    en = language == "en"
    base = "../" if en else "../../"
    english = "./" if en else f"../../{slug}/"
    russian = f"../ru/{slug}/" if en else "./"
    language_switch = (
        f'<span class="language-option" lang="en" aria-current="page">EN</span>\n'
        f'        <a class="language-option" href="{russian}" hreflang="ru" lang="ru" aria-label="Русский" data-language-link>RU</a>'
        if en else
        f'<a class="language-option" href="{english}" hreflang="en" lang="en" aria-label="English" data-language-link>EN</a>\n'
        '        <span class="language-option" lang="ru" aria-current="page">RU</span>'
    )
    hero = f'{base}assets/{slug}/{catalogue["hero"]["asset"]}'
    width, height = catalogue["hero"]["size"]
    source = build_script or f'build_{slug.replace("-", "_")}.py'
    viewer = viewer_markup(language)
    world = render_world_nav(language, slug, anchor)
    book_filter = ' data-book-filter="all"' if book_filter_all else ""
    return f'''<!doctype html>
<!-- Generated from catalogue/{slug}.json by scripts/{source}. -->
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
  <link rel="stylesheet" href="{base}styles.css?v=15">
  <script src="{base}gallery.js?v=10" defer></script>
</head>
<body id="top">
  <a class="skip-link" href="#{anchor}">{escape(labels["jump"])}</a>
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
{world}
    </nav>
  </header>

  <main>
    <section class="hero hero-{slug}" aria-labelledby="title">
      <img class="hero-image" src="{hero}" width="{width}" height="{height}" fetchpriority="high" alt="">
      <div class="wrap hero-inner">
        <p class="eyebrow">{escape(labels["eyebrow"])}</p>
        <h1 id="title">{escape(labels["title"])}</h1>
        <p class="hero-description">{escape(labels["description"])}</p>
        <div class="hero-actions">
{actions}
        </div>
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
