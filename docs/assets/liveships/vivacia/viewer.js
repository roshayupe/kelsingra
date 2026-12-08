const locale = document.documentElement.lang;
const page = document.body;
const stage = document.querySelector("[data-stage]");
const frame = document.querySelector("[data-ship-frame]");
const layout = document.querySelector("[data-ship-layout]");
const status = document.querySelector("[data-status]");
const tabs = [...document.querySelectorAll("[data-part-group]")];
const partList = document.querySelector("[data-ship-parts]");
const detail = document.querySelector("[data-ship-detail]");
const focusPart = document.querySelector("[data-focus-part]");
const hotspots = document.querySelector("[data-hotspots]");
const languageLink = document.querySelector("[data-ship-language]");
const cutawayToggle = document.querySelector("[data-cutaway]");
const sailsToggle = document.querySelector("[data-sails]");
const fullToggle = document.querySelector("[data-ship-fullscreen]");
const views = [...document.querySelectorAll("[data-camera]")];
const cutawayNames = ["starboard-shell", "deck", "foredeck", "hatch", "bulwark"];
let parts;
let active;
let viewer;

function createPartButton(part, hotspot) {
  const button = document.createElement("button");
  const index = document.createElement("span");
  const label = document.createElement("span");
  button.type = "button";
  button.dataset.part = part.id;
  button.setAttribute("aria-label", part.term[locale]);
  button.setAttribute("aria-pressed", "false");
  index.textContent = part.number;
  index.setAttribute("aria-hidden", "true");
  label.textContent = part.term[locale];
  if (hotspot) {
    button.className = "ship-hotspot";
    button.title = part.term[locale];
    button.append(index.textContent, label);
    button.hidden = true;
  } else {
    index.className = "ship-part-index";
    button.append(index, label);
  }
  button.addEventListener("click", () => selectPart(part));
  return button;
}

function selectPart(part) {
  if (!part) return;
  active = part;
  for (const tab of tabs) tab.setAttribute("aria-pressed", String(tab.dataset.partGroup === part.group));
  for (const item of parts) {
    item.row.hidden = item.group !== part.group;
    for (const button of [item.button, item.pin]) button.setAttribute("aria-pressed", String(item === part));
  }
  detail.hidden = false;
  detail.querySelector("[data-term]").textContent = part.term[locale];
  detail.querySelector("[data-purpose]").textContent = part.function[locale];
  detail.querySelector("[data-context]").textContent = part.scene[locale];
  const reference = detail.querySelector("[data-reference]");
  reference.href = part.source.url;
  reference.textContent = part.source.label[locale];
  const related = detail.querySelector("[data-related-reference]");
  related.hidden = !part.related_source;
  if (part.related_source) {
    related.href = part.related_source.url;
    related.textContent = part.related_source.label[locale];
  }
  const url = new URL(location.href);
  url.searchParams.set("part", part.id);
  history.replaceState(history.state, "", url);
  const other = new URL(languageLink.href);
  other.searchParams.set("part", part.id);
  languageLink.href = other.href;
  viewer?.select(part);
}

async function createViewer() {
  const {
    AmbientLight, Box3, DirectionalLight, GLTFLoader, HemisphereLight, OrbitControls,
    PerspectiveCamera, Raycaster, Scene, Spherical, Vector2, Vector3, WebGLRenderer,
  } = await import("./engine.js");
  const renderer = new WebGLRenderer({ alpha: true, antialias: true });
  const camera = new PerspectiveCamera(39, 1, .12, 350);
  const scene = new Scene();
  const ray = new Raycaster();
  const pointer = new Vector2();
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = .14;
  controls.enablePan = false;
  controls.minDistance = 13;
  controls.maxDistance = 165;
  controls.maxPolarAngle = Math.PI * .94;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.domElement.tabIndex = 0;
  renderer.domElement.setAttribute("aria-label", frame.getAttribute("aria-label"));
  stage.prepend(renderer.domElement);
  scene.add(new HemisphereLight(0xe3edf6, 0x434048, 2.4));
  scene.add(new AmbientLight(0xc5ac86, .55));
  const sun = new DirectionalLight(0xffe4b1, 3.0);
  const rim = new DirectionalLight(0xa9dff7, 1.6);
  sun.position.set(12, 35, 16);
  rim.position.set(-16, 13, -21);
  scene.add(sun, rim);

  const { scene: ship } = await new GLTFLoader().loadAsync(page.dataset.shipUrl);
  scene.add(ship);
  ship.updateMatrixWorld(true);
  const bounds = new Box3().setFromObject(ship);
  const center = bounds.getCenter(new Vector3());
  const framingPoints = [];
  ship.traverse(object => {
    if (!object.isMesh) return;
    object.geometry.computeBoundingBox();
    const { min, max } = object.geometry.boundingBox;
    for (const x of [min.x, max.x]) {
      for (const y of [min.y, max.y]) {
        for (const z of [min.z, max.z]) framingPoints.push(new Vector3(x, y, z).applyMatrix4(object.matrixWorld).sub(center));
      }
    }
  });

  const ids = new Map(parts.map(part => [part.id, part]));
  const meshParts = new Map();
  for (const part of parts) {
    part.node = ship.getObjectByName(part.id);
    if (!part.node) throw new Error(`The 3D model is missing ${part.id}`);
    const anchor = part.node.userData.labelAnchor;
    part.anchor = anchor ? new Vector3().fromArray(anchor) : new Box3().setFromObject(part.node).getCenter(new Vector3());
    part.meshes = [];
  }
  ship.traverse(object => {
    if (!object.isMesh) return;
    let parent = object;
    while (parent && !ids.has(parent.name)) parent = parent.parent;
    const part = ids.get(parent?.name);
    if (!part) return;
    meshParts.set(object, part);
    part.meshes.push(object);
  });
  const materialPairs = new Map();
  function highlightedMaterial(material) {
    const illuminated = material.clone();
    illuminated.emissive?.setHex(0xdba848);
    illuminated.emissiveIntensity = .57;
    return illuminated;
  }

  const directions = {
    overview: new Vector3(.57, .37, 1),
    side: new Vector3(0, .07, 1),
    top: new Vector3(.02, 1, .06),
  };
  let cameraView = "overview";
  let selected;
  let request;

  function schedule() {
    if (!request) request = requestAnimationFrame(draw);
  }

  function draw() {
    request = undefined;
    controls.update();
    renderer.render(scene, camera);
    const box = stage.getBoundingClientRect();
    const projected = new Vector3();
    for (const part of parts) {
      projected.copy(part.anchor).project(camera);
      const inFrame = projected.z > -1 && projected.z < 1 && Math.abs(projected.x) < .96 && Math.abs(projected.y) < .96;
      part.pin.hidden = part.group !== active.group || !inFrame || !part.meshes.some(isVisible);
      if (part.pin.hidden) continue;
      const left = (projected.x + 1) * .5 * box.width;
      const top = (1 - projected.y) * .5 * box.height;
      part.pin.style.left = `${left}px`;
      part.pin.style.top = `${top}px`;
      if (part === active) {
        const margin = part.pin.offsetWidth / 2 + 5;
        const clamped = Math.max(margin, Math.min(box.width - margin, left));
        part.pin.style.setProperty("--label-shift", `${clamped - left}px`);
      }
    }
  }

  function isVisible(object) {
    for (let parent = object; parent; parent = parent.parent) if (!parent.visible) return false;
    return true;
  }

  function frameShip(name) {
    cameraView = name;
    const direction = directions[name].clone().normalize();
    const right = new Vector3().crossVectors(new Vector3(0, 1, 0), direction).normalize();
    const up = new Vector3().crossVectors(direction, right).normalize();
    const tangent = Math.tan(camera.fov * Math.PI / 360) * .92;
    const distance = Math.max(...framingPoints.map(corner => corner.dot(direction) + Math.max(
      Math.abs(corner.dot(right)) / (tangent * camera.aspect),
      Math.abs(corner.dot(up)) / tangent,
    )));
    controls.target.copy(center);
    camera.position.copy(direction.multiplyScalar(distance).add(center));
    controls.update();
    for (const button of views) button.setAttribute("aria-pressed", String(button.dataset.camera === name));
    schedule();
  }

  function changeViewMode(button, names, enabled) {
    button.setAttribute("aria-pressed", String(enabled));
    for (const name of names) {
      const node = ship.getObjectByName(name);
      if (node) node.visible = !enabled;
    }
    schedule();
  }

  function select(part) {
    if (selected) for (const mesh of selected.meshes) mesh.material = materialPairs.get(mesh).original;
    selected = part;
    for (const mesh of part.meshes) {
      let pair = materialPairs.get(mesh);
      if (!pair) {
        const original = mesh.material;
        const highlight = Array.isArray(original) ? original.map(highlightedMaterial) : highlightedMaterial(original);
        pair = { original, highlight };
        materialPairs.set(mesh, pair);
      }
      mesh.material = pair.highlight;
    }
    if (part.id === "hold") {
      changeViewMode(cutawayToggle, cutawayNames, true);
      if (camera.position.z < center.z) frameShip("overview");
    } else if (cutawayNames.includes(part.id)) {
      changeViewMode(cutawayToggle, cutawayNames, false);
    }
    if (part.id === "sails") changeViewMode(sailsToggle, ["sails"], false);
    schedule();
  }

  function clearCameraPreset() {
    cameraView = "";
    for (const button of views) button.setAttribute("aria-pressed", "false");
  }

  function focus(part) {
    clearCameraPreset();
    const target = part.anchor;
    const direction = camera.position.clone().sub(controls.target).normalize();
    const radius = new Box3().setFromObject(part.node).getSize(new Vector3()).length() * .5;
    const distance = Math.max(controls.minDistance, radius / Math.sin(camera.fov * Math.PI / 360) * 1.28);
    controls.target.copy(target);
    camera.position.copy(direction.multiplyScalar(distance).add(target));
    controls.update();
    schedule();
  }

  function resize() {
    const { width, height } = stage.getBoundingClientRect();
    if (!width || !height) return;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    if (cameraView) frameShip(cameraView);
    else schedule();
  }
  controls.addEventListener("change", schedule);
  controls.addEventListener("start", clearCameraPreset);
  for (const button of views) button.addEventListener("click", () => frameShip(button.dataset.camera));
  cutawayToggle.addEventListener("click", () => {
    const enabled = cutawayToggle.getAttribute("aria-pressed") === "false";
    changeViewMode(cutawayToggle, cutawayNames, enabled);
    if (enabled && camera.position.z < center.z) frameShip("overview");
  });
  sailsToggle.addEventListener("click", () => changeViewMode(sailsToggle, ["sails"], sailsToggle.getAttribute("aria-pressed") === "false"));
  if (!document.fullscreenEnabled) fullToggle.hidden = true;
  fullToggle.addEventListener("click", () => {
    const action = document.fullscreenElement === layout ? document.exitFullscreen() : layout.requestFullscreen();
    action.catch(error => console.warn(error.message));
  });
  document.addEventListener("fullscreenchange", () => {
    fullToggle.textContent = document.fullscreenElement === layout ? fullToggle.dataset.exitLabel : fullToggle.dataset.fullscreenLabel;
  });

  let press;
  const canvas = renderer.domElement;
  canvas.addEventListener("pointerdown", event => { press = [event.clientX, event.clientY]; });
  canvas.addEventListener("pointerup", event => {
    if (!press || event.button !== 0 || Math.hypot(event.clientX - press[0], event.clientY - press[1]) > 6) return;
    const box = canvas.getBoundingClientRect();
    pointer.set(2 * (event.clientX - box.left) / box.width - 1, 1 - 2 * (event.clientY - box.top) / box.height);
    ray.setFromCamera(pointer, camera);
    const matches = ray.intersectObjects([...meshParts.keys()].filter(isVisible), false);
    if (matches.length) selectPart(meshParts.get(matches[0].object));
  });
  canvas.addEventListener("keydown", event => {
    const movement = { ArrowLeft: [.16, 0], ArrowRight: [-.16, 0], ArrowUp: [0, .12], ArrowDown: [0, -.12] }[event.key];
    const zoom = { "+": .86, "=": .86, "-": 1.16 }[event.key];
    if (!movement && !zoom && event.key !== "Home") return;
    event.preventDefault();
    if (event.key === "Home") {
      frameShip("overview");
      return;
    }
    clearCameraPreset();
    const orbit = new Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    if (movement) {
      orbit.theta += movement[0];
      orbit.phi = Math.max(.05, Math.min(controls.maxPolarAngle, orbit.phi + movement[1]));
    }
    if (zoom) orbit.radius = Math.min(controls.maxDistance, Math.max(controls.minDistance, orbit.radius * zoom));
    camera.position.setFromSpherical(orbit).add(controls.target);
    controls.update();
    schedule();
  });

  new ResizeObserver(resize).observe(stage);
  resize();
  for (const button of [...views, cutawayToggle, sailsToggle, fullToggle]) button.disabled = false;
  return { select, focus };
}

async function start() {
  const response = await fetch(page.dataset.partLabelsUrl);
  if (!response.ok) throw new Error(`Glossary: ${response.status}`);
  parts = (await response.json()).map((part, index) => ({ ...part, number: index + 1 }));
  for (const part of parts) {
    part.button = createPartButton(part, false);
    part.pin = createPartButton(part, true);
    part.row = document.createElement("li");
    part.row.append(part.button);
    partList.append(part.row);
    hotspots.append(part.pin);
  }
  for (const tab of tabs) tab.addEventListener("click", () => selectPart(parts.find(part => part.group === tab.dataset.partGroup)));
  const initialId = new URLSearchParams(location.search).get("part");
  selectPart(parts.find(part => part.id === initialId) || parts.find(part => part.id === "figurehead"));
  viewer = await createViewer();
  viewer.select(active);
  focusPart.hidden = false;
  focusPart.addEventListener("click", () => viewer.focus(active));
  document.querySelector("[data-ship-fallback]").hidden = true;
  status.hidden = true;
}

start().catch(error => {
  status.textContent = status.dataset.error;
  stage.querySelector("canvas")?.remove();
  console.error(error);
});
