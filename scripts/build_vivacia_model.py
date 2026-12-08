"""Build the Vivacia gallery model and write a self-contained glTF binary.

Requires NumPy and Pillow. All geometry and material textures are generated
here. Coordinates are meters, with bow +X, up +Y, and starboard +Z.
"""

import io
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "assets" / "liveships" / "vivacia" / "vivacia.glb"
PARTS = (
    "hull", "keel", "stem", "figurehead", "bowsprit", "foredeck", "bulwark",
    "deck", "hatch", "hold", "stern", "rudder", "helm", "foremast",
    "mainmast", "mizzenmast", "yard", "sails", "shrouds", "rigging",
)
TAU = math.tau


class Model:
    def __init__(self):
        self.geometry = defaultdict(lambda: defaultdict(list))
        self.materials = {}
        self.images = []
        self.label_anchors = {}

    def anchor(self, part, point):
        self.label_anchors[part] = [float(value) for value in point]

    def material(self, name, color, *, texture=None, roughness=0.76, metal=0, double=False):
        surface = {
            "baseColorFactor": [*color, 1],
            "metallicFactor": metal,
            "roughnessFactor": roughness,
        }
        if texture is not None:
            surface["baseColorTexture"] = {"index": texture}
        self.materials[name] = {"name": name, "doubleSided": double, "pbrMetallicRoughness": surface}

    def mesh(self, part, material, points, faces, uv=None):
        points = np.asarray(points, dtype=np.float32)
        faces = np.asarray(faces, dtype=np.uint32)
        if not np.isfinite(points).all():
            raise ValueError(f"Invalid {part} vertex")
        normals = np.zeros_like(points)
        edges = points[faces[:, 1:]] - points[faces[:, :1]]
        area_vectors = np.cross(edges[:, 0], edges[:, 1])
        usable = np.linalg.norm(area_vectors, axis=1) > 1e-9
        faces, area_vectors = faces[usable], area_vectors[usable]
        for corner in range(3):
            np.add.at(normals, faces[:, corner], area_vectors)
        lengths = np.linalg.norm(normals, axis=1)
        zero = lengths <= 1e-10
        normals[~zero] /= lengths[~zero, None]
        normals[zero] = (0, 1, 0)
        if uv is None:
            uv = points[:, (0, 2)] * (0.3, 0.5)
        self.geometry[part][material].append((points, normals, np.asarray(uv), faces))

    def surface(self, part, material, sample, nu, nv, *, uv=lambda u, v: (u, v), flip=False):
        points, texcoords, faces = [], [], []
        for u in np.linspace(0, 1, nu + 1):
            for v in np.linspace(0, 1, nv + 1):
                points.append(sample(float(u), float(v)))
                texcoords.append(uv(float(u), float(v)))
        for i in range(nu):
            for j in range(nv):
                a = i * (nv + 1) + j
                b = a + nv + 1
                faces.extend(((a, b, b + 1), (a, b + 1, a + 1)))
        if flip:
            faces = [f[::-1] for f in faces]
        self.mesh(part, material, points, faces, texcoords)

    def tube(self, part, material, path, radii, sides=8, *, squash=1, cap=True):
        """A tapered round or elliptical spar, rope, or carved moulding."""
        path = np.asarray(path, dtype=float)
        if isinstance(radii, (int, float)):
            radii = [radii] * len(path)
        rings, texcoords, faces = [], [], []
        angles = np.linspace(0, TAU, sides, endpoint=False)
        transverse = None
        for i, (center, radius) in enumerate(zip(path, radii, strict=True)):
            tangent = path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]
            norm = np.linalg.norm(tangent)
            if norm < 1e-10:
                return
            tangent /= norm
            if transverse is None:
                axis = np.eye(3)[np.argmin(abs(tangent))]
                transverse = np.cross(axis, tangent)
            transverse -= tangent * np.dot(transverse, tangent)
            length = np.linalg.norm(transverse)
            if length < 1e-10:
                transverse = np.cross(np.eye(3)[np.argmin(abs(tangent))], tangent)
            transverse /= np.linalg.norm(transverse)
            other = np.cross(tangent, transverse)
            rings.extend(center + radius * (math.cos(a) * transverse + math.sin(a) * other * squash) for a in angles)
            texcoords.extend((i / max(1, len(path) - 1), j / sides) for j in range(sides))
        for i in range(len(path) - 1):
            for j in range(sides):
                a, b = i * sides + j, i * sides + (j + 1) % sides
                faces.extend(((a, b, b + sides), (a, b + sides, a + sides)))
        if cap:
            for j in range(1, sides - 1):
                start = (len(path) - 1) * sides
                faces.extend(((0, j + 1, j), (start, start + j, start + j + 1)))
        self.mesh(part, material, rings, faces, texcoords)

    def box(self, part, material, center, size):
        x, y, z = np.asarray(size) / 2
        corners = np.asarray([(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
                              (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]) + center
        points, faces, texcoords = [], [], []
        for a, b, c, d in ((3,2,1,0), (4,5,6,7), (0,1,5,4), (7,6,2,3), (4,7,3,0), (1,2,6,5)):
            i = len(points)
            points.extend(corners[[a, b, c, d]])
            faces.extend(((i, i + 1, i + 2), (i, i + 2, i + 3)))
            texcoords.extend(((0, 0), (1, 0), (1, 1), (0, 1)))
        self.mesh(part, material, points, faces, texcoords)

    def oval(self, part, material, center, scale, nu=18, nv=12):
        def sample(u, v):
            a = u * TAU
            b = 0.0001 + (math.pi - 0.0002) * v
            return np.asarray(center) + np.asarray(scale) * (math.sin(b) * math.cos(a), math.cos(b), math.sin(b) * math.sin(a))

        self.surface(part, material, sample, nu, nv, flip=False)

    def write(self, filename):
        document = {
            "asset": {"version": "2.0", "generator": "Kelsingra: build_vivacia_model.py"},
            "scene": 0,
            "scenes": [{"name": "Vivacia", "nodes": list(range(len(PARTS)))}],
            "nodes": [{"name": name} for name in (*PARTS, "starboard-shell")],
            "materials": list(self.materials.values()),
            "bufferViews": [],
            "accessors": [],
            "meshes": [],
            "buffers": [],
            "images": [],
            "textures": [],
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
        }
        document["nodes"][0]["children"] = [len(PARTS)]
        material_ids = {name: i for i, name in enumerate(self.materials)}
        packed = bytearray()

        def buffer_view(data, target=None):
            view = {"buffer": 0, "byteOffset": len(packed), "byteLength": len(data)}
            if target:
                view["target"] = target
            packed.extend(data)
            packed.extend(b"\0" * (-len(packed) % 4))
            document["bufferViews"].append(view)
            return len(document["bufferViews"]) - 1

        def accessor(values, layout, component, *, bounds=False, target=34962):
            entry = {"bufferView": buffer_view(values.tobytes(), target), "componentType": component,
                     "count": len(values), "type": layout}
            if bounds:
                entry.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
            document["accessors"].append(entry)
            return len(document["accessors"]) - 1

        for node in document["nodes"]:
            part = node["name"]
            if part in self.label_anchors:
                node["extras"] = {"labelAnchor": self.label_anchors[part]}
            primitives = []
            for material, pieces in self.geometry[part].items():
                positions, normals, texcoords, indices = [], [], [], []
                offset = 0
                for p, n, uv, faces in pieces:
                    positions.append(p)
                    normals.append(n)
                    texcoords.append(uv)
                    indices.append(faces + offset)
                    offset += len(p)
                vertices = np.concatenate(positions).astype("<f4")
                normals = np.concatenate(normals).astype("<f4")
                texcoords = np.concatenate(texcoords).astype("<f4")
                index_type, component = ("<u2", 5123) if offset <= 65535 else ("<u4", 5125)
                indices = np.concatenate(indices).astype(index_type).ravel()
                primitives.append({
                    "attributes": {"POSITION": accessor(vertices, "VEC3", 5126, bounds=True),
                                   "NORMAL": accessor(normals, "VEC3", 5126),
                                   "TEXCOORD_0": accessor(texcoords, "VEC2", 5126)},
                    "indices": accessor(indices, "SCALAR", component, target=34963),
                    "material": material_ids[material],
                })
            if primitives:
                node["mesh"] = len(document["meshes"])
                document["meshes"].append({"name": part, "primitives": primitives})

        for name, png in self.images:
            document["textures"].append({"source": len(document["images"]), "sampler": 0})
            document["images"].append({"name": name, "bufferView": buffer_view(png), "mimeType": "image/png"})
        document["buffers"] = [{"byteLength": len(packed)}]
        metadata = json.dumps(document, separators=(",", ":"), allow_nan=False).encode()
        metadata += b" " * (-len(metadata) % 4)
        size = 12 + 8 + len(metadata) + 8 + len(packed)
        filename.parent.mkdir(parents=True, exist_ok=True)
        with filename.open("wb") as out:
            out.write(struct.pack("<4sII", b"glTF", 2, size))
            out.write(struct.pack("<I4s", len(metadata), b"JSON"))
            out.write(metadata)
            out.write(struct.pack("<I4s", len(packed), b"BIN\0"))
            out.write(packed)


def make_materials(model):
    random = np.random.default_rng(327)
    rows, cols = 128, 256
    y, x = np.mgrid[:rows, :cols] / np.array([rows, cols])[:, None, None]
    wood = np.full((rows, cols), 219.0)
    for frequency, amplitude in ((5, 8), (18, 7), (61, 4)):
        offset = 1.6 * np.sin(TAU * x) + 0.9 * np.cos(3 * TAU * x)
        wood += amplitude * np.sin(TAU * frequency * y + offset + random.uniform(0, TAU))
    wood += random.normal(0, 3.5, (rows, cols))
    linen = 233 + 7 * np.sin(TAU * 8 * x) + 2.6 * np.cos(TAU * 61 * y)
    linen += random.normal(0, 3, (rows, cols))
    for name, image in (("Long-grain timber", wood), ("Linen canvas", linen)):
        png = io.BytesIO()
        Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)).convert("RGB").save(png, "PNG")
        model.images.append((name, png.getvalue()))

    for name, color in {
        "oak": (.32, .173, .083), "oak-light": (.44, .249, .112),
        "tarred-oak": (.135, .072, .041), "end-grain": (.24, .112, .050),
        "deck-oak": (.39, .24, .133), "deck-blond": (.53, .34, .195),
        "deck-dark": (.28, .157, .081), "teal": (.054, .165, .156),
        "hull-lining": (.29, .168, .085),
        "ivory": (.67, .57, .39), "wizardwood": (.66, .42, .233),
        "wizardwood-dark": (.46, .26, .128), "hair": (.064, .041, .029),
        "hair-edge": (.115, .073, .044), "green-paint": (.13, .24, .17),
    }.items():
        model.material(name, color, texture=0)
    for i, color in enumerate(((.28,.136,.062), (.325,.167,.074), (.368,.185,.078),
                               (.23,.104,.045), (.295,.145,.069), (.335,.177,.100))):
        model.material(f"plank-{i}", color, texture=0)
    model.material("linen", (.89, .77, .58), texture=1, roughness=.89, double=True)
    model.material("canvas-seams", (.58, .426, .274), roughness=.89)
    model.material("hemp", (.24, .145, .068), roughness=.94)
    model.material("stays", (.103, .065, .042), roughness=.93)
    model.material("iron", (.081, .074, .063), metal=.32)
    model.material("gilding", (.72, .412, .115), metal=.28, roughness=.60)
    model.material("glass", (.061, .129, .137), roughness=.36)
    model.material("shadow", (.053, .032, .021), roughness=.92)
    model.material("eye-ivory", (.69, .59, .43), roughness=.47)
    model.material("iris", (.088, .205, .126), roughness=.46)


# At each longitudinal station: waterline opening, maximum width, and sheer.
STATIONS = np.array([0, .035, .10, .18, .28, .40, .52, .64, .75, .83, .90, .95, .98, 1])
BEAM = np.array([2.72, 3.43, 4.18, 4.72, 5.05, 5.20, 5.27, 5.12, 4.68, 4.06, 3.24, 2.26, 1.08, .055])
SHEER = np.array([2.94, 2.70, 2.31, 1.87, 1.43, 1.20, 1.16, 1.30, 1.55, 1.86, 2.19, 2.48, 2.75, 3.03])


def station(values, t):
    """Monotone cubic interpolation keeps the ship's sheer and sections fair."""
    slope = np.diff(values) / np.diff(STATIONS)
    derivatives = np.zeros_like(values)
    derivatives[0], derivatives[-1] = slope[0], slope[-1]
    steps = np.diff(STATIONS)
    for j in range(1, len(values) - 1):
        if slope[j - 1] * slope[j] > 0:
            a, b = 2 * steps[j] + steps[j - 1], steps[j] + 2 * steps[j - 1]
            derivatives[j] = (a + b) / (a / slope[j - 1] + b / slope[j])
    i = min(max(np.searchsorted(STATIONS, t, side="right") - 1, 0), len(steps) - 1)
    h = steps[i]
    u = (t - STATIONS[i]) / h
    return ((2 * u**3 - 3 * u**2 + 1) * values[i] + (u**3 - 2 * u**2 + u) * h * derivatives[i]
            + (-2 * u**3 + 3 * u**2) * values[i + 1] + (u**3 - u**2) * h * derivatives[i + 1])


def hull_point(t, v, side, relief=0):
    z = station(BEAM, t) * math.sqrt(v * (2 - v)) * (1 - .045 * v**5)
    low = -3.11 + 1.23 * abs(2 * t - 1)**8
    high = station(SHEER, t)
    x = -20.20 + 40.50 * t + (3.2 * (1 - t)**7 - 4.1 * t**7) * (1 - v)**1.28
    return x, low + (high - low) * v, side * (z + relief * min(1, 30 * v) * min(1, 220 * (1 - t)))


def rail_path(t0, t1, v, side, *, relief=0, lift=0, nodes=63):
    result = []
    for t in np.linspace(t0, t1, nodes):
        x, y, z = hull_point(t, v, side, relief)
        result.append((x, y + lift, z))
    return result


def build_hull(model):
    model.anchor("hull", hull_point(.57, 11.5/21, 1, .013))
    for side, group in ((1, "starboard-shell"), (-1, "hull")):
        model.surface(group, "tarred-oak", lambda u, v: hull_point(u, v, side, -.016), 80, 28, flip=side < 0)
        model.surface(group, "tarred-oak", lambda u, v: hull_point(u, v, side, -.074), 80, 28, flip=side > 0)
        for row in range(16):
            low, high = (row + .025) / 16, (row + .977) / 16
            model.surface(group,"hull-lining",lambda u,v: hull_point(u,low+(high-low)*v,side,-.100),
                          71,2,flip=side>0,uv=lambda u,v:(u*5,v*.2+row*.27))
        for row in range(21):
            low, high = (row + .035) / 21, (row + .964) / 21
            cuts = [0, *(x / 40 for x in range(4 + row % 4, 40, 5)), 1]
            for segment, (a, b) in enumerate(zip(cuts, cuts[1:])):
                start = a + (0 if a == 0 else .0003)
                end = b - (0 if b == 1 else .0003)
                model.surface(group, f"plank-{(7 * row + 3 * segment + (row * segment) % 5) % 6}",
                              lambda u, v: hull_point(start + (end - start) * u, low + (high - low) * v, side, .013),
                              max(3, int((b - a) * 72)), 2, flip=side < 0,
                              uv=lambda u, v: (u * .84 + segment * .27, v * .17 + row * .29))
        for low, high, material in ((.735,.909,"teal"), (.913,.946,"end-grain")):
            model.surface(group, material, lambda u, v: hull_point(u, low + (high-low) * v, side, .052), 92, 4, flip=side < 0,
                          uv=lambda u, v: (u * 6, v))
        for v, thickness, material in ((.732,.047,"gilding"), (.756,.027,"ivory"), (.902,.032,"ivory"),
                                       (.930,.055,"oak-light"), (.975,.096,"oak-light"), (.617,.055,"tarred-oak")):
            model.tube(group, material, rail_path(.001,.999,v,side,relief=.061), thickness, 7)
        for t in np.linspace(.80, .977, 8):
            # Scrollwork follows the curved hull instead of floating on a flat decal.
            for turn in (1, -1):
                points = []
                for a in np.linspace(.1, 1, 30):
                    u = t + turn * .0115 * a * math.sin(a * TAU * 1.42)
                    v = .828 + .061 * a * math.cos(a * TAU * 1.42)
                    points.append(hull_point(u, v, side, .070))
                model.tube(group, "gilding", points, np.linspace(.012, .034, len(points)), 5)
        for t in (*np.linspace(.055,.72,22), *np.linspace(.76,.948,11)):
            for v in (.694, .945):
                x, y, z = hull_point(t, v, side, .057)
                model.oval(group, "gilding", (x,y,z), (.039,.039,.023), 8, 6)

    def transom(u, v):
        x, y, width = hull_point(0, v, 1)
        return x, y, (2 * u - 1) * width

    for j in range(20):
        low, high = (j + .015) / 20, (j + .985) / 20
        model.surface("stern", f"plank-{j%6}", lambda u, v: transom(u, low + (high-low)*v), 14, 2)

    keel = [hull_point(t, 0, 0) for t in np.linspace(0, 1, 75)]
    model.tube("keel", "tarred-oak", keel, .245, 10, squash=.83)
    model.tube("keel", "oak-light", [(x,y-.195,z) for x,y,z in keel], .119, 8)
    x, y, z = keel[len(keel)//2]
    model.anchor("keel", (x, y-.195, z+.119))
    for t, part in ((1, "stem"), (0, "stern")):
        line = [hull_point(t, v, 0) for v in np.linspace(0, 1, 32)]
        model.tube(part, "end-grain", line, np.linspace(.31,.225,len(line)), 10)
        model.tube(part, "ivory", [(x + (.22 if t == 1 else -.22),y+.025,z) for x,y,z in line], .034, 6)
        if part == "stem":
            x, y, z = line[10]
            model.anchor(part, (x, y, z+.24))


def deck_surface(t, s, lift=0):
    x,y,z = hull_point(t,.975,1)
    return x, y + lift + .16 * (1 - s*s), z * s


def planked_deck(model, part, start, end, lift):
    width = .74 if part == "hold" else 1
    for i in range(29):
        low, high = -1 + 2 * (i + .017) / 29, -1 + 2 * (i + .983) / 29
        cuts = [start, *(x / 36 for x in range(i % 4, 36, 4) if start + .002 < x / 36 < end - .002), end]
        for k, (a,b) in enumerate(zip(cuts,cuts[1:])):
            model.surface(part, ("deck-oak","deck-blond","deck-dark","deck-oak")[(5*i+7*k)%4],
                          lambda u,v: deck_surface(a + .0003 + (b-a-.0006)*u, (low + (high-low)*v)*width, lift),
                          max(3,int((b-a)*60)), 1, flip=True,
                          uv=lambda u,v: (u, v * .29 + i * .41))


def build_decks(model):
    planked_deck(model,"deck", .006,.994, 0)
    planked_deck(model,"deck", .004,.209, 1.05)
    planked_deck(model,"foredeck", .781,.997, .65)
    model.anchor("deck", deck_surface(.53, .48))
    model.anchor("foredeck", deck_surface(.87, .24, .65))
    x, y, z = hull_point(.64, .981, 1)
    model.anchor("bulwark", (x, y+.62, z))
    for t, lift, group in ((.209,1.05,"deck"), (.781,.65,"foredeck")):
        model.surface(group,"oak", lambda u,v: deck_surface(t,2*u-1,v*lift), 24, 5, flip=t>.5)
        for direction in (-1,1):
            x,y,z = deck_surface(t,direction*.6)
            for n in range(5):
                center = (x + (.22-.16*n)*(-1 if t>.5 else 1), y + lift*(n+1)/5 - .04, z)
                model.box(group,"deck-blond",center,(.29,.14,.98))

    for side in (-1,1):
        for start,end,lift in ((.006,.207,1.05),(.211,.777,0),(.784,.994,.65)):
            for v in (0,.62):
                model.tube("bulwark","oak-light",rail_path(start,end,.981,side,lift=lift+v),.079,8)
            model.tube("bulwark","end-grain",rail_path(start,end,.981,side,lift=lift+.24),.046,6)
            count = max(4,int(50*(end-start)))
            for t in np.linspace(start,end,count):
                x,y,z = hull_point(t,.981,side)
                model.tube("bulwark","oak",[(x,y+lift,z),(x,y+lift+.62,z)],.056,7)

    for x in (.9,-5.1):
        y = 1.16
        model.box("hatch","end-grain",(x,y+.20,0),(2.67,.35,2.94))
        for z in np.linspace(-1.32,1.32,10):
            model.box("hatch","deck-blond",(x,y+.395,z),(2.43,.115,.268))
        for u in (-1.12,0,1.12):
            model.box("hatch","oak-light",(x+u,y+.482,0),(.114,.094,2.77))
        if x > 0:
            model.anchor("hatch", (x, y+.482+.094/2, .45))

    for n in range(11):
        y = 1.76 + .031 * n
        model.box("foredeck","end-grain",(12.5+n*.24,y,0),(.232,.23,1.03))
    for x in (8.2,14.9,17):
        for z in (-.5,.5):
            t=(x+20.2)/40.5
            y = deck_surface(t,0,.65 if t>.78 else 0)[1]
            model.box("foredeck","oak",(x,y+.42,z),(.20,.80,.19))
    model.tube("foredeck","oak-light",[(14.9,2.91,-.92),(14.9,2.91,.92)],.13,12)


def build_hold(model):
    for t in np.linspace(.12,.89,16):
        for side in (-1,1):
            branch = []
            for v in np.linspace(.026,.92,24):
                x,y,z = hull_point(t,v,side)
                branch.append((x,y+.10,z*.95))
            model.tube("hold","oak-light",branch,.112,7)
    planked_deck(model,"hold", .11,.92, -2.52)
    for x in np.linspace(-15,15,10):
        t = (x+20.2)/40.5
        _,y,z = hull_point(t,.81,1)
        model.tube("hold","oak",[(x,y,-z*.92),(x,y,z*.92)],.122,8)

    for x,z in ((-3.9,-1.2),(-2.5,-1.2),(2.3,-2.0),(3.7,-2.0),(3.65,-.63),(5.1,-2.2),(7.3,-1.4)):
        y = deck_surface((x+20.2)/40.5,0,-2.52)[1]
        model.tube("hold","deck-blond",[(x,y + dy,z) for dy in (0,.13,.49,.90,1.03)],
                   (.37,.42,.45,.42,.37),14)
        for dl in (.11,.32,.72,.91):
            model.tube("hold","iron",[(x,y+dl,z),(x,y+dl+.052,z)],.431 if dl in (.32,.72) else .409,14)
        for a in np.linspace(0,TAU,14,endpoint=False):
            model.tube("hold","end-grain",[(x+d*math.cos(a),y+dy,z+d*math.sin(a))
                       for d,dy in ((.378,0),(.451,.5),(.378,1.02))],.009,4,cap=False)
    for x,z,height in ((-1.6,1.3,.81),(-1.55,2.38,.76),(1.2,-.74,.73),(.9,2.16,.68),(4.16,1.25,.78),(6.3,1.53,.71)):
        y = deck_surface((x+20.2)/40.5,0,-2.52)[1]
        model.box("hold","oak-light",(x,y + height/2,z),(1.07,height,.91))
        if x == 4.16:
            model.anchor("hold", (x, y+height, z))
        for u in (-.47,.47):
            model.box("hold","end-grain",(x+u,y+height*.53,z),(.10,height*1.06,1.0))
        for a in (-1,1):
            model.box("hold","tarred-oak",(x,y+height*.52,z+a*.46),(1.10,.075,.033))


def stern_window(model, anchor, scale, side=0):
    x,y,z = anchor
    w,h = scale
    def point(u,v,offset=0):
        return (x + u, y + v, z + side*offset) if side else (x-offset,y+v,z+u)

    curve = [(-w/2,0),(w/2,0),(w/2,h*.73)]
    curve += [(math.cos(a)*w/2,h*.73+math.sin(a)*h*.27) for a in np.linspace(.08,math.pi,17)]
    curve.append((-w/2,0))
    frame = [point(u,v,.05) for u,v in curve]
    model.tube("stern","gilding", frame,.027,7)
    bed = [point(0,h*.44,.028),*(point(u,v,.028) for u,v in curve)]
    faces = [(0,i,i+1) for i in range(1,len(bed)-1)]
    if side < 0:
        faces = [f[::-1] for f in faces]
    model.mesh("stern","glass",bed,faces)
    for u in (-.18*w,.18*w):
        model.tube("stern","ivory",[point(u,.014,.057),point(u,h*.92,.057)],.015,5)
    model.tube("stern","ivory",[point(-w*.49,h*.39,.060),point(w*.49,h*.39,.060)],.015,5)


def build_stern(model):
    for side in (-1,1):
        def wall(u,v):
            x = -20.20 + u * 7.65
            return x, 3.32-.84*u+v*1.86, side * (2.73 + .94*u + .10*v)

        model.surface("stern","oak",wall,25,12,flip=side<0)
        for n in range(7):
            u = .071 + n * .142
            x,y,z=wall(u,.14)
            stern_window(model,(x,y,z+side*.07),(.63,1.02),side)
            if side == 1 and n == 2:
                model.anchor("stern", (x, y+1.02*.44, z+.07+.028))
        for v,mat,width in ((.03,"oak-light",.076),(.085,"teal",.104),(.13,"ivory",.032),
                            (.80,"gilding",.034),(.97,"oak-light",.087)):
            model.tube("stern",mat,[wall(u,v) for u in np.linspace(0,1,24)],width,8)

    model.surface("stern","oak",lambda u,v:(-20.20-.14*v,3.32+1.86*v,(u*2-1)*(2.73+.10*v)),20,11)
    for z in np.linspace(-2.24,2.24,6):
        stern_window(model,(-20.33,3.61,z),(.65,1.19))
    for y, radius, mat in ((3.33,.092,"end-grain"),(3.53,.116,"teal"),(3.68,.035,"ivory"),(5.06,.040,"gilding"),(5.20,.103,"oak-light")):
        model.tube("stern",mat,[(-20.36,y,-2.87),(-20.36,y,2.87)],radius,8)
    model.surface("deck","deck-oak",lambda u,v:(-20.31+7.81*u,5.18-.84*u,(2*v-1)*(2.87+.91*u)),35,15,flip=True,
                  uv=lambda u,v:(u*2,v*3))
    for side in (-1,1):
        rail = [(-20.18+u*7.62,5.66-.84*u,side*(2.87+.90*u)) for u in np.linspace(0,1,25)]
        model.tube("bulwark","oak-light",rail,.071,7)
        for x,y,z in rail[::2]:
            model.tube("bulwark","end-grain",[(x,y-.49,z),(x,y,z)],.045,6)
    model.tube("bulwark","oak-light",[(-20.20,5.66,-2.87),(-20.20,5.66,2.87)],.071,7)

    rudder = [(-18.12,-3.15,0),(-16.56,-3.07,0),(-17.12,-1.73,0),(-18.55,.74,0),(-18.88,.79,0)]
    points = [(x,y,z+d) for d in (-.14,.14) for x,y,z in rudder]
    faces = [(0,1,2),(0,2,3),(0,3,4),(5,7,6),(5,8,7),(5,9,8)]
    for i in range(5):
        n=(i+1)%5
        faces.extend(((i,i+5,n+5),(i,n+5,n)))
    model.mesh("rudder","oak",points,[f[::-1] for f in faces])
    model.anchor("rudder", (-17.8, -2.37, .14))
    model.tube("rudder","tarred-oak",[(-17.05,-3.09,0),(-18.54,.78,0),(-19.14,1.87,0)],.146,9)
    for y in (-1.5,-.55,.33):
        x = -17.05 + (y + 3.09) / 3.87 * -1.49
        model.tube("rudder","iron",[(x-.45,y,0),(x+.24,y,0)],.20,8,squash=.51)

    center = (-12.95,3.59,0)
    rim=[(center[0],center[1]+math.cos(a)*.54,center[2]+math.sin(a)*.54) for a in np.linspace(0,TAU,37)]
    model.tube("helm","oak-light",rim,.046,8,cap=False)
    model.tube("helm","gilding",[(x+.038,y,z) for x,y,z in rim],.016,6,cap=False)
    model.tube("helm","oak",[(center[0]+.29,2.49,0),(center[0]+.29,3.60,0),center],.108,9)
    for a in np.linspace(0,TAU,8,endpoint=False):
        grip=(center[0],center[1]+math.cos(a)*.67,center[2]+math.sin(a)*.67)
        model.tube("helm","end-grain",[center,grip],.033,6)
        model.oval("helm","oak-light",grip,(.054,.057,.057),9,6)
    model.tube("helm","gilding",[(center[0]-.085,center[1],0),(center[0]+.085,center[1],0)],.117,12)
    model.anchor("helm", (center[0]+.085, center[1], center[2]))


def face_loft(model, material, rings, *, face=False):
    # These rings follow the crown, cheek, jaw and temple profile of the carving.
    levels = [row[0] for row in rings]
    radius = np.asarray(rings)[:, 1:]

    def sculpt(u, v):
        y = levels[0] + v*(levels[-1]-levels[0])
        i=min(np.searchsorted(levels,y,side="right")-1,len(levels)-2)
        p=(y-levels[i])/(levels[i+1]-levels[i])
        a,b,c,d=radius[[max(0,i-1),i,i+1,min(i+2,len(levels)-1)]]
        back, front, width = .5*((2*b)+(-a+c)*p+(2*a-5*b+4*c-d)*p*p+(-a+3*b-3*c+d)*p**3)
        angle = TAU*u
        z=width*math.sin(angle)
        cos=math.cos(angle)
        x=back+(front-back)*(.5+.5*cos)
        if face:
            def bump(height, length, span, strength):
                return strength * math.exp(-((y-height)/length)**2-(z/span)**2)*max(0,cos)**4

            x += (bump(3.367,.083,.063,.081)+bump(3.315,.032,.061,.057)+bump(3.286,.027,.092,.022)
                  +bump(3.208,.021,.082,.032)+bump(3.182,.019,.079,.025))
        return x,y,z

    model.surface("figurehead", material, sculpt, 42, 34, flip=True,
                  uv=lambda u,v:(v*.43,u*.46))


def build_figurehead(model):
    part = "figurehead"
    stem = [hull_point(1,v,0) for v in (.29,.42,.58,.72,.86,.97)]
    for side in (-1,1):
        trace = [(x+.30,y,side*(.065+.32*i/len(stem))) for i,(x,y,_) in enumerate(stem)]
        model.tube(part,"wizardwood-dark",trace,np.linspace(.060,.22,len(trace)),11,squash=.63)
        for i in range(5):
            x,y,_=stem[i]
            path=[]
            for a in np.linspace(0,1,24):
                path.append((x+.41+.16*a+math.sin(math.pi*a)*.25,
                             y+.12+a*(.37+i*.044)+.12*math.sin(a*TAU),
                             side*(.11+(i*.059+.37)*math.sin(a*math.pi*.76))))
            model.tube(part,"gilding",path,[.009+.040*math.sin(math.pi*a) for a in np.linspace(0,1,24)],8,squash=.66)

    # The bust lies just ahead of the raked stem, not on the bowsprit.
    face_loft(model,"wizardwood-dark",[
        (1.10,18.50,18.77,.09),(1.32,18.72,19.04,.31),(1.60,19.17,19.63,.43),
        (1.84,19.49,19.99,.49),(2.07,19.58,20.19,.50),(2.26,19.66,20.46,.52),
        (2.47,19.84,20.53,.56),(2.66,19.97,20.49,.55),(2.81,20.10,20.43,.39),
        (2.89,20.16,20.40,.26),(2.96,20.20,20.43,.19),
    ])
    model.tube(part,"wizardwood",[(20.34,2.77,0),(20.40,2.98,0),(20.48,3.14,0)],(.215,.166,.195),20)
    face_loft(model,"wizardwood",[
        (3.025,20.34,20.64,.09),(3.10,20.30,20.76,.156),(3.19,20.30,20.80,.207),
        (3.30,20.29,20.82,.239),(3.41,20.29,20.83,.246),(3.52,20.29,20.84,.232),
        (3.62,20.32,20.78,.209),(3.70,20.39,20.72,.137),(3.745,20.50,20.62,.024),
    ],face=True)
    for side in (-1,1):
        z = side
        model.oval(part,"wizardwood-dark",(20.830,3.283,z*.052),(.021,.009,.017),10,8)
        model.oval(part,"eye-ivory",(20.805,3.444,z*.113),(.025,.023,.050),14,10)
        model.oval(part,"iris",(20.826,3.447,z*.106),(.016,.021,.018),12,10)
        model.oval(part,"hair",(20.839,3.447,z*.107),(.009,.011,.008),10,8)
        brow=[(20.818+.010*math.sin(a*math.pi)-.040*a*a,3.477+.026*math.sin(a*math.pi),z*(.041+.132*a)) for a in np.linspace(0,1,11)]
        model.tube(part,"hair-edge",brow,np.linspace(.011,.005,len(brow)),7)
        model.oval(part,"wizardwood",(20.468,3.365,z*.231),(.066,.102,.030),16,10)
        model.tube(part,"wizardwood",[(20.23,2.69,z*.43),(20.31,2.55,z*.54),(20.22,2.28,z*.56),
                 (20.13,2.11,z*.48),(20.30,2.065,z*.34),(20.35,2.020,z*.16)],
                   (.14,.132,.112,.110,.096,.072),12)
        model.oval(part,"wizardwood",(20.36,2.023,z*.115),(.094,.073,.142),17,11)

        # Overlapping leaves and curved incisions suggest carved, gathered fabric.
        for n in range(4):
            path=[]
            for a in np.linspace(0,1,24):
                path.append((20.355+.195*math.sin(math.pi*a*.84)-.039*n,
                             2.72-.61*a-.061*n,z*(.44*(1-a)+.096*a+n*.018)))
            model.tube(part,"wizardwood" if n%2 else "gilding",path,.020 if n%2 else .012,7)

    model.tube(part,"wizardwood-dark",[(20.777,3.206,-.074),(20.813,3.198,-.034),(20.823,3.199,0),
               (20.813,3.198,.034),(20.777,3.206,.074)],.009,8)
    model.oval(part,"gilding",(20.59,2.238,0),(.053,.091,.085),16,12)
    model.oval(part,"green-paint",(20.633,2.238,0),(.023,.054,.052),14,10)
    model.anchor(part, (20.847, 3.447, .107))

    # Dark curls fall over the nape and trail toward the aft face of the stem.
    face_loft(model,"hair",[
        (2.55,19.92,20.20,.17),(2.64,19.95,20.25,.32),(2.82,20.00,20.30,.36),
        (3.00,20.07,20.32,.35),(3.19,20.13,20.39,.28),(3.45,20.18,20.49,.27),
        (3.59,20.23,20.68,.25),(3.74,20.30,20.72,.212),(3.80,20.49,20.60,.021),
    ])
    for side in (-1,1):
        for n in range(11):
            curls=[]
            for a in np.linspace(0,1,44):
                curls.append((20.71-.046*n-.59*a+.064*math.sin(17*a+n*.37),
                              3.75-.030*n-a*(.87+.030*n),
                              side*(.11+.018*n+.083*math.sin(14*a+n*.24)+.148*a)))
            color="hair-edge" if n in (1,4,8) else "hair"
            model.tube(part,color,curls,[.017+.053*math.sin(a*math.pi*.88) for a in np.linspace(0,1,44)],9)


def tension_line(model, part, a, b, radius=.024, sag=.07, material="stays"):
    a,b = np.asarray(a),np.asarray(b)
    points=[]
    for t in np.linspace(0,1,11):
        p = np.array((1-t)*a+t*b, dtype=float)
        p[1] -= sag * 4*t*(1-t)
        points.append(p)
    model.tube(part,material,points,radius,5,cap=False)
    return points[len(points)//2]


def brace_point(x, y, span, advance=0):
    angle = math.radians(39)
    return (x + math.cos(angle)*advance-math.sin(angle)*span, y,
            math.cos(angle)*span+math.sin(angle)*advance)


def square_sail(model, x, top, depth, half_width):
    def cloth(u,v):
        side=2*u-1
        belly = math.sin(math.pi*v)**.83 * (1-.52*abs(side)**2)
        return brace_point(x,top-depth*v+.81*abs(math.sin(math.pi*u))*v**2,
                           side*half_width*(1+.11*v-.085*math.sin(math.pi*v)),
                           .19+.92*belly+.025*math.sin(u*TAU*7)*math.sin(math.pi*v))

    model.surface("sails","linen",cloth,48,24)
    for u in np.linspace(.12,.88,7):
        model.tube("sails","canvas-seams",[cloth(u,v) for v in np.linspace(.02,.98,28)],.012,4,cap=False)
    for u in (0,1):
        model.tube("sails","canvas-seams",[cloth(u,v) for v in np.linspace(0,1,32)],.035,6)
    for v in (0,1):
        model.tube("sails","canvas-seams",[cloth(u,v) for u in np.linspace(0,1,42)],.028,6)
    model.tube("yard","oak-light",[brace_point(x,top+.12,z) for z in (-half_width-.38,0,half_width+.38)],
               (.079,.138,.079),12)
    if x < 0 and top < 13:
        model.anchor("sails", cloth(33/48, 13/24))
        model.anchor("yard", brace_point(x, top+.12, half_width*.68))
    for z in np.linspace(-half_width,half_width,15):
        model.tube("rigging","hemp",[brace_point(x,top+.09,z),brace_point(x,top-.20,z,.14)],.023,5)
    return cloth(0,1), cloth(1,1)


def lateen_sail(model):
    def shape(u,v):
        # Head is laced to the sloping yard, with the foot breaking aft.
        front = np.array([-10.9,5.64,0.11])
        head = np.array([-19.82,13.9,.11])
        clew = np.array([-19.28,5.48,.50])
        point = front*(1-u)+u*((1-v)*head+v*clew)
        point[1] += .63 * math.sin(math.pi*u)*v*v
        point[2] += 1.05 * math.sin(math.pi*u)*math.sin(math.pi*v)
        return point

    model.surface("sails","linen",shape,32,25)
    for v in (0,.18,.35,.53,.70,.86,1):
        model.tube("sails","canvas-seams",[shape(u,v) for u in np.linspace(.015,1,37)],.032 if v in (0,1) else .012,6)
    model.tube("sails","canvas-seams",[shape(1,v) for v in np.linspace(0,1,37)],.028,6)
    top = np.array(shape(1,0)); top[1]+=.13
    low = np.array(shape(0,0)); low[1]+=.11
    model.tube("yard","oak-light",[low*.99+top*.01,(low+top)/2,top],(.09,.123,.059),11)
    return shape(1,0),shape(1,1)


def rig_ship(model):
    spars = (("foremast",9.05,1.61,16.55), ("mainmast",-4.42,1.27,17.54), ("mizzenmast",-15.75,4.77,14.52))
    sail_specs=((9.05,15.0,3.78,3.05), (9.05,11.05,5.17,4.52),
                (-4.42,15.83,3.82,3.44),(-4.42,11.88,5.40,4.89))
    tips=[]
    for x,y,depth,width in sail_specs:
        tips.append((x,y,depth,width,square_sail(model,x,y,depth,width)))
    lateen_top,lateen_clew=lateen_sail(model)
    for part,x,foot,top in spars:
        y = foot + .67*(top-foot)
        model.tube(part,"oak-light",[(x,foot-.48,0),(x,foot+.12,0),(x-.04,y,0),(x-.28,top,0)],
                   (.234,.218,.141,.064),16)
        model.anchor(part, (x-.02, foot+.18*(top-foot), .10))
        model.tube(part,"end-grain",[(x,foot-.05,0),(x,foot+.34,0)],.28,14)
        if part != "mizzenmast":
            deck = foot+.69*(top-foot)
            model.tube(part,"deck-blond",[(x-.08,deck,0),(x-.08,deck+.115,0)],.59,17)
            model.tube(part,"tarred-oak",[(x-.09,deck+.115,0),(x-.09,deck+.16,0)],.62,17)
        model.oval(part,"gilding",(x-.28,top+.02,0),(.082,.12,.082),12,10)
        for n in range(1,9):
            height=foot+(top-foot)*n/10
            rad=.226-(.139*n/10)
            model.tube("rigging","hemp",[(x-.028*n,height,0),(x-.028*n,height+.068,0)],rad,12)

        for side in (-1,1):
            shroud_top=np.array((x-.13,foot+.72*(top-foot),side*.25))
            attachments=[]
            for j in range(5):
                t = (x+20.20 - .47 - j*.57)/40.50
                hx,hy,hz=hull_point(t,.918,side,.14)
                anchor=np.array((hx,hy,hz))
                attachments.append(anchor)
                middle = tension_line(model,"shrouds",anchor,shroud_top+(j*.087,0,0),.028,.014)
                if part == "mainmast" and side == 1 and j == 2:
                    model.anchor("shrouds", middle)
                model.tube("shrouds","iron",[(hx-.03,hy-.42,hz*.998),(hx,hy,hz)],.042,6)
                model.oval("shrouds","end-grain",(hx,hy+.12,hz),(.104,.124,.061),10,8)
            rail=[(x,y+.01,z) for x,y,z in attachments]
            model.tube("shrouds","oak-light",rail,.078,7)
            far_point=shroud_top+(.348,0,0)
            for n in range(1,13):
                p=n/14
                a=attachments[0]*(1-p)+shroud_top*p
                b=attachments[-1]*(1-p)+far_point*p
                tension_line(model,"shrouds",a,b,.017,.027,"hemp")

        for side in (-1,1):
            model.tube(part,"deck-blond",[(x+.29,foot,side*.32),(x+.29,foot+.46,side*.32)],.038,7)

    spar = [(17.67,3.44,0),(20.40,3.98,0),(25.57,5.79,0),(28.98,6.84,0)]
    model.tube("bowsprit","oak-light",spar,(.29,.26,.15,.063),16)
    model.anchor("bowsprit", (np.asarray(spar[1])+np.asarray(spar[2]))/2)
    model.oval("bowsprit","gilding",spar[-1],(.095,.067,.067),11,8)
    for dot in (.08,.23,.50,.71,.89):
        a,b=np.asarray(spar[1]),np.asarray(spar[-1])
        p=(1-dot)*a+dot*b
        model.tube("bowsprit","hemp",[p,p+(.13,.041,0)],.263-.18*dot,13)

    for side in (-1,1):
        tension_line(model,"rigging",(21.2,4.24,0),(18.2,3.23,side*2.41),.040,.065,"hemp")
        tension_line(model,"rigging",(26.1,5.93,0),(18.9,3.38,side*1.31),.033,.22)
        tension_line(model,"rigging",(28.95,6.83,0),(20.5,1.61,0),.025,.36)
        tension_line(model,"rigging",(25.65,5.94,side*.045),(8.81,16.30,side*.10),.036,.19)
        tension_line(model,"rigging",(21.9,4.65,side*.09),(9.00,13.60,side*.16),.032,.17)
        tension_line(model,"rigging",(9.35,5.11,side*.05),(-4.67,17.37,side*.21),.034,.24)
        tension_line(model,"rigging",(-4.01,5.39,side*.07),(-15.98,14.31,side*.16),.026,.30)

    for x,y,depth,width,corners in tips:
        top=16.35 if x>0 else 17.34
        for side, corner in zip((-1,1),corners):
            yard_tip=brace_point(x,y+.11,side*(width+.29))
            tension_line(model,"rigging",yard_tip,(x-.13,min(top,y+2.8),0),.021,.060)
            middle = tension_line(model,"rigging",yard_tip,(x-5.20,2.05,side*3.15),.022,.100)
            if x < 0 and y < 13 and side == 1:
                model.anchor("rigging", middle)
            tension_line(model,"rigging",corner,(x-2.95,max(2.50,y-depth-1.35),side*3.53),.023,.09,"hemp")
    tension_line(model,"rigging",lateen_top,(-16.00,14.41,0),.025,.10)
    tension_line(model,"rigging",lateen_clew,(-20.28,5.66,-.68),.026,.05,"hemp")
    tension_line(model,"rigging",lateen_clew,(-20.28,5.66,.68),.026,.05,"hemp")


def main():
    model = Model()
    make_materials(model)
    build_hull(model)
    build_decks(model)
    build_hold(model)
    build_stern(model)
    build_figurehead(model)
    rig_ship(model)
    model.write(OUTPUT)
    print(OUTPUT.relative_to(ROOT), f"({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
