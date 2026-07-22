import json
import os
import streamlit as st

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

# Detecta si está en Streamlit Cloud (con secrets configurados)
USE_GSHEETS = False
try:
    if hasattr(st, "secrets") and "gsheets_creds" in st.secrets:
        import gspread
        USE_GSHEETS = True
except:
    pass

if USE_GSHEETS:
    try:
        creds_dict = st.secrets["gsheets_creds"]
        sheet_id = st.secrets["gsheets_id"]

        gc = gspread.service_account_from_dict(creds_dict)
        sheet = gc.open_by_key(sheet_id).sheet1
    except Exception as e:
        st.error(f"Error conectando Google Sheets: {e}")
        USE_GSHEETS = False

# Si no está en Cloud, usa JSON local
if not USE_GSHEETS:
    DATA_DIR = os.path.dirname(__file__)
    DATA_FILE = os.path.join(DATA_DIR, "box_data.json")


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
    if USE_GSHEETS:
        try:
            cell = sheet.acell("A1")
            if cell and cell.value:
                data = json.loads(cell.value)
                return _migrate(data)
        except:
            pass
        return _default_data()
    else:
        if not os.path.exists(DATA_FILE):
            data = _default_data()
            save_data(data)
            return data
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return _migrate(data)


def save_data(data):
    if USE_GSHEETS:
        try:
            sheet.update("A1", [[json.dumps(data, ensure_ascii=False)]])
        except Exception as e:
            st.warning(f"Error guardando en Google Sheets: {e}")
    else:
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
