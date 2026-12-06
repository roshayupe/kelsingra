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
    const description = link.querySelector("img").alt;
    viewerTitle.textContent = link.querySelector("h3").textContent;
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
  viewer.addEventListener("close", () => {
    windowFullscreen = false;
    if (document.fullscreenElement === viewerContent) document.exitFullscreen().catch(() => {});
    syncFullscreen();
    openingLink?.focus();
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
