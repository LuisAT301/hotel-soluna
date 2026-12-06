"""Modelo entidad-relación del Hotel Soluna en notación de Chen, en SVG y draw.io (mismas posiciones).

Uso: python3 docs/herramientas/modelo_er.py docs/diagramas
Escribe modelo-er.svg y modelo-er.drawio; el PNG se obtiene del SVG con un navegador (ver README).

Cómo leer el modelo:
  - Rectángulo: entidad (una tabla). Doble: entidad débil, que se identifica a través de otra.
  - Rombo: relación entre entidades (una clave foránea). Doble: relación identificadora.
  - Elipse: atributo. Subrayado: clave; subrayado punteado: clave parcial; borde punteado: derivado
    (lo calcula la base, como el total de un cargo).
  - Línea simple: participación parcial (la entidad puede existir sin la relación). Doble: total.
  - 1 y N: cardinalidad.
Se muestran los atributos principales de cada entidad; el modelo relacional detalla todas las columnas.

Al terminar, el programa revisa que ninguna forma se superponga con otra y que ninguna línea atraviese
una forma ajena, e imprime lo que encuentre: así se puede mover una posición y comprobar el resultado.
"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

FUENTE = "DejaVu Sans, Arial, Helvetica, sans-serif"
AZUL, AZUL_CLARO = "#2B4C7E", "#E8EEF8"
NARANJA, NARANJA_CLARO = "#A35A00", "#FFF1DC"
GRIS, ROJO = "#555555", "#B00020"
ANCHO, ALTO = 3280, 2160
EH = 56                     # alto de una entidad
RW, RH = 150, 76            # ancho y alto de un rombo de relación
AH = 34                     # alto de un atributo

# clave: (texto, centro x, centro y, débil)
ENTIDADES = {
    "U": ("USUARIO", 500, 860, False),
    "B": ("REGISTRO DE BITÁCORA", 470, 380, False),
    "RS": ("RESEÑA", 1010, 330, False),
    "R": ("RESERVA", 1450, 860, False),
    "H": ("HABITACIÓN", 2300, 860, False),
    "T": ("TIPO DE HABITACIÓN", 2300, 470, False),
    "TF": ("TARIFA", 2830, 470, True),
    "SO": ("SOLICITUD", 520, 1400, False),
    "ME": ("MENSAJE", 520, 1810, False),
    "P": ("PAGO", 940, 1400, False),
    "F": ("FACTURA", 1360, 1400, False),
    "C": ("CARGO", 1780, 1400, False),
    "SV": ("SERVICIO", 1780, 1810, False),
    "PC": ("PAGO EN CAJA", 2200, 1400, False),
    "CP": ("COMPROBANTE", 2620, 1400, False),
    "AV": ("AVISO DE CORREO", 3040, 1400, False),
    "S": ("SUSCRIPTOR", 3000, 1900, False),
}

# clave: (texto, cx, cy, identificadora, entidad 1, cardinalidad 1, participación total 1,
#         entidad 2, cardinalidad 2, participación total 2)
RELACIONES = {
    "realiza": ("realiza", 975, 780, False, "U", "1", False, "R", "N", False),
    "registra": ("registra", 975, 945, False, "U", "1", False, "R", "N", False),
    "deja": ("deja", 485, 620, False, "U", "1", False, "B", "N", False),
    "escribe": ("escribe", 740, 575, False, "U", "1", False, "RS", "N", True),
    "evalua": ("evalúa", 1250, 575, False, "R", "1", False, "RS", "1", True),
    "ocupa": ("ocupa", 1900, 860, False, "R", "N", True, "H", "1", False),
    "es_de": ("es de", 2300, 665, False, "H", "N", True, "T", "1", False),
    "se_cotiza": ("se cotiza", 2565, 470, True, "T", "1", False, "TF", "N", True),
    "atiende": ("atiende", 510, 1130, False, "U", "1", False, "SO", "N", False),
    "tiene": ("tiene", 985, 1130, False, "R", "1", False, "SO", "N", True),
    "contiene": ("contiene", 520, 1605, False, "SO", "1", False, "ME", "N", True),
    "se_paga": ("se paga con", 1195, 1150, False, "R", "1", False, "P", "N", True),
    "genera": ("genera", 1405, 1110, False, "R", "1", False, "F", "N", True),
    "acumula": ("acumula", 1615, 1150, False, "R", "1", False, "C", "N", True),
    "se_carga": ("se carga como", 1780, 1605, False, "SV", "1", False, "C", "N", False),
    "recibe": ("recibe", 1825, 1110, False, "R", "1", False, "PC", "N", True),
    "respalda": ("se respalda con", 2035, 1150, False, "R", "1", False, "CP", "N", True),
    "notifica": ("notifica", 2245, 1110, False, "R", "1", False, "AV", "N", True),
}
# Relación recursiva: una factura (nota de crédito) anula a otra factura del mismo hotel
RECURSIVA = ("anula", "F", 1360, 1765, "anulada", "nota de crédito")

# entidad: [(atributo, tipo, desplazamiento x, desplazamiento y)]; tipo: k clave, p clave parcial,
# d derivado, "" normal
ATRIBUTOS = {
    "U": [("id", "k", -260, 120), ("correo", "", -300, 40), ("nombre", "", -300, -40), ("rol", "", -260, -115),
          ("activo", "", -150, -175)],
    "B": [("id", "k", -270, 60), ("fecha", "", -300, -20), ("acción", "", -230, -100), ("entidad", "", -70, -150),
          ("detalle", "", 110, -140)],
    "RS": [("id", "k", -240, -10), ("calificación", "", -170, -110), ("comentario", "", 20, -150),
           ("creada_en", "", 210, -100)],
    "R": [("id", "k", -20, -195), ("código", "", 110, -265), ("estado", "", 170, -215),
          ("fecha_entrada", "", 320, -255), ("total", "", 300, -95), ("fecha_salida", "", 430, -205),
          ("canal", "", 350, -35)],
    "H": [("id", "k", 250, -100), ("número", "", 310, -30), ("estado_limpieza", "", 330, 50),
          ("piso", "", 250, 120), ("fuera_de_servicio", "", 90, 175)],
    "T": [("id", "k", -270, -20), ("nombre", "", -200, -105), ("capacidad", "", 0, -145),
          ("descripción", "", 200, -105)],
    "TF": [("temporada", "p", -90, -110), ("precio_noche", "", 120, -110)],
    "SO": [("id", "k", -245, -70), ("categoría", "", -275, 10), ("estado", "", -255, 90),
           ("creada_en", "", -190, 165)],
    "ME": [("id", "k", -235, -60), ("autor", "", -260, 20), ("texto", "", -195, 100), ("creado_en", "", 0, 125)],
    "P": [("id", "k", -150, 90), ("tipo", "", -145, 170), ("estado", "", -60, 245), ("monto", "", 75, 255),
          ("transacción", "", 125, 180), ("últimos4", "", 135, 95)],
    "F": [("id", "k", -180, 85), ("clave", "", -195, 165), ("consecutivo", "", -135, 250),
          ("concepto", "", 150, 245), ("total", "", 150, 170), ("estado", "", 140, 90)],
    "C": [("id", "k", -150, 90), ("descripción", "", -175, 170), ("cantidad", "", -160, 250),
          ("precio_unitario", "", 160, 250), ("total", "d", 150, 170), ("anulado_en", "", 145, 90)],
    "SV": [("id", "k", -225, 0), ("nombre", "", -170, 90), ("categoría", "", 0, 130), ("precio", "", 170, 90),
           ("activo", "", 220, 0)],
    "PC": [("id", "k", -135, 90), ("método", "", -150, 170), ("monto", "", 0, 230), ("referencia", "", 150, 170),
           ("creado_en", "", 140, 90)],
    "CP": [("id", "k", -150, 90), ("método", "", -165, 170), ("número", "", -90, 245), ("monto", "", 60, 250),
           ("estado", "", 160, 180), ("motivo", "", 150, 95)],
    "AV": [("id", "k", -150, 95), ("tipo", "", -130, 180), ("enviado_en", "", 40, 225), ("intentos", "", 140, 120)],
    "S": [("id", "k", -200, 0), ("correo", "", 0, -95), ("activo", "", 200, 0)],
}


def ancho_texto(texto, tamano=13, negrita=False):
    """Ancho aproximado del texto en píxeles (no hay un motor de fuentes a mano)."""
    return len(texto) * tamano * (0.64 if negrita else 0.6)


def ancho_entidad(ent):
    """Ancho del rectángulo de la entidad: el de su nombre, con un mínimo de 170."""
    return max(170, ancho_texto(ENTIDADES[ent][0], 14, True) + 34)


def tamano_atributo(nombre):
    """Ancho y alto de la elipse de un atributo."""
    return max(70, ancho_texto(nombre, 13) + 30), AH


def borde_rect(cx, cy, w, h, tx, ty):
    """Punto donde la recta del centro (cx, cy) hacia (tx, ty) cruza el borde del rectángulo."""
    dx, dy = tx - cx, ty - cy
    if dx == dy == 0:
        return cx, cy
    escala = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return cx + dx * escala, cy + dy * escala


def borde_rombo(cx, cy, tx, ty):
    """Punto donde la recta del centro del rombo hacia (tx, ty) cruza su borde."""
    dx, dy = tx - cx, ty - cy
    escala = 1 / (abs(dx) / (RW / 2) + abs(dy) / (RH / 2))
    return cx + dx * escala, cy + dy * escala


class Dibujo:
    """Acumula a la vez el SVG (por capas: líneas, formas y textos) y las celdas de draw.io."""

    def __init__(self):
        """Empieza con las capas vacías; n numera las celdas de draw.io e ids guarda la celda de cada entidad."""
        self.lineas, self.formas, self.textos, self.celdas, self.aristas = [], [], [], [], []
        self.n = 0
        self.ids = {}

    def nuevo_id(self, prefijo="v"):
        """Identificador correlativo para cada celda de draw.io."""
        self.n += 1
        return f"{prefijo}{self.n}"

    def vertice(self, valor, estilo, x, y, w, h, clave=None):
        """Agrega una forma de draw.io y, si se indica, recuerda su id con esa clave."""
        id_ = self.nuevo_id()
        self.celdas.append(f'<mxCell id="{id_}" value="{escape(valor, {chr(34): "&quot;"})}" style="{estilo}" '
                           f'vertex="1" parent="1"><mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" '
                           f'height="{h:.1f}" as="geometry"/></mxCell>')
        if clave is not None:
            self.ids[clave] = id_
        return id_

    def arista(self, origen, destino, doble=False, puntos=()):
        """Línea de draw.io entre dos formas; doble para la participación total."""
        estilo = "shape=link;html=1;strokeColor=#333333;" if doble else "endArrow=none;html=1;strokeColor=#333333;"
        pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in puntos)
        geo = f'<Array as="points">{pts}</Array>' if pts else ""
        self.aristas.append(f'<mxCell id="{self.nuevo_id("a")}" style="{estilo}" edge="1" parent="1" '
                            f'source="{origen}" target="{destino}"><mxGeometry relative="1" as="geometry">{geo}'
                            f'</mxGeometry></mxCell>')

    def linea(self, x1, y1, x2, y2, doble=False):
        """Línea del SVG; la doble se dibuja como una gruesa con una blanca encima."""
        base = f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"'
        if doble:
            self.lineas.append(f'<line {base} stroke="#333" stroke-width="6"/>'
                               f'<line {base} stroke="white" stroke-width="2.6"/>')
        else:
            self.lineas.append(f'<line {base} stroke="#333" stroke-width="1.4"/>')

    def texto(self, x, y, contenido, tamano=13, color="#222", extra=""):
        """Texto centrado del SVG."""
        self.textos.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tamano}" text-anchor="middle" '
                           f'fill="{color}"{extra}>{escape(contenido)}</text>')


def posiciones_atributos():
    """Lista de (entidad, nombre, tipo, x, y) con la posición absoluta de cada atributo."""
    lista = []
    for ent, atributos in ATRIBUTOS.items():
        _, cx, cy, _ = ENTIDADES[ent]
        for nombre, tipo, dx, dy in atributos:
            lista.append((ent, nombre, tipo, cx + dx, cy + dy))
    return lista


def generar(salida):
    """Dibuja el modelo completo y lo escribe en la carpeta indicada."""
    d = Dibujo()
    atributos = posiciones_atributos()
    cardinalidades = []          # (texto, x, y)
    segmentos = []               # (x1, y1, x2, y2, extremos) para la revisión final

    def marcar_cardinalidad(ent, card, rx, ry):
        """Coloca la cardinalidad junto a la entidad, al costado de la línea que llega del rombo."""
        _, ex, ey, debil = ENTIDADES[ent]
        extra = 10 if debil else 0
        bx, by = borde_rect(ex, ey, ancho_entidad(ent) + extra, EH + extra, rx, ry)
        largo = math.hypot(rx - bx, ry - by)
        ux, uy = (rx - bx) / largo, (ry - by) / largo
        cardinalidades.append((card, bx + ux * 20 - uy * 13, by + uy * 20 + ux * 13))

    # 1. Líneas de atributos y de relaciones (quedan debajo de las formas)
    for ent, nombre, tipo, ax, ay in atributos:
        _, cx, cy, _ = ENTIDADES[ent]
        d.linea(cx, cy, ax, ay)
        segmentos.append((cx, cy, ax, ay, {ENTIDADES[ent][0], f"{ent}.{nombre}"}))
    for clave, (texto, rx, ry, ident, e1, c1, t1, e2, c2, t2) in RELACIONES.items():
        for ent, card, total in ((e1, c1, t1), (e2, c2, t2)):
            _, ex, ey, _ = ENTIDADES[ent]
            d.linea(rx, ry, ex, ey, doble=total)
            segmentos.append((rx, ry, ex, ey, {texto, ENTIDADES[ent][0]}))
            marcar_cardinalidad(ent, card, rx, ry)

    # Relación recursiva: dos líneas paralelas de la factura al rombo, una por cada papel
    texto_r, ent_r, rx_r, ry_r, papel1, papel2 = RECURSIVA
    _, fx, fy, _ = ENTIDADES[ent_r]
    for desplazamiento, papel, total in ((-38, papel1, False), (38, papel2, True)):
        x = fx + desplazamiento
        y_rombo = ry_r - RH / 2 * (1 - abs(desplazamiento) / (RW / 2))
        d.linea(x, fy + EH / 2, x, y_rombo, doble=total)
        segmentos.append((x, fy + EH / 2, x, y_rombo, {texto_r, ENTIDADES[ent_r][0]}))
        cardinalidades.append(("1", x - 12 if desplazamiento < 0 else x + 12, fy + EH / 2 + 22))
        # El papel de cada línea, a su costado, justo encima del rombo
        d.texto(x - 37 if desplazamiento < 0 else x + 52, ry_r - 58, papel, 11.5, GRIS, ' font-style="italic"')

    # 2. Atributos
    for ent, nombre, tipo, ax, ay in atributos:
        w, h = tamano_atributo(nombre)
        guiones = ' stroke-dasharray="5,3"' if tipo == "d" else ""
        d.formas.append(f'<ellipse cx="{ax:.1f}" cy="{ay:.1f}" rx="{w / 2:.1f}" ry="{h / 2}" fill="white" '
                        f'stroke="{GRIS}" stroke-width="1.3"{guiones}/>')
        subrayado = ' text-decoration="underline"' if tipo == "k" else ""
        d.texto(ax, ay + 4.5, nombre, extra=subrayado)
        if tipo == "p":
            tw = ancho_texto(nombre)
            d.textos.append(f'<line x1="{ax - tw / 2:.1f}" y1="{ay + 8:.1f}" x2="{ax + tw / 2:.1f}" '
                            f'y2="{ay + 8:.1f}" stroke="#222" stroke-width="1" stroke-dasharray="3,2"/>')
        etiqueta = (f"<u>{nombre}</u>" if tipo == "k" else
                    f'<span style="text-decoration: underline dashed;">{nombre}</span>' if tipo == "p" else nombre)
        d.vertice(etiqueta, "ellipse;whiteSpace=wrap;html=1;fontSize=13;fillColor=#FFFFFF;strokeColor=#555555;"
                  + ("dashed=1;" if tipo == "d" else ""), ax - w / 2, ay - h / 2, w, h, clave=(ent, nombre))

    # 3. Entidades
    for ent, (texto, cx, cy, debil) in ENTIDADES.items():
        w = ancho_entidad(ent)
        x, y = cx - w / 2, cy - EH / 2
        if debil:
            d.formas.append(f'<rect x="{x - 5}" y="{y - 5}" width="{w + 10}" height="{EH + 10}" '
                            f'fill="{AZUL_CLARO}" stroke="{AZUL}" stroke-width="1.6"/>')
        d.formas.append(f'<rect x="{x}" y="{y}" width="{w}" height="{EH}" fill="{AZUL_CLARO}" stroke="{AZUL}" '
                        f'stroke-width="1.6"/>')
        d.texto(cx, cy + 5, texto, 14, AZUL, ' font-weight="bold"')
        d.vertice(texto, ("shape=ext;double=1;" if debil else "") + "rounded=0;whiteSpace=wrap;html=1;fontSize=14;"
                  f"fontStyle=1;fillColor={AZUL_CLARO};strokeColor={AZUL};fontColor={AZUL};", x, y, w, EH, clave=ent)

    # 4. Relaciones (rombos)
    rombos = [(clave, texto, cx, cy, ident) for clave, (texto, cx, cy, ident, *_r) in RELACIONES.items()]
    rombos.append(("recursiva", texto_r, rx_r, ry_r, False))
    for clave, texto, cx, cy, ident in rombos:
        def rombo(w, h, relleno):
            """Rombo de la relación centrado en (cx, cy); se dibuja dos veces si la relación es identificadora."""
            return (f'<polygon points="{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}" '
                    f'fill="{relleno}" stroke="{NARANJA}" stroke-width="1.6"/>')
        d.formas.append(rombo(RW, RH, NARANJA_CLARO))
        if ident:
            d.formas.append(rombo(RW - 16, RH - 10, "none"))
        tamano = 13 if len(texto) < 13 else 11.5
        d.texto(cx, cy + 5, texto, tamano, NARANJA, ' font-style="italic"')
        d.vertice(texto, "rhombus;" + ("double=1;" if ident else "") + f"whiteSpace=wrap;html=1;fontSize={tamano};"
                  f"fontStyle=2;fillColor={NARANJA_CLARO};strokeColor={NARANJA};fontColor={NARANJA};",
                  cx - RW / 2, cy - RH / 2, RW, RH, clave=clave)

    for card, px, py in cardinalidades:
        d.texto(px, py + 5, card, 15, ROJO, ' font-weight="bold"')
        d.vertice(card, f"text;html=1;fontSize=15;fontStyle=1;fontColor={ROJO};align=center;verticalAlign=middle;",
                  px - 10, py - 11, 20, 22)

    # Aristas de draw.io (los atributos y las relaciones se conectan a sus formas)
    for ent, nombre, tipo, ax, ay in atributos:
        d.arista(d.ids[ent], d.ids[(ent, nombre)])
    for clave, (texto, rx, ry, ident, e1, c1, t1, e2, c2, t2) in RELACIONES.items():
        d.arista(d.ids[clave], d.ids[e1], doble=t1)
        d.arista(d.ids[clave], d.ids[e2], doble=t2)
    d.arista(d.ids[ent_r], d.ids["recursiva"], puntos=[(fx - 38, fy + 60)])
    d.arista(d.ids[ent_r], d.ids["recursiva"], doble=True, puntos=[(fx + 38, fy + 60)])

    # 5. Título, nota y leyenda
    cabecera = [f'<text x="40" y="46" font-size="24" font-weight="bold" fill="{AZUL}">'
                f'Hotel Soluna: modelo entidad-relación</text>',
                f'<text x="40" y="74" font-size="14" fill="{GRIS}">Notación de Chen. 17 entidades del esquema '
                f'"hotel" de PostgreSQL; se muestran los atributos principales y el modelo relacional detalla '
                f'todas las columnas.</text>']
    d.vertice("Hotel Soluna: modelo entidad-relación", f"text;html=1;fontSize=24;fontStyle=1;fontColor={AZUL};"
              "align=left;", 40, 22, 800, 32)
    d.vertice('Notación de Chen. 17 entidades del esquema "hotel" de PostgreSQL; se muestran los atributos '
              "principales y el modelo relacional detalla todas las columnas.",
              "text;html=1;fontSize=14;fontColor=#555555;align=left;", 40, 58, 1300, 24)
    lx, ly = 1180, 1990
    leyenda = [
        f'<rect x="{lx - 20}" y="{ly - 30}" width="1500" height="120" fill="#F7F9FC" stroke="#C9D3E3" rx="4"/>',
        f'<text x="{lx}" y="{ly - 6}" font-size="13" font-weight="bold" fill="#222">Leyenda</text>',
        f'<line x1="{lx}" y1="{ly + 18}" x2="{lx + 40}" y2="{ly + 18}" stroke="#333" stroke-width="1.4"/>',
        f'<text x="{lx + 50}" y="{ly + 22}" font-size="12" fill="#222">participación parcial</text>',
        f'<line x1="{lx + 230}" y1="{ly + 18}" x2="{lx + 270}" y2="{ly + 18}" stroke="#333" stroke-width="6"/>'
        f'<line x1="{lx + 230}" y1="{ly + 18}" x2="{lx + 270}" y2="{ly + 18}" stroke="white" stroke-width="2.6"/>',
        f'<text x="{lx + 280}" y="{ly + 22}" font-size="12" fill="#222">participación total (la entidad no existe '
        f'sin la relación)</text>',
        f'<text x="{lx + 760}" y="{ly + 22}" font-size="12" fill="#222"><tspan fill="{ROJO}" font-weight="bold">'
        f'1, N</tspan>: cardinalidad</text>',
        f'<text x="{lx}" y="{ly + 52}" font-size="12" fill="#222"><tspan text-decoration="underline">clave'
        f'</tspan>: atributo clave. Subrayado punteado: clave parcial. Elipse punteada: atributo derivado '
        f'(lo calcula la base). Rectángulo doble: entidad débil; rombo doble: relación identificadora.</text>',
        f'<text x="{lx}" y="{ly + 76}" font-size="12" fill="#222">"anula": una factura puede ser anulada por '
        f'una nota de crédito, que se guarda como otra factura y la referencia.</text>',
    ]
    d.vertice("<b>Leyenda</b><br>Línea simple: participación parcial. Línea doble: participación total.<br>"
              "<u>Subrayado</u>: atributo clave. Subrayado punteado: clave parcial. Elipse punteada: derivado.<br>"
              "Rectángulo doble: entidad débil. Rombo doble: relación identificadora. <b>1, N</b>: cardinalidad.<br>"
              "\"anula\": una nota de crédito (otra factura) anula una factura.",
              "rounded=1;arcSize=3;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=10;"
              "spacingTop=6;fontSize=12;fillColor=#F7F9FC;strokeColor=#C9D3E3;", lx - 20, ly - 30, 1500, 120)

    svg = ([f'<svg xmlns="http://www.w3.org/2000/svg" width="{ANCHO}" height="{ALTO}" viewBox="0 0 {ANCHO} '
            f'{ALTO}" font-family="{FUENTE}"><rect width="{ANCHO}" height="{ALTO}" fill="white"/>']
           + cabecera + d.lineas + d.formas + d.textos + leyenda + ["</svg>\n"])
    (salida / "modelo-er.svg").write_text("".join(svg), encoding="utf-8")
    drawio = ('<mxfile host="app.diagrams.net"><diagram name="Modelo ER" id="modeloer"><mxGraphModel dx="1200" '
              'dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" '
              f'pageScale="1" pageWidth="{ANCHO}" pageHeight="{ALTO}" math="0" shadow="0"><root><mxCell id="0"/>'
              '<mxCell id="1" parent="0"/>' + "".join(d.aristas + d.celdas)
              + "</root></mxGraphModel></diagram></mxfile>\n")
    (salida / "modelo-er.drawio").write_text(drawio, encoding="utf-8")
    revisar(atributos, segmentos, (lx - 20, ly - 30, lx + 1480, ly + 90))


def revisar(atributos, segmentos, caja_leyenda):
    """Informa las formas que se superponen y las líneas que atraviesan una forma ajena."""
    cajas = []
    for ent, (texto, cx, cy, debil) in ENTIDADES.items():
        w = ancho_entidad(ent) + 12
        cajas.append((texto, cx - w / 2, cy - EH / 2 - 6, cx + w / 2, cy + EH / 2 + 6))
    for texto, cx, cy, *_r in list(RELACIONES.values()) + [(RECURSIVA[0], RECURSIVA[2], RECURSIVA[3])]:
        cajas.append((texto, cx - RW / 2 + 12, cy - RH / 2 + 8, cx + RW / 2 - 12, cy + RH / 2 - 8))
    for ent, nombre, tipo, ax, ay in atributos:
        w, h = tamano_atributo(nombre)
        cajas.append((f"{ent}.{nombre}", ax - w / 2, ay - h / 2, ax + w / 2, ay + h / 2))
    cajas.append(("leyenda", *caja_leyenda))
    problemas = []
    for i, a in enumerate(cajas):
        for b in cajas[i + 1:]:
            if a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]:
                problemas.append(f"se superponen {a[0]} y {b[0]}")
        if a[1] < 10 or a[2] < 90 or a[3] > ANCHO - 10 or a[4] > ALTO - 10:
            problemas.append(f"{a[0]} queda fuera del lienzo")
    for x1, y1, x2, y2, propios in segmentos:
        for c in cajas:
            if c[0] in propios:
                continue
            for k in range(1, 40):
                t = k / 40
                x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                if c[1] + 2 < x < c[3] - 2 and c[2] + 2 < y < c[4] - 2:
                    problemas.append(f"la línea {'/'.join(sorted(propios))} atraviesa {c[0]}")
                    break
    print("\n".join(problemas) if problemas else "Sin superposiciones ni cruces con formas.")


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/diagramas")
    carpeta.mkdir(parents=True, exist_ok=True)
    generar(carpeta)
