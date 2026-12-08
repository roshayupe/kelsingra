"""Render the English and Russian Tawny Man galleries."""

import json
from collections import Counter
from html import escape

from gallery_markup import (
    DOCS, ROOT, field, localized_items, render_book_links, render_card,
    render_grid, render_page, write_pages,
)


SLUG = "tawny-man"
ANCHOR = f"{SLUG}-gallery"
ASSETS = DOCS / "assets" / SLUG
GROUPS = ("characters", "animals", "scenes")
FACETS = {"character": "characters", "animal": "animals"}


def cards(works, language, base, heading, layout):
    entries = []
    for work in works:
        tags = {key: " ".join(work[key]) for key in FACETS.values()}
        tags["book"] = work.get("book", "")
        entries.append(render_card(work, language, f"{base}assets/{SLUG}", tags, heading))
    return render_grid(entries, layout)


def scene_series(works, books, language, base):
    sections = []
    for slug, names in books.items():
        anchor = f"{SLUG}-scenes-{slug}"
        scenes = sorted((work for work in works if work["book"] == slug), key=lambda work: work["chapter"])
        grid = cards(scenes, language, base, "h4", "scene-cards")
        sections.append(f'''        <section class="farseer-series" id="{anchor}" data-collection-series aria-labelledby="{anchor}-title">
          <h3 id="{anchor}-title">{escape(names[language])}</h3>
{grid}
        </section>''')
    return "\n".join(sections)


def collection(catalogue, group, labels, language, base):
    _, title, description = labels["groups"][group]
    works = [work for work in catalogue["works"] if work["category"] == group]
    if group == "scenes":
        content = scene_series(works, catalogue["books"], language, base)
    else:
        layout = "model-cards" if group == "characters" else "scene-cards"
        content = cards(works, language, base, "h3", layout)
    anchor = f"{SLUG}-{group}"
    return f'''      <section class="rain-wilds-group liveship-group" id="{anchor}" data-collection-group="{group}" aria-labelledby="{anchor}-title">
        <div class="section-head">
          <h2 id="{anchor}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{content}
      </section>'''


def render_tawny_man(catalogue, language):
    labels = catalogue["text"][language]
    base = "../" if language == "en" else "../../"
    navigation = "\n".join(
        f'        <a href="#{SLUG}-{group}" data-collection-link="{group}">{escape(labels["groups"][group][0])}</a>'
        for group in GROUPS
    )
    fields = [
        field("collection", *labels["filters"]["collection"], [(group, labels["groups"][group][1]) for group in GROUPS]),
        field("book", *labels["filters"]["book"], [(slug, names[language]) for slug, names in catalogue["books"].items()], "book"),
    ]
    for name, key in FACETS.items():
        fields.append(field(name, *labels["filters"][name], localized_items(catalogue[key], language), key))
    groups = "\n\n".join(collection(catalogue, group, labels, language, base) for group in GROUPS)
    actions = f'''          <a class="button button-primary" href="#{SLUG}-books">{escape(labels["reading_title"])}</a>
          <a class="button button-secondary" href="?collection=characters#{ANCHOR}" data-collection-link="characters">{escape(labels["groups"]["characters"][1])}</a>'''
    return render_page(
        catalogue, language, slug=SLUG, anchor=ANCHOR, navigation=navigation,
        fields="\n".join(fields), groups=groups, actions=actions,
        intro=render_book_links(catalogue["books"], language, ANCHOR, labels["reading_title"], labels["reading_intro"]),
    )


def main():
    catalogue = json.loads((ROOT / "catalogue/tawny-man.json").read_text(encoding="utf-8"))
    works = catalogue["works"]
    if len({work["stem"] for work in works}) != len(works):
        raise ValueError("Repeated Tawny Man card")
    counts = Counter(work["book"] for work in works if work["category"] == "scenes")
    if counts != dict.fromkeys(catalogue["books"], 15):
        raise ValueError(f"Expected fifteen scenes per novel, got {counts}")
    if not (ASSETS / catalogue["hero"]["asset"]).is_file():
        raise FileNotFoundError(catalogue["hero"]["asset"])
    for work in works:
        if work["category"] not in GROUPS:
            raise ValueError(f"Unknown collection for {work['stem']}")
        for key in FACETS.values():
            if not set(work[key]) <= catalogue[key].keys():
                raise ValueError(f"Unknown {key} filter for {work['stem']}")
        for suffix in (".webp", "-thumb.webp"):
            image = ASSETS / work["category"] / (work["stem"] + suffix)
            if not image.is_file():
                raise FileNotFoundError(image)
    write_pages(catalogue, SLUG, render_tawny_man)


if __name__ == "__main__":
    main()
