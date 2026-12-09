"""Render the reading order and Farseer gallery in English and Russian."""

import json
from html import escape
from gallery_markup import DOCS, ROOT, field, localized_items, render_card, render_grid, render_page, write_pages


SLUG = "farseer"
CATALOGUE = ROOT / "catalogue" / f"{SLUG}.json"
GROUPS = ("places", "characters", "scenes")
EXTERNAL_GALLERIES = {
    "liveships": "liveship-gallery",
    "tawny-man": "tawny-man-gallery",
    "rain-wilds": "rain-wild-chronicles-gallery",
    "fitz-fool": "fitz-fool-gallery",
}


def render_reading_order(catalogue, language):
    labels = catalogue["text"][language]
    cycles = []
    for cycle in catalogue["cycles"]:
        title = escape(cycle["title"][language])
        if "href" in cycle:
            title = f'<a href="{cycle["href"]}">{title}</a>'
        books = []
        for slug in cycle["books"]:
            name = escape(catalogue["books"][slug][language])
            if cycle["id"] == SLUG:
                name = f'<a href="?collection=scenes&amp;book={slug}#farseer-gallery">{name}</a>'
            elif gallery := EXTERNAL_GALLERIES.get(cycle["id"]):
                name = f'<a href="{cycle["href"]}?collection=scenes&amp;book={slug}#{gallery}">{name}</a>'
            books.append(f"            <li>{name}</li>")
        book_list = "\n".join(books)
        cycles.append(f'''        <li class="reading-cycle" id="reading-{cycle["id"]}">
          <h3>{title}</h3>
          <ol>
{book_list}
          </ol>
        </li>''')
    cycle_list = "\n".join(cycles)
    source = catalogue["reading_source"]
    return f'''
    <section class="wrap reading-order" id="reading-order" aria-labelledby="reading-order-title">
      <div class="section-head">
        <h2 id="reading-order-title">{escape(labels["reading_title"])}</h2>
        <p>{escape(labels["reading_intro"])}</p>
      </div>
      <ol class="reading-cycles">
{cycle_list}
      </ol>
      <p class="reading-note">{escape(labels["reading_note"])} <a href="{escape(source["url"])}">{escape(source["label"][language])}</a></p>
    </section>'''


def farseer_grid(works, layout, language, base, heading):
    cards = []
    for work in sorted(works, key=lambda item: item["sequence"]):
        tags = {
            "place": work["place"],
            "characters": " ".join(work["characters"]),
            "book": work["book"],
        }
        cards.append(render_card(work, language, f"{base}assets/{SLUG}", tags, heading))
    return render_grid(cards, layout)


def render_scene_series(works, slug, name, language, base):
    grid = farseer_grid(works, "scene-cards", language, base, "h4")
    anchor = f"farseer-scenes-{slug}"
    return f'''        <section class="farseer-series" id="{anchor}" data-collection-series aria-labelledby="{anchor}-title">
          <h3 id="{anchor}-title">{escape(name)}</h3>
{grid}
        </section>'''


def render_group(catalogue, group, labels, language, base):
    _, title, description = labels["groups"][group]
    works = [work for work in catalogue["works"] if work["category"] == group]
    if group == "scenes":
        grid = "\n".join(
            render_scene_series(
                [work for work in works if work["book"] == slug],
                slug, catalogue["books"][slug][language], language, base,
            )
            for slug in catalogue["cycles"][0]["books"]
        )
    else:
        layout = "model-cards" if group == "characters" else "scene-cards"
        grid = farseer_grid(works, layout, language, base, "h3")
    return f'''      <section class="rain-wilds-group farseer-group" id="farseer-{group}" data-collection-group="{group}" aria-labelledby="farseer-{group}-title">
        <div class="section-head">
          <h2 id="farseer-{group}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{grid}
      </section>'''


def render_farseer(catalogue, language):
    labels = catalogue["text"][language]
    base = "../" if language == "en" else "../../"
    navigation = "\n".join(
        f'        <a href="#farseer-{group}" data-collection-link="{group}">{escape(labels["groups"][group][0])}</a>'
        for group in GROUPS
    )
    book_options = [(slug, catalogue["books"][slug][language]) for slug in catalogue["cycles"][0]["books"]]
    fields = "\n".join([
        field("collection", *labels["filters"]["collection"], [(group, labels["groups"][group][1]) for group in GROUPS]),
        field("place", *labels["filters"]["place"], localized_items(catalogue["places"], language), "place"),
        field("character", *labels["filters"]["character"], localized_items(catalogue["characters"], language), "characters"),
        field("book", *labels["filters"]["book"], book_options, "book"),
    ])
    groups = "\n\n".join(render_group(catalogue, group, labels, language, base) for group in GROUPS)
    actions = f'''          <a class="button button-primary" href="#reading-order">{escape(labels["reading_title"])}</a>
          <a class="button button-secondary" href="#farseer-gallery">{escape(labels["browse"])}</a>'''
    return render_page(
        catalogue, language, slug=SLUG, anchor="farseer-gallery",
        navigation=navigation, fields=fields, groups=groups, actions=actions,
        intro=render_reading_order(catalogue, language), book_filter_all=True,
    )


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    assets = DOCS / "assets" / SLUG
    farseer_books = set(catalogue["cycles"][0]["books"])
    used = set()
    for work in catalogue["works"]:
        group, stem = work["category"], work["stem"]
        if group not in GROUPS or stem in used or work["book"] not in farseer_books:
            raise ValueError(f"Invalid category, book or repeated work ID: {group}/{stem}")
        used.add(stem)
        if work["place"] and work["place"] not in catalogue["places"]:
            raise ValueError(f"Unknown place for {stem}")
        if not set(work["characters"]) <= catalogue["characters"].keys():
            raise ValueError(f"Unknown character for {stem}")
        for suffix in (".webp", "-thumb.webp"):
            asset = assets / group / (stem + suffix)
            if not asset.is_file():
                raise FileNotFoundError(asset)
    hero = assets / catalogue["hero"]["asset"]
    if not hero.is_file():
        raise FileNotFoundError(hero)
    write_pages(catalogue, SLUG, render_farseer)


if __name__ == "__main__":
    main()
