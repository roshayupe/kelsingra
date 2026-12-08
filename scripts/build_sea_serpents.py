"""Render the bilingual sea serpent and pirate gallery."""

import json
from collections import Counter
from html import escape

from gallery_markup import DOCS, ROOT, field, localized_items, render_book_links, render_card, render_grid, render_page, write_pages


SLUG = "sea-serpents"
ASSETS = DOCS / "assets" / SLUG
COLLECTIONS = ("serpents", "ships", "scenes")


def cards(works, language, base, heading):
    entries = []
    for work in works:
        tags = {key: " ".join(work[key]) for key in ("characters", "ships", "serpents", "themes")}
        tags["book"] = work.get("book", "")
        entries.append(render_card(work, language, f"{base}assets/{SLUG}", tags, heading))
    return render_grid(entries, "scene-cards")


def book_series(works, books, language, base):
    sections = []
    for book, names in books.items():
        anchor = f"sea-scenes-{book}"
        scenes = [work for work in works if work["book"] == book]
        grid = cards(scenes, language, base, "h4")
        sections.append(f'''        <section class="liveship-series" id="{anchor}" data-collection-series aria-labelledby="{anchor}-title">
          <h3 id="{anchor}-title">{escape(names[language])}</h3>
{grid}
        </section>''')
    return "\n".join(sections)


def section(catalogue, group, labels, language, base):
    _, title, description = labels["groups"][group]
    category = "sea-scenes" if group == "scenes" else group
    works = [work for work in catalogue["works"] if work["category"] == category]
    grid = book_series(works, catalogue["books"], language, base) if group == "scenes" else cards(works, language, base, "h3")
    anchor = f"{SLUG}-{group}"
    return f'''      <section class="rain-wilds-group liveship-group" id="{anchor}" data-collection-group="{group}" aria-labelledby="{anchor}-title">
        <div class="section-head">
          <h2 id="{anchor}-title">{escape(title)}</h2>
          <p>{escape(description)}</p>
        </div>
{grid}
      </section>'''


def render_sea_serpents(catalogue, language):
    labels = catalogue["text"][language]
    base = "../" if language == "en" else "../../"
    anchor = f"{SLUG}-gallery"
    navigation = "\n".join(
        f'        <a href="#{SLUG}-{group}" data-collection-link="{group}">{escape(labels["groups"][group][0])}</a>'
        for group in COLLECTIONS
    )
    fields = [
        field("collection", *labels["filters"]["collection"], [(group, labels["groups"][group][1]) for group in COLLECTIONS]),
        field("book", *labels["filters"]["book"], [(slug, names[language]) for slug, names in catalogue["books"].items()], "book"),
    ]
    for name, key in (("theme", "themes"), ("serpent", "serpents"), ("ship", "ships"), ("character", "characters")):
        options = localized_items(catalogue[key], language)
        fields.append(field(name, *labels["filters"][name], options, key))
    groups = "\n\n".join(section(catalogue, group, labels, language, base) for group in COLLECTIONS)
    actions = f'''          <a class="button button-primary" href="?collection=serpents#{anchor}" data-collection-link="serpents">{escape(labels["groups"]["serpents"][1])}</a>
          <a class="button button-secondary" href="#{SLUG}-books">{escape(labels["reading_title"])}</a>'''
    return render_page(
        catalogue, language, slug=SLUG, anchor=anchor,
        navigation=navigation, fields="\n".join(fields), groups=groups, actions=actions,
        intro=render_book_links(catalogue["books"], language, anchor, labels["reading_title"], labels["reading_intro"]),
    )


def main():
    catalogue = json.loads((ROOT / "catalogue/sea-serpents.json").read_text(encoding="utf-8"))
    works = catalogue["works"]
    if len({work["stem"] for work in works}) != len(works):
        raise ValueError("Repeated sea gallery card")
    counts = Counter(work["book"] for work in works if work["category"] == "sea-scenes")
    if counts != dict.fromkeys(catalogue["books"], 5):
        raise ValueError(f"Expected five scenes per book, got {counts}")
    for work in works:
        for key in ("characters", "ships", "serpents", "themes"):
            if not set(work[key]) <= catalogue[key].keys():
                raise ValueError(f"Unknown {key} filter for {work['stem']}")
        for suffix in (".webp", "-thumb.webp"):
            image = ASSETS / work["category"] / (work["stem"] + suffix)
            if not image.is_file():
                raise FileNotFoundError(image)
    write_pages(catalogue, SLUG, render_sea_serpents)


if __name__ == "__main__":
    main()
