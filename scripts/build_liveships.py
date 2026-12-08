"""Render the two static Liveship Traders galleries from their shared catalogue."""

import json
from html import escape
from gallery_markup import DOCS, ROOT, field, localized_items, render_card, render_grid, render_page, write_pages


CATALOGUE = ROOT / "catalogue" / "liveships.json"
SLUG = "liveships"
GROUPS = ("ships", "characters", "pairs", "places", "scenes")


def liveship_grid(works, layout, language, base):
    cards = []
    for work in works:
        ships = work["ships"][:1] if work["category"] == "scenes" else work["ships"]
        tags = {
            "ships": " ".join(ships),
            "characters": " ".join(work["characters"]),
        }
        heading = "h4" if work["category"] == "scenes" else "h3"
        if "book_order" in work:
            tags["book"] = work["book"]
            tags["book-order"] = str(work["book_order"])
        cards.append(render_card(work, language, f"{base}assets/{SLUG}", tags, heading))
    return render_grid(cards, layout)


def render_scene_series(slug, title, grid, attributes):
    anchor = f"liveship-scenes-{slug}"
    return f'''        <section class="liveship-series" id="{anchor}" data-collection-series {attributes} aria-labelledby="{anchor}-title">
          <h3 id="{anchor}-title">{escape(title)}</h3>
{grid}
        </section>'''


def render_story_series(catalogue, works, labels, language, base):
    order = {stem: position for stems in catalogue["reading_order"].values() for position, stem in enumerate(stems, 1)}
    by_ship = {}
    for work in works:
        if work["stem"] in order:
            work = {**work, "book_order": order[work["stem"]]}
        ship = work["ships"][0] if work["ships"] else "other"
        by_ship.setdefault(ship, []).append(work)

    series = []
    titles = {slug: names[language] for slug, names in catalogue["ships"].items()}
    titles["other"] = labels["other_scenes"]
    for ship, title in titles.items():
        scenes = sorted(by_ship.get(ship, []), key=lambda work: work["sequence"])
        if scenes:
            grid = liveship_grid(scenes, "scene-cards", language, base)
            series.append(render_scene_series(ship, title, grid, "data-story-original"))
    empty = render_grid([], "scene-cards")
    for slug, names in catalogue["books"].items():
        series.append(render_scene_series(slug, names[language], empty, f'data-story-book="{slug}" hidden'))
    return "\n".join(series)


def render_group(catalogue, group, labels, language, base):
    _, title, description = labels["groups"][group]
    works = [work for work in catalogue["works"] if work["category"] == group]
    if group == "scenes":
        grid = render_story_series(catalogue, works, labels, language, base)
    else:
        layout = "model-cards" if group == "characters" else "scene-cards"
        grid = liveship_grid(works, layout, language, base)
    return f'''      <section class="rain-wilds-group liveship-group" id="liveship-{group}" data-collection-group="{group}" aria-labelledby="liveship-{group}-title">
        <div class="section-head">
          <h2 id="liveship-{group}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{grid}
      </section>'''


def render_books(catalogue, labels, language):
    books = "\n".join(
        f'        <li class="reading-cycle"><a href="?collection=scenes&amp;book={slug}#liveship-gallery">{escape(names[language])}</a></li>'
        for slug, names in catalogue["books"].items()
    )
    return f'''
    <section class="wrap reading-order" id="liveship-books" aria-labelledby="liveship-books-title">
      <div class="section-head">
        <h2 id="liveship-books-title">{escape(labels["reading_title"])}</h2>
        <p>{escape(labels["reading_intro"])}</p>
      </div>
      <ol class="reading-cycles">
{books}
      </ol>
    </section>'''


def render_liveships(catalogue, language):
    labels = catalogue["text"][language]
    base = "../" if language == "en" else "../../"
    navigation = "\n".join(
        f'        <a href="#liveship-{group}" data-collection-link="{group}">{escape(labels["groups"][group][0])}</a>'
        for group in GROUPS
    )
    fields = "\n".join([
        field("collection", *labels["filters"]["collection"], [(group, labels["groups"][group][1]) for group in GROUPS]),
        field("ship", *labels["filters"]["ship"], localized_items(catalogue["ships"], language), "ships"),
        field("character", *labels["filters"]["character"], localized_items(catalogue["characters"], language), "characters"),
        field("book", *labels["filters"]["book"], [(slug, names[language]) for slug, names in catalogue["books"].items()], "book"),
    ])
    groups = "\n\n".join(render_group(catalogue, group, labels, language, base) for group in GROUPS)
    actions = f"""          <a class="button button-primary" href="#liveship-books">{escape(labels["reading_title"])}</a>
          <a class="button button-secondary" href="#liveship-gallery">{escape(labels["browse"])}</a>
          <a class="button button-secondary" href="./vivacia/">{escape(labels["vivacia_model"])}</a>"""
    return render_page(
        catalogue, language, slug=SLUG, anchor="liveship-gallery",
        navigation=navigation, fields=fields, groups=groups, actions=actions,
        intro=render_books(catalogue, labels, language),
    )


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    stems = set()
    scenes = {}
    for work in catalogue["works"]:
        category, stem = work["category"], work["stem"]
        if category not in GROUPS or stem in stems:
            raise ValueError(f"Invalid category or repeated work ID: {category}/{stem}")
        stems.add(stem)
        if ((category in {"ships", "characters", "pairs"} and not work["ships"])
                or not set(work["ships"]) <= catalogue["ships"].keys()
                or not set(work["characters"]) <= catalogue["characters"].keys()):
            raise ValueError(f"Unknown filter value for {stem}")
        if work.get("book") and work["book"] not in catalogue["books"]:
            raise ValueError(f"Unknown book for {stem}")
        if category == "scenes":
            scenes[stem] = work
        for suffix in (".webp", "-thumb.webp"):
            asset = DOCS / "assets" / "liveships" / category / (stem + suffix)
            if not asset.is_file():
                raise FileNotFoundError(asset)
    if not (DOCS / "assets" / "liveships" / catalogue["hero"]["asset"]).is_file():
        raise FileNotFoundError(catalogue["hero"]["asset"])
    for book in catalogue["books"]:
        order = catalogue["reading_order"][book]
        if len(set(order)) != 10 or len(order) != 10:
            raise ValueError(f"Expected ten distinct scenes for {book}")
        chapters = [scenes[stem]["chapter"] for stem in order if stem in scenes and scenes[stem]["book"] == book]
        if len(chapters) != 10 or chapters != sorted(chapters):
            raise ValueError(f"Invalid scene selection or chapter order for {book}")
    write_pages(catalogue, SLUG, render_liveships)


if __name__ == "__main__":
    main()
