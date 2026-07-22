import json
import os

# En Streamlit Cloud, usa la carpeta persistente; en local, la carpeta actual
DATA_DIR = os.getenv("STREAMLIT_DATA_DIR", os.path.dirname(__file__))
DATA_FILE = os.path.join(DATA_DIR, "box_data.json")

ESTADOS = ["Libre", "Ocupado", "Reservado"]

ESTADO_COLOR = {
    "Libre": "green",
    "Ocupado": "red",
    "Reservado": "orange",
}

ESTADO_BG = {
    "Libre": ("rgba(34, 197, 94, 0.18)", "rgba(34, 197, 94, 0.55)"),
    "Ocupado": ("rgba(239, 68, 68, 0.18)", "rgba(239, 68, 68, 0.55)"),
    "Reservado": ("rgba(245, 158, 11, 0.18)", "rgba(245, 158, 11, 0.55)"),
}


def _make_box(box_id, numero, lado="izq"):
    return {
        "id": box_id,
        "numero": numero,
        "estado": "Libre",
        "lado": lado,
        "equipos": {},
        "notas": "",
    }


def _default_data():
    floors = []
    for i in range(1, 5):
        boxes = [
            _make_box(f"p{i}-a-{n}", str(n), "izq" if n % 2 == 1 else "der")
            for n in range(1, 4)
        ]
        floors.append(
            {
                "nombre": f"Piso {i}",
                "corredores": ["Corredor principal norte", "Corredor principal sur"],
                "pasillos": [
                    {"nombre": "Pasillo A", "boxes": boxes, "x": 0}
                ],
            }
        )
    return {"floors": floors, "equipamientos": []}


def _migrate(data):
    for floor in data.get("floors", []):
        if "pasillos" not in floor:
            floor["pasillos"] = [{"nombre": "Pasillo A", "boxes": floor.pop("boxes", [])}]
        floor.setdefault("corredores", ["Corredor principal norte", "Corredor principal sur"])
        for idx, pasillo in enumerate(floor["pasillos"]):
            pasillo.setdefault("x", idx)
            for i, box in enumerate(pasillo["boxes"]):
                box.pop("inquilino", None)
                box.pop("tamano", None)
                box.pop("precio", None)
                box.setdefault("lado", "izq" if i % 2 == 0 else "der")
                box.setdefault("equipos", {})
                box.setdefault("notas", "")
    data.setdefault("equipamientos", [])
    return data


def load_data():
    if not os.path.exists(DATA_FILE):
        data = _default_data()
        save_data(data)
        return data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    data = _migrate(data)
    save_data(data)
    return data


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def next_pasillo_nombre(floor):
    existing = {p["nombre"] for p in floor["pasillos"]}
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for letter in letters:
        candidate = f"Pasillo {letter}"
        if candidate not in existing:
            return candidate
    n = 1
    while f"Pasillo {n}" in existing:
        n += 1
    return f"Pasillo {n}"


def next_box_id(floor, pasillo):
    existing = {b["id"] for p in floor["pasillos"] for b in p["boxes"]}
    prefix = f"{floor['nombre']}-{pasillo['nombre']}".lower().replace(" ", "")
    n = 1
    while f"{prefix}-{n}" in existing:
        n += 1
    return f"{prefix}-{n}"


def next_box_numero(pasillo):
    existing = {b["numero"] for b in pasillo["boxes"]}
    n = 1
    while str(n) in existing:
        n += 1
    return str(n)


def next_pasillo_x(floor):
    if not floor["pasillos"]:
        return 0
    return max(p.get("x", 0) for p in floor["pasillos"]) + 1
