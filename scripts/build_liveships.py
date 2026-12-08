"""Render the two static Liveship Traders galleries from their shared catalogue."""

import json
from html import escape
from gallery_markup import DOCS, ROOT, field, localized_items, render_card, render_grid, render_page, write_pages


CATALOGUE = ROOT / "catalogue" / "liveships.json"
SLUG = "liveships"
GROUPS = ("ships", "characters", "pairs", "scenes")


def liveship_grid(works, layout, language, base):
    cards = []
    for work in works:
        ships = work["ships"][:1] if work["category"] == "scenes" else work["ships"]
        tags = {
            "ships": " ".join(ships),
            "characters": " ".join(work["characters"]),
            "book": work.get("book", ""),
        }
        heading = "h4" if work["category"] == "scenes" else "h3"
        cards.append(render_card(work, language, f"{base}assets/{SLUG}", tags, heading))
    return render_grid(cards, layout)


def render_scene_series(works, ship, title, language, base):
    scenes = [work for work in works if work["ships"][0] == ship]
    if not scenes:
        return ""
    scenes.sort(key=lambda work: work.get("sequence", 0))
    grid = liveship_grid(scenes, "scene-cards", language, base)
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
        grid = liveship_grid(works, layout, language, base)
    return f'''      <section class="rain-wilds-group liveship-group" id="liveship-{group}" data-collection-group="{group}" aria-labelledby="liveship-{group}-title">
        <div class="section-head">
          <h2 id="liveship-{group}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{grid}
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
        field("book", *labels["filters"]["book"], localized_items(catalogue["books"], language), "book"),
    ])
    groups = "\n\n".join(render_group(catalogue, group, labels, language, base) for group in GROUPS)
    actions = f"""          <a class="button button-primary" href="#liveship-gallery">{escape(labels["browse"])}</a>
          <a class="button button-secondary" href="#liveship-scenes" data-collection-link="scenes">{escape(labels["groups"]["scenes"][1])}</a>"""
    return render_page(
        catalogue, language, slug=SLUG, anchor="liveship-gallery",
        navigation=navigation, fields=fields, groups=groups, actions=actions,
    )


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
    write_pages(catalogue, SLUG, render_liveships)


if __name__ == "__main__":
    main()
