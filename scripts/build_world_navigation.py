"""Build the site directories and refresh the home navigation in both languages."""

import json
from html import escape
from html.parser import HTMLParser
from pathlib import Path

from gallery_markup import (
    DIRECTORY, DOCS, READING_ORDER, ROOT, SCRIPT_VERSION, SITE_NAME,
    STORIES, STORIES_PATH, STORIES_TITLE, STYLE_VERSION,
    render_directory_navigation, render_language_switch, render_site_navigation, write_pages,
)


HOME_SECTIONS = (
    ("dragon-models", "dragons", {"en": "Dragons", "ru": "Драконы"}),
    ("dragons-with-keepers", "keepers", {"en": "Keepers", "ru": "Хранители"}),
    ("rain-wild-scenes", "scenes", {"en": "Book scenes", "ru": "Сцены"}),
    ("gallery", "", {"en": "Characters", "ru": "Персонажи"}),
)
HOME_STORIES = {
    "scenes": {"en": "Thymara’s story", "ru": "История Тимары"},
    "rapskal-scenes": {"en": "Rapskal’s story", "ru": "История Рабскаля"},
}
STORY_BLURBS = {
    "": {
        "en": "Dragon and keeper models, character studies, and the stories of Thymara and Rapskal.",
        "ru": "Модели драконов, хранителей и других персонажей, а также истории Тимары и Рабскаля.",
    },
    "sea-serpents/": {
        "en": "Sea serpent and ship models alongside encounters from the Liveship Traders trilogy.",
        "ru": "Модели морских змей и кораблей, встречи со змеями и пиратами из «Саги о живых кораблях».",
    },
    "rain-wild-towns/": {
        "en": "Panoramas, residents and book scenes from Trehaug and Cassarick.",
        "ru": "Панорамы, образы жителей и книжные сцены Трехога и Кассарика.",
    },
}
VIVACIA_3D = {"en": "Vivacia in 3D", "ru": "«Проказница» в 3D"}
GALLERY_PREFIX = {"liveships": "liveship", "rain-wild-towns": "town"}

TEXT = {
    "en": {
        "language": "Site language", "back": "Back to top",
        "skip": "Jump to content", "home_sections": "Gallery sections",
        "series": "Book series", "media": "Videos and 3D",
        "home_and_directories": "Home and directories", "directories": "Site directories",
        "rain_wild_gallery": "Rain Wilds gallery", "videos": "Videos", "ship_parts": "Parts of Vivacia",
        "objects_intro": "Find the same place, ship or dragon across the books and galleries.",
        "stories_intro": "Explore illustrated collections by subject, from dragon keepers to the ports of the Rain Wilds.",
        "map_intro": "Find every gallery, each book’s scenes, and related objects, videos and models.",
        "footer": "A fan gallery inspired by Robin Hobb’s books.",
    },
    "ru": {
        "language": "Язык сайта", "back": "Наверх",
        "skip": "К содержанию", "home_sections": "Разделы галереи",
        "series": "Книжные циклы", "media": "Ролики и 3D",
        "home_and_directories": "Главная и указатели", "directories": "Указатели сайта",
        "rain_wild_gallery": "Галерея Дождевых чащоб", "videos": "Ролики", "ship_parts": "Детали «Проказницы»",
        "objects_intro": "Места, корабли и драконы с иллюстрациями из разных книг и галерей.",
        "stories_intro": "Тематические галереи о хранителях драконов, морских путешествиях и городах Дождевых чащоб.",
        "map_intro": "Все галереи, сцены по книгам, указатель объектов, ролики и модели.",
        "footer": "Фанатская галерея по книгам Робин Хобб.",
    },
}


def link(path, title, home="../"):
    return f'<a href="{escape(home + path)}">{escape(title)}</a>'


def link_list(entries):
    return '<ul class="directory-list">\n' + "\n".join(f"          <li>{item}</li>" for item in entries) + "\n        </ul>"


def book_path(cycle, book):
    return f'{cycle["path"]}/?collection=scenes&book={book}#{cycle["gallery"]}'


def render_reading_order(catalogue, language):
    labels = catalogue["text"][language]
    source = catalogue["source"]
    groups = []
    for cycle in catalogue["cycles"]:
        title = link(cycle["path"] + "/", cycle["title"][language])
        books = "\n".join(
            f'            <li>{link(book_path(cycle, book), catalogue["books"][book][language])}</li>'
            for book in cycle["books"]
        )
        groups.append(f'''        <li class="reading-cycle" id="reading-{cycle["path"]}">
          <h2>{title}</h2>
          <ol>
{books}
          </ol>
        </li>''')
    cycles = "\n".join(groups)
    bibliography = f'<a href="{escape(source["url"])}">{escape(source["label"][language])}</a>'
    content = f'''    <ol class="reading-cycles">
{cycles}
    </ol>
    <p class="reading-note">{escape(labels["note"])} {bibliography}</p>'''
    return render_directory(
        language, "reading-order", labels["title"], labels["intro"], content, heading_id="reading-order",
    )


def replace_block(document, name, markup):
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"
    before, remainder = document.split(start, 1)
    _, after = remainder.split(end, 1)
    indentation = before.rsplit("\n", 1)[-1]
    return f"{before}{start}\n{markup}\n{indentation}{end}{after}"


def build_home(language):
    filename = DOCS / ("index.html" if language == "en" else "ru/index.html")
    document = filename.read_text(encoding="utf-8")
    links = []
    for anchor, collection, title in HOME_SECTIONS:
        data = f' data-collection-link="{collection}"' if collection else ""
        links.append(f'        <a href="#{anchor}"{data}>{escape(title[language])}</a>')
    navigation = render_site_navigation(
        language, "./", navigation="\n".join(links), sections_label=TEXT[language]["home_sections"],
    )
    document = replace_block(document, "directory-navigation", render_directory_navigation(language, "./"))
    document = replace_block(document, "site-navigation", navigation)
    filename.write_text(document, encoding="utf-8", newline="\n")


def render_directory(language, slug, title, intro, content, *, heading_id="directory-title"):
    labels = TEXT[language]
    en = language == "en"
    base = "../" if en else "../../"
    english = "./" if en else f"../../{slug}/"
    russian = f"../ru/{slug}/" if en else "./"
    project = escape(SITE_NAME[language])
    language_switch = render_language_switch(language, english, russian)
    directory_navigation = render_directory_navigation(language, "../", slug + "/")
    navigation = render_site_navigation(language, "../", slug + "/")
    return f'''<!doctype html>
<!-- Generated by scripts/build_world_navigation.py. -->
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(intro)}">
  <meta name="theme-color" content="#151a1a">
  <title>{escape(title)} · {project}</title>
  <link rel="alternate" hreflang="en" href="{english}">
  <link rel="alternate" hreflang="ru" href="{russian}">
  <link rel="alternate" hreflang="x-default" href="{english}">
  <link rel="stylesheet" href="{base}styles.css?v={STYLE_VERSION}">
  <script src="{base}gallery.js?v={SCRIPT_VERSION}" defer></script>
</head>
<body id="top">
  <a class="skip-link" href="#content">{labels["skip"]}</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="wordmark" href="../">{project}</a>
      <div class="header-tools">
{directory_navigation}
        <nav class="language-nav" aria-label="{labels["language"]}">
          {language_switch}
        </nav>
      </div>
    </div>
{navigation}
  </header>
  <main class="wrap directory-main" id="content" aria-labelledby="{heading_id}">
    <div class="section-head">
      <h1 id="{heading_id}">{escape(title)}</h1>
      <p>{escape(intro)}</p>
    </div>
{content}
  </main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <p>{labels["footer"]}</p>
      <a href="#top">{labels["back"]}</a>
    </div>
  </footer>
</body>
</html>
'''


def render_stories(stories, language):
    cards = "\n".join(
        f'''      <article class="reading-cycle object-card">
        <h2>{link(path, title[language])}</h2>
        <p>{escape(STORY_BLURBS[path][language])}</p>
      </article>'''
        for path, title in stories.items()
    )
    content = f'''    <div class="directory-grid">
{cards}
    </div>'''
    return render_directory(
        language, STORIES_PATH.rstrip("/"), STORIES_TITLE[language],
        TEXT[language]["stories_intro"], content,
    )


def render_objects(groups, language):
    labels = TEXT[language]
    categories = " ".join(link("#" + group["id"], group["title"][language], "") for group in groups)
    category_nav = f'    <nav class="directory-nav directory-categories" aria-label="{DIRECTORY["objects/"][language]}">{categories}</nav>'
    sections = []
    for group in groups:
        key = escape(group["id"])
        title = escape(group["title"][language])
        cards = []
        for entry in group["objects"]:
            items = link_list(link(item["path"], item["label"][language]) for item in entry["links"])
            cards.append(f'''      <article class="reading-cycle object-card" id="{escape(entry["id"])}">
        <h3>{escape(entry["title"][language])}</h3>
        <p>{escape(entry["description"][language])}</p>
        {items}
      </article>''')
        card_list = "\n".join(cards)
        sections.append(f'''    <section class="directory-section" id="{key}" aria-labelledby="{key}-title">
      <h2 id="{key}-title">{title}</h2>
      <div class="directory-grid">
{card_list}
      </div>
    </section>''')
    return render_directory(
        language, "objects", DIRECTORY["objects/"][language], labels["objects_intro"],
        "\n".join([category_nav, *sections]),
    )


def gallery_section_links(slug, catalogue, language):
    prefix = GALLERY_PREFIX.get(slug, slug)
    return [
        link(f"{slug}/#{prefix}-{section}", names[1])
        for section, names in catalogue["text"][language]["groups"].items()
    ]


def sitemap_section(anchor, heading, cards):
    panels = "\n".join(
        f'''      <section class="reading-cycle sitemap-card">
        <h3>{title}</h3>
        {link_list(items)}
      </section>'''
        for title, items in cards
    )
    return f'''    <section class="directory-section" id="{anchor}" aria-labelledby="{anchor}-title">
      <h2 id="{anchor}-title">{heading}</h2>
      <div class="directory-grid">
{panels}
      </div>
    </section>'''


class HomeVideos(HTMLParser):
    """The home story cards are authored directly in HTML, outside the catalogues."""

    def __init__(self):
        super().__init__()
        self.clips = {}
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-card-player" in attrs:
            self.anchor = attrs["id"]
        elif self.anchor and tag == "video":
            self.title = attrs["aria-label"]
        elif self.anchor and tag == "source":
            path = Path(attrs["src"].split("assets/", 1)[1])
            self.clips[path] = (self.anchor, self.title)
            self.anchor = None


def render_site_map(data, language):
    labels = TEXT[language]
    galleries, groups = data
    home_entries = [link("#rain-wilds", labels["rain_wild_gallery"])]
    home_entries.extend(
        link((f"?collection={collection}" if collection else "") + "#" + anchor, title[language])
        for anchor, collection, title in HOME_SECTIONS
    )
    home_entries.extend(link("#" + anchor, name[language]) for anchor, name in HOME_STORIES.items())
    directories = [(escape(labels["directories"]), [
        link("", SITE_NAME[language]),
        *(link(path, title[language]) for path, title in DIRECTORY.items()),
    ])]

    sagas = []
    for cycle in READING_ORDER["cycles"]:
        slug = cycle["path"]
        book_links = [link(book_path(cycle, book), READING_ORDER["books"][book][language]) for book in cycle["books"]]
        sagas.append((
            link(slug + "/", cycle["title"][language]),
            book_links + gallery_section_links(slug, galleries[slug], language),
        ))

    towns = galleries["rain-wild-towns"]
    town_links = [link(f"rain-wild-towns/?town={slug}#town-gallery", name[language])
                  for slug, name in towns["towns"].items()]
    sea = galleries["sea-serpents"]
    sea_links = gallery_section_links("sea-serpents", sea, language)
    sea_links.extend(
        link(f"sea-serpents/?collection=scenes&book={book}#sea-scenes-{book}", title[language])
        for book, title in sea["books"].items()
    )
    for work in sea["works"]:
        if work["stem"] in {"marietta", "sea-serpent-cocoon", "paragon-two-cocoons"}:
            sea_links.append(link("sea-serpents/#" + work["stem"], work["title"][language]))
    story_links = {
        "": home_entries,
        "sea-serpents/": sea_links,
        "rain-wild-towns/": town_links + gallery_section_links("rain-wild-towns", towns, language),
    }
    themed = [(link(path, title[language]), story_links[path]) for path, title in STORIES.items()]

    media = [(link("liveships/vivacia/", VIVACIA_3D[language]), [
        link("liveships/vivacia/#parts-title", labels["ship_parts"]),
    ])]
    # List shared clips only once, preferring the book gallery over the home page.
    seen = set()
    for slug, catalogue in galleries.items():
        entries = []
        for work in catalogue["works"]:
            video = work.get("video")
            if not video:
                continue
            image = work.get("asset", f'{slug}/{work["category"]}/{work["stem"]}')
            path = Path(image).with_name(video["file"])
            if path not in seen:
                seen.add(path)
                entries.append(link(f'{slug}/#{work["stem"]}-video', video["title"][language]))
        if entries:
            media.append((link(slug + "/", catalogue["text"][language]["title"]), entries))

    home = HomeVideos()
    home.feed((DOCS / ("ru/index.html" if language == "ru" else "index.html")).read_text(encoding="utf-8"))
    extra = [link("#" + anchor, title) for path, (anchor, title) in home.clips.items() if path not in seen]
    if extra:
        media.append((link("", SITE_NAME[language]), extra))

    objects = [
        (link("objects/#" + group["id"], group["title"][language]),
         [link("objects/#" + entry["id"], entry["title"][language]) for entry in group["objects"]])
        for group in groups
    ]
    content = "\n".join([
        sitemap_section("home-and-directories", escape(labels["home_and_directories"]), directories),
        sitemap_section("book-series", escape(labels["series"]), sagas),
        sitemap_section("themed-collections", link(STORIES_PATH, STORIES_TITLE[language]), themed),
        sitemap_section("media", escape(labels["media"]), media),
        sitemap_section("object-index", link("objects/", DIRECTORY["objects/"][language]), objects),
    ])
    return render_directory(language, "site-map", DIRECTORY["site-map/"][language], labels["map_intro"], content)


def main():
    objects = json.loads((ROOT / "catalogue/world-objects.json").read_text(encoding="utf-8"))
    galleries = {
        slug: json.loads((ROOT / f"catalogue/{slug}.json").read_text(encoding="utf-8"))
        for slug in [*(cycle["path"] for cycle in READING_ORDER["cycles"]), "rain-wild-towns", "sea-serpents"]
    }
    for language in ("en", "ru"):
        build_home(language)
    write_pages(STORIES, STORIES_PATH.rstrip("/"), render_stories)
    write_pages(READING_ORDER, "reading-order", render_reading_order)
    write_pages(objects, "objects", render_objects)
    write_pages((galleries, objects), "site-map", render_site_map)


if __name__ == "__main__":
    main()
