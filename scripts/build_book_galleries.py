"""Render the Rain Wild Chronicles and Fitz and the Fool book galleries."""

import json
from collections import Counter
from html import escape

from gallery_markup import (
    DOCS, ROOT, field, localized_items, render_book_links, render_card, render_grid,
    render_page, write_pages,
)


SLUGS = ("rain-wild-chronicles", "fitz-fool")
FACETS = {"character": "characters", "animal": "animals", "dragon": "dragons"}


def asset_path(work, slug):
    return work.get("asset", f"{slug}/{work['category']}/{work['stem']}")


def scene_order(work):
    return work["chapter"], work["sequence"]


def cards(works, catalogue, language, base, slug, heading, layout):
    entries = []
    for work in works:
        tags = {"book": work["book"]}
        for key in FACETS.values():
            if key in catalogue:
                tags[key] = " ".join(work.get(key, []))
        asset = f"{base}assets/{asset_path(work, slug)}"
        entries.append(render_card(work, language, f"{base}assets", tags, heading, asset=asset))
    return render_grid(entries, layout)


def render_group(catalogue, group, language, base, slug):
    _, title, description = catalogue["text"][language]["groups"][group]
    works = [work for work in catalogue["works"] if work["category"] == group]
    if group == "scenes":
        series = []
        for book, names in catalogue["books"].items():
            anchor = f"{slug}-scenes-{book}"
            selection = sorted((work for work in works if work["book"] == book), key=scene_order)
            grid = cards(selection, catalogue, language, base, slug, "h4", "scene-cards")
            series.append(f'''        <section class="farseer-series" id="{anchor}" data-collection-series aria-labelledby="{anchor}-title">
          <h3 id="{anchor}-title">{escape(names[language])}</h3>
{grid}
        </section>''')
        grid = "\n".join(series)
    else:
        layout = "model-cards" if group == "characters" else "scene-cards"
        grid = cards(works, catalogue, language, base, slug, "h3", layout)
    anchor = f"{slug}-{group}"
    return f'''      <section class="rain-wilds-group liveship-group" id="{anchor}" data-collection-group="{group}" aria-labelledby="{anchor}-title">
        <div class="section-head">
          <h2 id="{anchor}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{grid}
      </section>'''


def render_gallery(catalogue, language):
    slug = catalogue["slug"]
    labels = catalogue["text"][language]
    base = "../" if language == "en" else "../../"
    anchor = f"{slug}-gallery"
    collections = labels["groups"]
    navigation = [
        f'        <a href="#{slug}-{group}" data-collection-link="{group}">{escape(names[0])}</a>'
        for group, names in collections.items()
    ]
    navigation.extend(f'        <a href="{escape(link["url"])}">{escape(link["label"])}</a>' for link in labels.get("related", []))
    fields = [
        field("collection", *labels["filters"]["collection"], [(group, names[1]) for group, names in collections.items()]),
        field("book", *labels["filters"]["book"], [(book, name[language]) for book, name in catalogue["books"].items()], "book"),
    ]
    for name, key in FACETS.items():
        if key in catalogue:
            fields.append(field(name, *labels["filters"][name], localized_items(catalogue[key], language), key))
    groups = "\n\n".join(render_group(catalogue, group, language, base, slug) for group in collections)
    actions = [f'          <a class="button button-primary" href="#{slug}-books">{escape(labels["reading_title"])}</a>']
    if "characters" in collections:
        actions.append(f'          <a class="button button-secondary" href="?collection=characters#{anchor}" data-collection-link="characters">{escape(collections["characters"][1])}</a>')
    else:
        link = labels["related"][0]
        actions.append(f'          <a class="button button-secondary" href="{escape(link["url"])}">{escape(link["label"])}</a>')
    return render_page(
        catalogue, language, slug=slug, anchor=anchor,
        navigation="\n".join(navigation), fields="\n".join(fields), groups=groups,
        actions="\n".join(actions),
        intro=render_book_links(catalogue["books"], language, anchor, labels["reading_title"], labels["reading_intro"]),
        build_script="build_book_galleries.py",
    )


def validate(catalogue):
    work_ids = set()
    scene_assets = set()
    chapter_positions = set()
    for work in catalogue["works"]:
        stem = work["stem"]
        if stem in work_ids:
            raise ValueError(f"Duplicate work: {stem}")
        work_ids.add(stem)
        for key in FACETS.values():
            if not set(work.get(key, [])) <= catalogue.get(key, {}).keys():
                raise ValueError(f"Unknown {key} for {stem}")
        asset = DOCS / "assets" / asset_path(work, catalogue["slug"])
        if work["category"] == "scenes":
            position = (work["book"], *scene_order(work))
            if position in chapter_positions or asset in scene_assets:
                raise ValueError(f"Repeated scene position or image: {stem}")
            chapter_positions.add(position)
            scene_assets.add(asset)
            if not work.get("sources"):
                raise ValueError(f"Missing book source: {stem}")
        files = [asset.with_suffix(".webp"), asset.with_name(asset.name + "-thumb.webp")]
        if video := work.get("video"):
            files.append(asset.with_name(video["file"]))
        for file in files:
            if not file.is_file():
                raise FileNotFoundError(file)
    counts = Counter(work["book"] for work in catalogue["works"] if work["category"] == "scenes")
    if counts != dict.fromkeys(catalogue["books"], 15):
        raise ValueError(f"Expected fifteen story scenes per book, got {counts}")
    hero = DOCS / "assets" / catalogue["slug"] / catalogue["hero"]["asset"]
    if not hero.is_file():
        raise FileNotFoundError(hero)


def main():
    for slug in SLUGS:
        catalogue = json.loads((ROOT / "catalogue" / f"{slug}.json").read_text(encoding="utf-8"))
        validate(catalogue)
        write_pages(catalogue, slug, render_gallery)


if __name__ == "__main__":
    main()
