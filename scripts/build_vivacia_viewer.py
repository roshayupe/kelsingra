"""Publish the bilingual Vivacia 3D viewer and part glossary as static files."""

import json
from html import escape
from pathlib import Path

from gallery_markup import SITE_NAME, STYLE_VERSION, render_directory_navigation, render_site_navigation


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets/liveships/vivacia"
GROUPS = {
    "hull": {"en": "Hull", "ru": "Корпус"},
    "decks": {"en": "Decks", "ru": "Палубы"},
    "rig": {"en": "Rigging", "ru": "Такелаж"},
}
LABELS = {
    "en": {
        "gallery": "Liveship Traders",
        "sections_label": "Ship navigation",
        "language_label": "Site language",
        "title": "Vivacia",
        "intro": "Explore the Vestrits’ liveship and the nautical terms Robin Hobb uses in the trilogy.",
        "parts": "Ship parts",
        "function": "Purpose",
        "scene": "In the books",
        "rotate": "Drag to rotate. Scroll or pinch to zoom.",
        "overview": "Overview",
        "side": "Broadside",
        "top": "Deck view",
        "cutaway": "Reveal the hold",
        "hide_sails": "Hide sails",
        "fullscreen": "Fullscreen",
        "exit_fullscreen": "Exit fullscreen",
        "download": "Download the 3D model (.glb)",
        "focus": "Zoom in on this part",
        "preview": "Vivacia’s carved figurehead in the gallery’s design",
        "loading": "Loading the 3D model…",
        "unavailable": "This browser could not load 3D. You can still read the glossary and download the model.",
        "note": "The model shows Vivacia after quickening, with dark curls. The hull lines, dimensions and sail plan are reconstructed for this model.",
    },
    "ru": {
        "gallery": "Живые корабли",
        "sections_label": "Навигация по кораблю",
        "language_label": "Язык сайта",
        "title": "Проказница",
        "intro": "Рассмотрите живой корабль Вестритов и разберитесь в морских терминах, которые Робин Хобб использует в трилогии.",
        "parts": "Части корабля",
        "function": "Назначение",
        "scene": "В книгах",
        "rotate": "Тяните для поворота. Колесо или жест двумя пальцами меняют масштаб.",
        "overview": "Общий вид",
        "side": "Вид сбоку",
        "top": "Вид на палубы",
        "cutaway": "Показать трюм",
        "hide_sails": "Скрыть паруса",
        "fullscreen": "Во весь экран",
        "exit_fullscreen": "Выйти из полноэкранного режима",
        "download": "Скачать 3D-модель (.glb)",
        "focus": "Приблизить эту деталь",
        "preview": "Резная носовая фигура Проказницы в образе из галереи",
        "loading": "Загружается 3D-модель…",
        "unavailable": "В этом браузере модель не загрузилась. Словарь и файл модели по-прежнему доступны.",
        "note": "Проказница показана после пробуждения, с тёмными локонами. Обводы корпуса, размеры и схема парусов реконструированы для этой модели.",
    },
}


def build_page(locale):
    label = {key: escape(value) for key, value in LABELS[locale].items()}
    project = escape(SITE_NAME[locale])
    directory = render_directory_navigation(locale, "../../")
    sections = f'        <a href="../#liveship-gallery">{label["gallery"]}</a>'
    navigation = render_site_navigation(
        locale, "../../", "liveships/vivacia/", sections, LABELS[locale]["sections_label"],
    )
    base = "../../" if locale == "en" else "../../../"
    other = "../../ru/liveships/vivacia/" if locale == "en" else "../../../liveships/vivacia/"
    other_language = "ru" if locale == "en" else "en"
    other_name = "Русский" if locale == "en" else "English"
    switch = f'<a class="language-option" href="{other}" lang="{other_language}" aria-label="{other_name}" data-ship-language>{other_language.upper()}</a>'
    current = f'<span class="language-option" lang="{locale}" aria-current="page">{locale.upper()}</span>'
    languages = (current, switch) if locale == "en" else (switch, current)
    asset = f"{base}assets/liveships/vivacia/"
    tab_buttons = "\n".join(
        f'            <button type="button" data-part-group="{key}" aria-pressed="{str(key == "hull").lower()}">{escape(names[locale])}</button>'
        for key, names in GROUPS.items()
    )
    return f'''<!doctype html>
<!-- Generated with scripts/build_vivacia_viewer.py. -->
<html lang="{locale}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{label['title']} · {project}</title>
  <meta name="description" content="{label['intro']}">
  <link rel="icon" href="{base}assets/liveships/ships/vivacia-thumb.webp" type="image/webp">
  <link rel="stylesheet" href="{base}styles.css?v={STYLE_VERSION}">
  <link rel="stylesheet" href="{asset}vivacia.css">
  <script type="module" src="{asset}viewer.js"></script>
</head>
<body class="vivacia-page" data-part-labels-url="{asset}parts.json" data-ship-url="{asset}vivacia.glb">
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="wordmark" href="../../">{project}</a>
      <div class="header-tools">
{directory}
        <nav class="language-nav" aria-label="{label['language_label']}">{' '.join(languages)}</nav>
      </div>
    </div>
{navigation}
  </header>
  <main class="wrap vivacia-main">
    <div class="vivacia-title">
      <div>
        <h1>{label['title']}</h1>
        <p>{label['intro']}</p>
      </div>
      <a class="button button-secondary" href="{asset}vivacia.glb" download>{label['download']}</a>
    </div>
    <div class="ship-layout" data-ship-layout>
      <section class="ship-viewport" data-ship-frame aria-label="{label['title']}">
        <div class="ship-toolbar" aria-label="{label['title']}">
          <button type="button" data-camera="overview" aria-pressed="true" disabled>{label['overview']}</button>
          <button type="button" data-camera="side" aria-pressed="false" disabled>{label['side']}</button>
          <button type="button" data-camera="top" aria-pressed="false" disabled>{label['top']}</button>
          <button type="button" data-cutaway aria-pressed="false" disabled>{label['cutaway']}</button>
          <button type="button" data-sails aria-pressed="false" disabled>{label['hide_sails']}</button>
          <button type="button" data-ship-fullscreen data-fullscreen-label="{label['fullscreen']}" data-exit-label="{label['exit_fullscreen']}" disabled>{label['fullscreen']}</button>
        </div>
        <div class="ship-stage" data-stage>
          <img class="ship-fallback" data-ship-fallback src="{base}assets/liveships/pairs/vivacia-wintrow.webp" alt="{label['preview']}">
          <div class="ship-hotspots" data-hotspots></div>
          <p class="ship-status" data-status data-error="{label['unavailable']}" role="status">{label['loading']}</p>
        </div>
        <p class="ship-orbit-help">{label['rotate']}</p>
      </section>
      <aside class="ship-sidebar" aria-labelledby="parts-title">
        <h2 id="parts-title">{label['parts']}</h2>
        <div class="ship-tabs" aria-label="{label['parts']}">
{tab_buttons}
        </div>
        <ul class="ship-parts" data-ship-parts></ul>
        <div class="ship-detail" data-ship-detail aria-live="polite" hidden>
          <h3 data-term></h3>
          <dl>
            <dt>{label['function']}</dt>
            <dd data-purpose></dd>
            <dt>{label['scene']}</dt>
            <dd data-context></dd>
          </dl>
          <a data-reference></a>
          <a data-related-reference hidden></a>
          <button type="button" data-focus-part hidden>{label['focus']}</button>
        </div>
      </aside>
    </div>
    <p class="ship-disclosure">{label['note']}</p>
  </main>
</body>
</html>
'''


def main():
    parts = json.loads((ROOT / "catalogue/vivacia-parts.json").read_text(encoding="utf-8"))
    if len({part["id"] for part in parts}) != len(parts):
        raise ValueError("Repeated ship part")
    if not {part["group"] for part in parts} <= GROUPS.keys():
        raise ValueError("Unknown ship part group")
    (ASSETS / "parts.json").write_text(json.dumps(parts, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    for locale, directory in [("en", DOCS / "liveships/vivacia"), ("ru", DOCS / "ru/liveships/vivacia")]:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "index.html").write_text(build_page(locale), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
