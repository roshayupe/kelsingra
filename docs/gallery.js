const filterBar = document.querySelector("[data-filter-bar]");
const filters = [...filterBar.querySelectorAll("[data-filter]")];
const galleryCards = [...document.querySelectorAll("[data-category]")];
const galleryCount = document.querySelector("[data-gallery-count]");
const language = document.documentElement.lang;
const plural = new Intl.PluralRules(language);
const forms = language === "en"
  ? { one: "work", other: "works" }
  : { one: "работа", few: "работы", many: "работ", other: "работы" };
const positionSeparator = language === "en" ? "of" : "из";

const languageLink = document.querySelector("[data-language-link]");

function syncLanguageLink() {
  const href = new URL(languageLink.href);
  href.hash = window.location.hash;
  languageLink.href = href;
}

syncLanguageLink();
window.addEventListener("hashchange", syncLanguageLink);

function applyFilter(filter) {
  let count = 0;
  for (const card of galleryCards) {
    card.hidden = filter !== "all" && card.dataset.category !== filter;
    count += Number(!card.hidden);
  }
  for (const button of filters) {
    button.setAttribute("aria-pressed", String(button.dataset.filter === filter));
  }
  galleryCount.textContent = `${count} ${forms[plural.select(count)]}`;
}

filterBar.hidden = false;
applyFilter("all");
for (const button of filters) {
  button.addEventListener("click", () => applyFilter(button.dataset.filter));
}

const viewer = document.querySelector("[data-viewer]");
if (typeof viewer.showModal === "function") {
  const viewerImage = viewer.querySelector("[data-viewer-image]");
  const viewerTitle = viewer.querySelector("#viewer-title");
  const viewerDetail = viewer.querySelector("[data-viewer-detail]");
  const viewerDescription = viewer.querySelector("[data-viewer-description]");
  const viewerPosition = viewer.querySelector("[data-viewer-position]");
  const download = viewer.querySelector("[data-download]");
  const previous = viewer.querySelector("[data-previous]");
  const next = viewer.querySelector("[data-next]");
  let currentGroup = [];
  let currentIndex = 0;
  let openingLink = null;

  function showImage(index) {
    currentIndex = (index + currentGroup.length) % currentGroup.length;
    const link = currentGroup[currentIndex];
    const description = link.querySelector("img").alt;
    viewerTitle.textContent = link.querySelector("h3").textContent;
    viewerDetail.textContent = link.querySelector(".card-detail").textContent;
    viewerDescription.textContent = description;
    viewerPosition.textContent = `${currentIndex + 1} ${positionSeparator} ${currentGroup.length}`;
    viewerImage.alt = description;
    viewerImage.src = link.href;
    download.href = link.href;
    previous.hidden = next.hidden = currentGroup.length < 2;
  }

  for (const group of document.querySelectorAll("[data-gallery-group]")) {
    group.addEventListener("click", (event) => {
      const clickedLink = event.target.closest("[data-gallery-link]");
      if (!clickedLink || event.defaultPrevented || event.button !== 0 ||
          event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;

      event.preventDefault();
      openingLink = clickedLink;
      currentGroup = [...group.querySelectorAll(".card:not([hidden]) [data-gallery-link]")];
      showImage(currentGroup.indexOf(clickedLink));
      viewer.showModal();
    });
  }

  previous.addEventListener("click", () => showImage(currentIndex - 1));
  next.addEventListener("click", () => showImage(currentIndex + 1));
  viewer.querySelector("[data-close]").addEventListener("click", () => viewer.close());
  viewer.addEventListener("click", (event) => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener("close", () => openingLink?.focus());
  viewer.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || currentGroup.length < 2) return;
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    showImage(currentIndex + (event.key === "ArrowRight" ? 1 : -1));
  });
}
