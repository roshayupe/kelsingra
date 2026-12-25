if (document.body.hasAttribute("data-reading-order-moved") && /^#reading-[a-z-]+$/.test(window.location.hash)) {
  const readingOrder = new URL("reading-order/", window.location.href);
  readingOrder.hash = window.location.hash;
  window.location.replace(readingOrder);
}

const filterBar = document.querySelector("[data-filter-bar]");
const filters = [...(filterBar?.querySelectorAll("[data-filter]") ?? [])];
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
  href.search = window.location.search;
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

if (filterBar) {
  filterBar.hidden = false;
  applyFilter("all");
  for (const button of filters) {
    button.addEventListener("click", () => applyFilter(button.dataset.filter));
  }
}

const collection = document.querySelector("[data-collection]");
if (collection) {
  const form = collection.querySelector("[data-collection-form]");
  const groups = [...collection.querySelectorAll("[data-collection-group]")];
  const countLabel = collection.querySelector("[data-collection-count]");
  const empty = collection.querySelector("[data-collection-empty]");
  const clear = form.querySelector("[data-collection-clear]");
  const fields = [...form.querySelectorAll("select")];
  const facets = fields.filter(field => field.hasAttribute("data-match"));
  const bookFilterLimitsToScenes = form.dataset.bookFilter !== "all";
  const storyGrids = new Map([...collection.querySelectorAll("[data-story-book]")].map(section => [
    section.dataset.storyBook, section.querySelector("[data-gallery-group]"),
  ]));
  const originalGrids = [...collection.querySelectorAll("[data-story-original] [data-gallery-group]")].map(grid => [
    grid, [...grid.querySelectorAll("[data-collection-item]")],
  ]);
  let storyBook = "";

  function arrangeStoryScenes() {
    if (!storyGrids.size) return;
    const book = form.elements.book.value;
    if (book === storyBook) return;

    for (const [grid, cards] of originalGrids) grid.append(...cards);
    const grid = storyGrids.get(book);
    if (grid) {
      const scenes = originalGrids.flatMap(([, cards]) => cards)
        .filter(card => card.dataset.book === book)
        .sort((first, second) => Number(first.dataset.bookOrder) - Number(second.dataset.bookOrder));
      grid.append(...scenes);
    }
    storyBook = book;
  }

  function readCollectionFilters() {
    const params = new URLSearchParams(window.location.search);
    for (const field of fields) {
      const value = params.get(field.name);
      field.value = [...field.options].some(option => option.value === value) ? value : "";
    }
    if (bookFilterLimitsToScenes && form.elements.book.value) form.elements.collection.value = "scenes";
  }

  function applyCollectionFilters() {
    arrangeStoryScenes();
    const type = form.elements.collection.value;
    const selectedFacets = facets.filter(field => field.value);
    let count = 0;
    for (const group of groups) {
      let groupCount = 0;
      const matchesType = !type || group.dataset.collectionGroup === type;
      for (const card of group.querySelectorAll("[data-collection-item]")) {
        card.hidden = !matchesType || selectedFacets.some(field => {
          const tags = card.dataset[field.dataset.match] ?? "";
          return !tags.split(" ").includes(field.value);
        });
        groupCount += Number(!card.hidden);
      }
      for (const series of group.querySelectorAll("[data-collection-series]")) {
        series.hidden = !series.querySelector("[data-collection-item]:not([hidden])");
      }
      group.hidden = groupCount === 0;
      count += groupCount;
    }
    countLabel.textContent = `${count} ${forms[plural.select(count)]}`;
    empty.hidden = count !== 0;
    clear.disabled = fields.every(field => field.value === "");
    for (const video of collection.querySelectorAll("[data-collection-item][hidden] video")) video.pause();
  }

  function saveCollectionFilters() {
    const url = new URL(window.location.href);
    for (const { name, value } of fields) {
      if (value) url.searchParams.set(name, value);
      else url.searchParams.delete(name);
    }
    history.replaceState(history.state, "", url);
    syncLanguageLink();
    applyCollectionFilters();
  }

  form.hidden = false;
  readCollectionFilters();
  applyCollectionFilters();
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("change", event => {
    if (bookFilterLimitsToScenes) {
      if (event.target.name === "book" && event.target.value) {
        form.elements.collection.value = "scenes";
      } else if (event.target.name === "collection" && event.target.value !== "scenes") {
        form.elements.book.value = "";
      }
    }
    saveCollectionFilters();
  });
  clear.addEventListener("click", () => {
    form.reset();
    form.elements.collection.focus();
    saveCollectionFilters();
  });
  window.addEventListener("popstate", () => {
    readCollectionFilters();
    applyCollectionFilters();
  });

  for (const link of document.querySelectorAll("[data-collection-link]")) {
    link.addEventListener("click", event => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      form.elements.collection.value = link.dataset.collectionLink;
      if (bookFilterLimitsToScenes && form.elements.collection.value !== "scenes") form.elements.book.value = "";
      saveCollectionFilters();
      if (window.location.hash === `#${collection.id}`) collection.scrollIntoView();
      else window.location.hash = collection.id;
    });
  }
}

const galleryVideos = [...document.querySelectorAll("[data-card-player] video")];
for (const video of galleryVideos) {
  const play = video.parentElement.querySelector("[data-card-play]");
  video.controls = false;
  play.hidden = false;

  play.addEventListener("click", () => {
    video.controls = true;
    play.hidden = true;
    video.play().catch(() => {});
    video.focus({ preventScroll: true });
  });

  video.addEventListener("play", () => {
    for (const otherVideo of galleryVideos) {
      if (otherVideo !== video && !otherVideo.paused) otherVideo.pause();
    }
  });
}

const viewer = document.querySelector("[data-viewer]");
if (typeof viewer?.showModal === "function") {
  const viewerContent = viewer.querySelector(".viewer-content");
  const viewport = viewer.querySelector("[data-viewer-viewport]");
  const viewerImage = viewer.querySelector("[data-viewer-image]");
  const viewerTitle = viewer.querySelector("#viewer-title");
  const viewerDetail = viewer.querySelector("[data-viewer-detail]");
  const viewerDescription = viewer.querySelector("[data-viewer-description]");
  const viewerPosition = viewer.querySelector("[data-viewer-position]");
  const download = viewer.querySelector("[data-download]");
  const previous = viewer.querySelector("[data-previous]");
  const next = viewer.querySelector("[data-next]");
  const zoomOut = viewer.querySelector("[data-zoom-out]");
  const zoomReset = viewer.querySelector("[data-zoom-reset]");
  const zoomIn = viewer.querySelector("[data-zoom-in]");
  const fullscreenToggle = viewer.querySelector("[data-fullscreen-toggle]");
  const enterFullscreenTitle = fullscreenToggle.title;
  const resetLabel = zoomReset.getAttribute("aria-label");
  const minScale = 1;
  const maxScale = 4;
  const zoomStep = 0.25;
  const center = { x: 0, y: 0 };
  const pointers = new Map();
  let scale = minScale;
  let offsetX = 0;
  let offsetY = 0;
  let windowFullscreen = false;
  let fullscreenPending = false;
  let currentGroup = [];
  let currentIndex = 0;
  let openingLink = null;

  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }

  function renderTransform() {
    const limitX = Math.max(0, (viewerImage.offsetWidth * scale - viewport.clientWidth) / 2);
    const limitY = Math.max(0, (viewerImage.offsetHeight * scale - viewport.clientHeight) / 2);
    offsetX = clamp(offsetX, -limitX, limitX);
    offsetY = clamp(offsetY, -limitY, limitY);
    viewerImage.style.transform = `translate(${offsetX}px, ${offsetY}px) scale(${scale})`;
  }

  function updateZoomControls() {
    const percentage = `${Math.round(scale * 100)}%`;
    const fitted = scale === minScale;
    zoomOut.disabled = zoomReset.disabled = fitted;
    zoomIn.disabled = scale === maxScale;
    zoomReset.textContent = percentage;
    zoomReset.setAttribute("aria-label", `${resetLabel} (${percentage})`);
    viewport.toggleAttribute("data-zoomed", !fitted);
    viewport.toggleAttribute("data-dragging", !fitted && pointers.size > 0);
  }

  function setZoom(value, from = center, to = from) {
    const nextScale = clamp(value, minScale, maxScale);
    const ratio = nextScale / scale;
    offsetX = to.x - (from.x - offsetX) * ratio;
    offsetY = to.y - (from.y - offsetY) * ratio;
    scale = nextScale;
    renderTransform();
    updateZoomControls();
  }

  function pointInViewport(event) {
    const rect = viewport.getBoundingClientRect();
    return { x: event.clientX - rect.left - rect.width / 2, y: event.clientY - rect.top - rect.height / 2 };
  }

  function pinchGeometry() {
    const [first, second] = pointers.values();
    return {
      midpoint: { x: (first.x + second.x) / 2, y: (first.y + second.y) / 2 },
      distance: Math.hypot(first.x - second.x, first.y - second.y)
    };
  }

  zoomOut.addEventListener("click", () => setZoom(scale - zoomStep));
  zoomIn.addEventListener("click", () => setZoom(scale + zoomStep));
  zoomReset.addEventListener("click", () => setZoom(minScale));
  viewport.addEventListener("wheel", (event) => {
    if (!event.deltaY || (scale === minScale && event.deltaY > 0 && !event.ctrlKey)) return;
    event.preventDefault();
    const units = [1, 16, viewport.clientHeight][event.deltaMode];
    setZoom(scale * Math.exp(-event.deltaY * units * 0.002), pointInViewport(event));
  }, { passive: false });

  viewport.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 || pointers.size >= 2 || (event.pointerType !== "touch" && scale === minScale)) return;
    pointers.set(event.pointerId, pointInViewport(event));
    viewport.setPointerCapture(event.pointerId);
    viewport.toggleAttribute("data-dragging", scale > minScale);
  });

  viewport.addEventListener("pointermove", (event) => {
    const last = pointers.get(event.pointerId);
    if (!last) return;
    const point = pointInViewport(event);
    if (pointers.size === 2) {
      const before = pinchGeometry();
      pointers.set(event.pointerId, point);
      const after = pinchGeometry();
      if (before.distance > 0) setZoom(scale * after.distance / before.distance, before.midpoint, after.midpoint);
    } else {
      pointers.set(event.pointerId, point);
      offsetX += point.x - last.x;
      offsetY += point.y - last.y;
      renderTransform();
    }
  });

  for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
    viewport.addEventListener(name, (event) => {
      pointers.delete(event.pointerId);
      viewport.toggleAttribute("data-dragging", scale > minScale && pointers.size > 0);
    });
  }

  const resize = new ResizeObserver(renderTransform);
  resize.observe(viewport);
  resize.observe(viewerImage);

  function syncFullscreen() {
    const active = viewer.open && (windowFullscreen || document.fullscreenElement === viewerContent);
    viewer.toggleAttribute("data-fullscreen", active);
    fullscreenToggle.setAttribute("aria-pressed", String(active));
    fullscreenToggle.title = active ? fullscreenToggle.dataset.fullscreenExitLabel : enterFullscreenTitle;
  }

  async function toggleFullscreen() {
    if (fullscreenPending || !viewer.open) return;
    if (windowFullscreen) {
      windowFullscreen = false;
      syncFullscreen();
      return;
    }

    const exiting = document.fullscreenElement === viewerContent;
    fullscreenPending = true;
    try {
      if (exiting) {
        await document.exitFullscreen();
      } else if (document.fullscreenEnabled && typeof viewerContent.requestFullscreen === "function") {
        await viewerContent.requestFullscreen();
        if (!viewer.open && document.fullscreenElement === viewerContent) await document.exitFullscreen();
      } else {
        windowFullscreen = true;
      }
    } catch {
      if (!exiting && viewer.open && document.fullscreenElement !== viewerContent) windowFullscreen = true;
    } finally {
      fullscreenPending = false;
      syncFullscreen();
    }
  }

  fullscreenToggle.addEventListener("click", toggleFullscreen);
  document.addEventListener("fullscreenchange", syncFullscreen);

  function showImage(index) {
    currentIndex = (index + currentGroup.length) % currentGroup.length;
    const link = currentGroup[currentIndex];
    const description = link.dataset.galleryAlt ?? link.querySelector("img").alt;
    viewerTitle.textContent = link.querySelector("h3, h4").textContent;
    viewerDetail.textContent = link.querySelector(".card-detail").textContent;
    viewerDescription.textContent = description;
    viewerPosition.textContent = `${currentIndex + 1} ${positionSeparator} ${currentGroup.length}`;
    viewerImage.alt = description;
    viewerImage.src = link.href;
    download.href = link.href;
    previous.hidden = next.hidden = currentGroup.length < 2;
    pointers.clear();
    setZoom(minScale);
  }

  for (const group of document.querySelectorAll("[data-gallery-group]")) {
    group.addEventListener("click", (event) => {
      const clickedLink = event.target.closest("[data-gallery-link]");
      if (!clickedLink || event.defaultPrevented || event.button !== 0 ||
          event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;

      event.preventDefault();
      for (const video of galleryVideos) {
        if (!video.paused) video.pause();
      }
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
  viewer.addEventListener("cancel", (event) => {
    if (!viewer.hasAttribute("data-fullscreen")) return;
    event.preventDefault();
    toggleFullscreen();
  });
  viewer.addEventListener("close", async () => {
    const link = openingLink;
    windowFullscreen = false;
    if (document.fullscreenElement === viewerContent) await document.exitFullscreen().catch(() => {});
    syncFullscreen();
    if (!viewer.open) link?.focus();
  });
  viewer.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key.toLowerCase() === "f") {
      event.preventDefault();
      if (!event.repeat) toggleFullscreen();
      return;
    }
    if (["+", "=", "-", "0"].includes(event.key)) {
      event.preventDefault();
      setZoom(event.key === "0" ? minScale : scale + (event.key === "-" ? -zoomStep : zoomStep));
      return;
    }
    if (event.shiftKey) return;
    const movement = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] }[event.key];
    if (!movement) return;
    if (event.target === viewport && scale > minScale) {
      event.preventDefault();
      offsetX += movement[0];
      offsetY += movement[1];
      renderTransform();
    } else if (movement[0] && currentGroup.length > 1) {
      event.preventDefault();
      showImage(currentIndex + (movement[0] < 0 ? 1 : -1));
    }
  });
}
