"""Render the Trehaug and Cassarick gallery in both languages."""

import json
from html import escape
from gallery_markup import DOCS, ROOT, field, localized_items, render_card, render_grid, render_page, write_pages


SLUG = "rain-wild-towns"
CATALOGUE = ROOT / "catalogue" / f"{SLUG}.json"
GROUPS = ("panoramas", "characters", "scenes")


def render_town_series(works, group, town, name, language, base):
    title_id = f"town-{group}-{town}"
    cards = []
    for work in sorted(works, key=lambda item: item.get("sequence", 0)):
        tags = {
            "town": town,
            "characters": " ".join(work["characters"]),
            "book": work.get("book") or "",
        }
        cards.append(render_card(work, language, f"{base}assets/{SLUG}", tags, "h4"))
    layout = "model-cards town-portraits" if group == "characters" else "scene-cards"
    grid = render_grid(cards, layout)
    return f'''        <section class="town-series" id="{title_id}" data-collection-series aria-labelledby="{title_id}-title">
          <h3 id="{title_id}-title">{escape(name)}</h3>
{grid}
        </section>'''


def render_group(catalogue, group, labels, language, base):
    _, title, description = labels["groups"][group]
    series = []
    for town, names in catalogue["towns"].items():
        works = [work for work in catalogue["works"] if work["town"] == town and work["category"] == group]
        if works:
            series.append(render_town_series(works, group, town, names[language], language, base))
    sections = "\n".join(series)
    return f'''      <section class="rain-wilds-group town-group" id="town-{group}" data-collection-group="{group}" aria-labelledby="town-{group}-title">
        <div class="section-head">
          <h2 id="town-{group}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{sections}
      </section>'''


def render_towns(catalogue, language):
    labels = catalogue["text"][language]
    base = "../" if language == "en" else "../../"
    navigation = "\n".join(
        f'        <a href="#town-{group}" data-collection-link="{group}">{escape(labels["groups"][group][0])}</a>'
        for group in GROUPS
    )
    scene_books = {work.get("book") for work in catalogue["works"] if work["category"] == "scenes"}
    books = {slug: names for slug, names in catalogue["books"].items() if slug in scene_books}
    fields = "\n".join([
        field("collection", *labels["filters"]["collection"], [(group, labels["groups"][group][1]) for group in GROUPS]),
        field("town", *labels["filters"]["town"], localized_items(catalogue["towns"], language), "town"),
        field("character", *labels["filters"]["character"], localized_items(catalogue["characters"], language), "characters"),
        field("book", *labels["filters"]["book"], localized_items(books, language), "book"),
    ])
    groups = "\n\n".join(render_group(catalogue, group, labels, language, base) for group in GROUPS)
    actions = "\n".join(
        f'          <a class="button button-{style}" href="?town={town}#town-gallery">{escape(names[language])}</a>'
        for style, (town, names) in zip(("primary", "secondary"), catalogue["towns"].items())
    )
    return render_page(
        catalogue, language, slug=SLUG, anchor="town-gallery",
        navigation=navigation, fields=fields, groups=groups, actions=actions,
    )


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    assets = DOCS / "assets" / SLUG
    used = set()
    for work in catalogue["works"]:
        group, stem = work["category"], work["stem"]
        if group not in GROUPS or stem in used or work["town"] not in catalogue["towns"]:
            raise ValueError(f"Invalid category, town or repeated work ID: {group}/{stem}")
        used.add(stem)
        if not set(work["characters"]) <= catalogue["characters"].keys():
            raise ValueError(f"Unknown character for {stem}")
        if work.get("book") and work["book"] not in catalogue["books"]:
            raise ValueError(f"Unknown book for {stem}")
        for suffix in (".webp", "-thumb.webp"):
            asset = assets / group / (stem + suffix)
            if not asset.is_file():
                raise FileNotFoundError(asset)
        if video := work.get("video"):
            video_asset = assets / group / video["file"]
            if not video_asset.is_file():
                raise FileNotFoundError(video_asset)
    hero = assets / catalogue["hero"]["asset"]
    if not hero.is_file():
        raise FileNotFoundError(hero)
    write_pages(catalogue, SLUG, render_towns)


if __name__ == "__main__":
    main()
