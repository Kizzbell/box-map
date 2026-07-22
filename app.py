import html

import streamlit as st

from storage import (
    ESTADOS,
    load_data,
    save_data,
    next_box_id,
    next_box_numero,
    next_pasillo_nombre,
    next_pasillo_x,
)

st.set_page_config(
    page_title="Mapa de boxes",
    page_icon=":material/inventory_2:",
    layout="wide",
)

if "data" not in st.session_state:
    st.session_state.data = load_data()

data = st.session_state.data
data.setdefault("equipamientos", [])


def persist():
    save_data(data)


# ---------------------------------------------------------------- Tema / colores
DARK = getattr(st.context, "theme", None) and st.context.theme.type == "dark"

if DARK:
    WALL = "#3a4a50"
    TEXT = "#e6edf0"
    MUTED = "#8ba3ab"
    PLAN_BG = "#0e1416"
    CORR_FILL = "#c9a94a"      # corredores principales (amarillo apagado)
    CORR_BORDER = "#e0c667"
    BAR = "#c3d0d5"            # pasillo vertical (claro para contrastar)
    BOX_FILL = "#e5484d"       # box (rojo)
    BOX_TX = "#ffffff"
    DOT = "#fde0a3"
    ACCENT = "#2dd4bf"
else:
    WALL = "#b7c4c9"
    TEXT = "#1a2b32"
    MUTED = "#5f7178"
    PLAN_BG = "#eef3f4"
    CORR_FILL = "#f4d35e"
    CORR_BORDER = "#d9b53f"
    BAR = "#2b3a41"
    BOX_FILL = "#e5484d"
    BOX_TX = "#ffffff"
    DOT = "#7a1f22"
    ACCENT = "#0d9488"

# geometria del plano
BOX = 48        # lado del box (cuadrado rojo)
VGAP = 10       # separacion vertical entre boxes
BARW = 16       # ancho de la barra vertical (pasillo)
CORR_H = 24     # alto del corredor principal
COLGAP = 46     # espacio entre pasillos
PAD = 30


# ---------------------------------------------------------------- Componente interactivo
# Renderiza el plano (HTML) y emite eventos de click de vuelta a Python:
#  - clicked: id del box  -> abrir editor
#  - add:     "idx:lado"  -> agregar box a ese lado del pasillo
#  - pasillo: idx         -> renombrar / reposicionar pasillo
_PLAN_JS = """
export default function (component) {
  const { data, parentElement, setTriggerValue } = component
  const root = parentElement.querySelector('#plan-root')
  if (!root) return
  root.innerHTML = (data && data.html) || ''
  root.onclick = (e) => {
    const b = e.target.closest('[data-box]')
    if (b) { setTriggerValue('clicked', b.getAttribute('data-box') + '#' + Date.now()); return }
    const a = e.target.closest('[data-add]')
    if (a) { setTriggerValue('add', a.getAttribute('data-add') + '#' + Date.now()); return }
    const p = e.target.closest('[data-pasillo]')
    if (p) { setTriggerValue('pasillo', p.getAttribute('data-pasillo') + '#' + Date.now()); return }
  }
}
"""

_PLAN_COMPONENT = st.components.v2.component(
    "box_floor_plan",
    html="<div id='plan-root'></div>",
    js=_PLAN_JS,
)


def plan_component(plan_html, key):
    return _PLAN_COMPONENT(
        data={"html": plan_html},
        key=key,
        on_clicked_change=lambda: None,
        on_add_change=lambda: None,
        on_pasillo_change=lambda: None,
    )


# ---------------------------------------------------------------- Dialogos
@st.dialog("Editar box")
def edit_box_dialog(pasillo, box):
    numero = st.text_input("Numero", value=box["numero"])
    lado = st.segmented_control(
        "Lado del pasillo", ["izq", "der"],
        default=box.get("lado", "izq"),
        format_func=lambda l: "Izquierda" if l == "izq" else "Derecha",
    )
    estado = st.segmented_control("Estado", ESTADOS, default=box["estado"])

    st.caption("Equipamiento critico")
    if not data["equipamientos"]:
        st.caption("No hay equipamientos definidos. Agrega uno desde la barra lateral.")
    equipos = {}
    for equipo in data["equipamientos"]:
        equipos[equipo] = st.checkbox(equipo, value=box["equipos"].get(equipo, False))

    notas = st.text_area(
        "Notas estructurales",
        value=box["notas"],
        placeholder="p.ej. muro divisorio, punto de red, ventilacion, accesibilidad",
    )

    with st.container(horizontal=True, horizontal_alignment="distribute"):
        if st.button("Eliminar box", icon=":material/delete:"):
            pasillo["boxes"].remove(box)
            persist()
            st.rerun()
        if st.button("Guardar", icon=":material/save:", type="primary"):
            box["numero"] = numero
            box["lado"] = lado or box.get("lado", "izq")
            box["estado"] = estado or box["estado"]
            box["equipos"] = equipos
            box["notas"] = notas
            persist()
            st.rerun()


@st.dialog("Pasillo")
def rename_pasillo_dialog(floor, pasillo):
    nombre = st.text_input("Nombre del pasillo", value=pasillo["nombre"])
    posicion = st.number_input(
        "Posicion (orden a lo largo del corredor)",
        value=int(pasillo.get("x", 0)), min_value=0, step=1,
    )
    with st.container(horizontal=True, horizontal_alignment="distribute"):
        if st.button("Eliminar pasillo", icon=":material/delete:"):
            floor["pasillos"].remove(pasillo)
            persist()
            st.rerun()
        if st.button("Guardar", icon=":material/save:", type="primary"):
            pasillo["nombre"] = nombre
            pasillo["x"] = int(posicion)
            persist()
            st.rerun()


# ---------------------------------------------------------------- Render del plano
def _boxes_lado(pasillo, lado):
    return [b for b in pasillo["boxes"] if b.get("lado", "izq") == lado]


def _render_box_square(box, left, top, interactive):
    equipos_presentes = [e for e, v in box["equipos"].items() if v]
    dots = ""
    if equipos_presentes:
        dots = "<div style='display:flex; gap:2px; margin-top:2px;'>" + "".join(
            f"<span style='width:4px; height:4px; border-radius:50%; background:{DOT};'></span>"
            for _ in equipos_presentes[:5]
        ) + "</div>"
    attr = f"data-box='{html.escape(box['id'])}'" if interactive else ""
    cursor = "cursor:pointer;" if interactive else ""
    return (
        f"<div {attr} title='Box {html.escape(box['numero'])} — click para editar' "
        f"style='position:absolute; left:{left}px; top:{top}px; "
        f"width:{BOX}px; height:{BOX}px; background:{BOX_FILL}; border-radius:5px; {cursor}"
        f"display:flex; flex-direction:column; align-items:center; justify-content:center; "
        f"box-shadow:0 1px 3px rgba(0,0,0,0.25);'>"
        f"<span style='color:{BOX_TX}; font-weight:700; font-size:0.8rem; line-height:1;'>{html.escape(box['numero'])}</span>"
        f"{dots}</div>"
    )


def _render_add_tile(idx, lado, left, top):
    return (
        f"<div data-add='{idx}:{lado}' title='Agregar box' "
        f"style='position:absolute; left:{left}px; top:{top}px; width:{BOX}px; height:{BOX}px; "
        f"border:2px dashed {MUTED}; border-radius:5px; cursor:pointer; color:{MUTED}; "
        f"display:flex; align-items:center; justify-content:center; font-size:1.4rem; font-weight:700;'>+</div>"
    )


def render_floor_plan(floor, interactive=False):
    pasillos = floor["pasillos"]
    corredores = floor.get("corredores", ["Corredor norte", "Corredor sur"])

    extra = 1 if interactive else 0  # deja un slot extra para el tile "+"
    slots = 1
    for p in pasillos:
        slots = max(slots, len(_boxes_lado(p, "izq")) + extra, len(_boxes_lado(p, "der")) + extra)

    band_h = slots * BOX + (slots + 1) * VGAP
    cols = max([p.get("x", 0) for p in pasillos], default=0) + 1

    col_w = BOX + BARW + BOX
    width = PAD * 2 + cols * col_w + (cols - 1) * COLGAP
    width = max(width, PAD * 2 + 3 * col_w + 2 * COLGAP)

    top_corr_y = PAD
    bar_top = top_corr_y + CORR_H
    bot_corr_y = bar_top + band_h
    height = bot_corr_y + CORR_H + PAD + 24

    inner_w = width - 2 * PAD
    parts = []

    for name, y in ((corredores[0], top_corr_y),
                    (corredores[1] if len(corredores) > 1 else "Corredor sur", bot_corr_y)):
        parts.append(
            f"<div style='position:absolute; left:{PAD}px; top:{y}px; width:{inner_w}px; height:{CORR_H}px; "
            f"background:{CORR_FILL}; border:1px solid {CORR_BORDER}; border-radius:4px; display:flex; "
            f"align-items:center; justify-content:center; font-size:0.68rem; font-weight:700; color:#3a2f0a; "
            f"letter-spacing:0.04em; text-transform:uppercase;'>{html.escape(name)}</div>"
        )

    for idx, p in enumerate(pasillos):
        c = p.get("x", 0)
        block_left = PAD + c * (col_w + COLGAP)
        bar_left = block_left + BOX
        parts.append(
            f"<div style='position:absolute; left:{bar_left}px; top:{bar_top}px; width:{BARW}px; "
            f"height:{band_h}px; background:{BAR}; border-radius:3px;'></div>"
        )
        # nombre del pasillo (clickeable en modo interactivo)
        p_cursor = "cursor:pointer; text-decoration:underline dotted;" if interactive else ""
        parts.append(
            f"<div {('data-pasillo=' + chr(39) + str(idx) + chr(39)) if interactive else ''} "
            f"title='{'Click para renombrar / mover' if interactive else ''}' "
            f"style='position:absolute; left:{block_left}px; top:{bot_corr_y + CORR_H + 4}px; "
            f"width:{col_w}px; text-align:center; font-size:0.66rem; font-weight:700; color:{MUTED}; {p_cursor}'>"
            f"{html.escape(p['nombre'])}</div>"
        )
        izq = _boxes_lado(p, "izq")
        der = _boxes_lado(p, "der")
        for i, box in enumerate(izq):
            top = bar_top + VGAP + i * (BOX + VGAP)
            parts.append(_render_box_square(box, bar_left - BOX - 3, top, interactive))
        for i, box in enumerate(der):
            top = bar_top + VGAP + i * (BOX + VGAP)
            parts.append(_render_box_square(box, bar_left + BARW + 3, top, interactive))
        if interactive:
            top_izq = bar_top + VGAP + len(izq) * (BOX + VGAP)
            parts.append(_render_add_tile(idx, "izq", bar_left - BOX - 3, top_izq))
            top_der = bar_top + VGAP + len(der) * (BOX + VGAP)
            parts.append(_render_add_tile(idx, "der", bar_left + BARW + 3, top_der))

    # rosa de los vientos
    parts.append(
        f"<div style='position:absolute; right:10px; top:8px; width:40px; height:40px;'>"
        f"<svg width='40' height='40' viewBox='0 0 40 40'>"
        f"<circle cx='20' cy='20' r='18' fill='{PLAN_BG}' stroke='{MUTED}' stroke-width='1'/>"
        f"<polygon points='20,4 24,20 20,17 16,20' fill='{ACCENT}'/>"
        f"<polygon points='20,36 16,20 20,23 24,20' fill='{MUTED}'/>"
        f"<text x='20' y='3.5' font-size='6' fill='{TEXT}' text-anchor='middle'>N</text>"
        f"</svg></div>"
    )

    plan = (
        f"<div style='position:relative; width:{width}px; height:{height}px; background:{PLAN_BG}; "
        f"border:1px solid {WALL}; border-radius:16px;'>{''.join(parts)}</div>"
    )
    return f"<div style='overflow-x:auto; padding-bottom:8px;'>{plan}</div>"


def render_legend(floor):
    items = []
    for i, p in enumerate(floor["pasillos"], start=1):
        n = len(p["boxes"])
        items.append(
            "<div style='display:flex; align-items:center; gap:8px; margin:3px 0;'>"
            f"<span style='width:20px; height:20px; border-radius:50%; background:{ACCENT}; color:#fff; "
            f"display:inline-flex; align-items:center; justify-content:center; font-size:0.72rem; font-weight:700;'>{i}</span>"
            f"<span style='color:{TEXT}; font-size:0.85rem;'>{html.escape(p['nombre'])} "
            f"<span style='color:{MUTED};'>({n} box{'es' if n != 1 else ''})</span></span>"
            "</div>"
        )
    if not items:
        items.append(f"<div style='color:{MUTED}; font-size:0.85rem;'>Sin pasillos</div>")
    legend = (
        "<div style='border:1px solid %s; border-radius:12px; padding:12px 16px; margin-bottom:12px;'>"
        "<div style='font-weight:700; font-size:0.8rem; color:%s; margin-bottom:8px; "
        "text-transform:uppercase; letter-spacing:0.05em;'>Pasillos</div>%s</div>"
        % (WALL, MUTED, "".join(items))
    )
    ref = (
        "<div style='border:1px solid %s; border-radius:12px; padding:12px 16px; font-size:0.8rem;'>"
        "<div style='font-weight:700; color:%s; margin-bottom:8px; text-transform:uppercase; "
        "letter-spacing:0.05em;'>Referencia</div>"
        "<div style='display:flex; align-items:center; gap:8px; margin:4px 0;'>"
        f"<span style='width:26px; height:12px; background:{CORR_FILL}; border:1px solid {CORR_BORDER}; border-radius:2px;'></span>"
        f"<span style='color:{TEXT};'>Corredor principal</span></div>"
        "<div style='display:flex; align-items:center; gap:8px; margin:4px 0;'>"
        f"<span style='width:8px; height:22px; background:{BAR}; border-radius:2px;'></span>"
        f"<span style='color:{TEXT};'>Pasillo</span></div>"
        "<div style='display:flex; align-items:center; gap:8px; margin:4px 0;'>"
        f"<span style='width:16px; height:16px; background:{BOX_FILL}; border-radius:3px;'></span>"
        f"<span style='color:{TEXT};'>Box</span></div>"
        "</div>" % (WALL, MUTED)
    )
    return legend + ref


# ---------------------------------------------------------------- Sidebar
with st.sidebar:
    st.caption("4 pisos, cada uno con su plano")
    all_boxes = [b for f in data["floors"] for p in f["pasillos"] for b in p["boxes"]]
    st.caption(f"Total: {len(all_boxes)} boxes")

    st.divider()
    st.caption("Equipamientos criticos")
    for equipo in list(data["equipamientos"]):
        col_name, col_del = st.columns([4, 1])
        col_name.write(equipo)
        if col_del.button("", icon=":material/delete:", key=f"del-equipo-{equipo}"):
            data["equipamientos"].remove(equipo)
            for f in data["floors"]:
                for p in f["pasillos"]:
                    for b in p["boxes"]:
                        b["equipos"].pop(equipo, None)
            persist()
            st.rerun()

    nuevo_equipo = st.text_input("Nuevo equipamiento", placeholder="p.ej. lavamanos, camilla")
    if st.button("Agregar equipamiento", icon=":material/add:"):
        nombre = nuevo_equipo.strip()
        if nombre and nombre not in data["equipamientos"]:
            data["equipamientos"].append(nombre)
            persist()
            st.rerun()


def _add_box(floor, pasillo, lado):
    pasillo["boxes"].append(
        {
            "id": next_box_id(floor, pasillo),
            "numero": next_box_numero(pasillo),
            "estado": "Libre",
            "lado": lado,
            "equipos": {},
            "notas": "",
        }
    )
    persist()


# ---------------------------------------------------------------- Contenido
st.title("Mapa de boxes")

map_tab, *floor_tabs = st.tabs(["Todos los pisos", *[f["nombre"] for f in data["floors"]]])

with map_tab:
    st.caption("Dos corredores principales; los pasillos (barras) los conectan y los boxes cuelgan a los costados.")
    for floor in data["floors"]:
        st.subheader(floor["nombre"])
        left, right = st.columns([4, 1])
        with left:
            st.markdown(render_floor_plan(floor), unsafe_allow_html=True)
        with right:
            st.markdown(render_legend(floor), unsafe_allow_html=True)
        st.space("medium")

def _find_box(floor, box_id):
    for p in floor["pasillos"]:
        for b in p["boxes"]:
            if b["id"] == box_id:
                return p, b
    return None, None


def _trigger_val(raw):
    """Los triggers vienen como 'valor#timestamp'; devuelve solo el valor."""
    if raw is None:
        return None
    return str(raw).split("#", 1)[0]


for tab, floor in zip(floor_tabs, data["floors"]):
    with tab:
        floor.setdefault("corredores", ["Corredor principal norte", "Corredor principal sur"])

        c1, c2, c3 = st.columns([2, 2, 1.4])
        n1 = c1.text_input("Corredor de arriba", value=floor["corredores"][0], key=f"corr0-{floor['nombre']}")
        n2 = c2.text_input("Corredor de abajo", value=floor["corredores"][1], key=f"corr1-{floor['nombre']}")
        if n1 != floor["corredores"][0] or n2 != floor["corredores"][1]:
            floor["corredores"] = [n1, n2]
            persist()
        with c3.container(horizontal_alignment="left"):
            st.write("")
            if st.button("Agregar pasillo", icon=":material/add_road:", key=f"add-pasillo-{floor['nombre']}"):
                floor["pasillos"].append(
                    {"nombre": next_pasillo_nombre(floor), "boxes": [], "x": next_pasillo_x(floor)}
                )
                persist()
                st.rerun()

        st.caption("Clickea un box para editarlo · el '+' agrega un box a ese lado · clickea el nombre del pasillo para renombrarlo o moverlo.")

        left, right = st.columns([4, 1])
        with left:
            res = plan_component(render_floor_plan(floor, interactive=True), key=f"plan-{floor['nombre']}")
        with right:
            st.markdown(render_legend(floor), unsafe_allow_html=True)

        # --- manejo de eventos del plano
        clicked = _trigger_val(getattr(res, "clicked", None))
        added = _trigger_val(getattr(res, "add", None))
        pasillo_evt = _trigger_val(getattr(res, "pasillo", None))

        if added:
            idx_str, lado = added.split(":", 1)
            idx = int(idx_str)
            if 0 <= idx < len(floor["pasillos"]):
                _add_box(floor, floor["pasillos"][idx], lado)
                st.rerun()
        elif clicked:
            p, b = _find_box(floor, clicked)
            if b is not None:
                edit_box_dialog(p, b)
        elif pasillo_evt is not None and pasillo_evt != "":
            idx = int(pasillo_evt)
            if 0 <= idx < len(floor["pasillos"]):
                rename_pasillo_dialog(floor, floor["pasillos"][idx])
