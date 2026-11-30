"""Diagrama de la red del Hotel Soluna en SVG y draw.io (mismas posiciones en ambos)."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

SALIDA = Path(sys.argv[1])
ANCHO, ALTO = 1820, 1150
FUENTE = "DejaVu Sans, Arial, Helvetica, sans-serif"

VLAN = {  # id: (nombre, color)
    10: ("Recepción", "#1F6FB2"), 20: ("Administración", "#2E8B3E"), 30: ("Puntos de venta", "#C0392B"),
    40: ("Servidores", "#6B4FA0"), 50: ("Personal (Wi-Fi)", "#138D90"), 60: ("Voz", "#D9730D"),
    70: ("Seguridad", "#7A5230"), 80: ("Huéspedes", "#C2407F"), 99: ("Gestión", "#5F6B76"),
}
TIPO = {"router": "#0B3954", "switch": "#087E8B", "servidor": "#5C4D7D", "nube": "#3A506B"}

svg, cel = [], []
cajas = {}
n_id = [0]


def nuevo_id():
    """Identificador correlativo para cada celda del archivo draw.io (c1, c2, ...)."""
    n_id[0] += 1
    return f"c{n_id[0]}"


def tenue(hexa, f=0.88):
    """Versión clara del color (mezclada con blanco en la proporción f), para el relleno de los equipos finales."""
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(int(c + (255 - c) * f) for c in (r, g, b))


def zona(x, y, w, h, titulo):
    """Rectángulo punteado con título que agrupa equipos (una planta, el cuarto de comunicaciones...)."""
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#F7F5F0" stroke="#C9C2B3" stroke-dasharray="6 4"/>'
               f'<text x="{x + 14}" y="{y + 22}" font-size="14" font-weight="700" fill="#4A4A4A">{escape(titulo)}</text>')
    cel.append(f'<mxCell id="{nuevo_id()}" value="{escape(titulo)}" style="rounded=1;arcSize=4;dashed=1;fillColor=#F7F5F0;'
               f'strokeColor=#C9C2B3;verticalAlign=top;align=left;spacingLeft=10;fontStyle=1;fontSize=14;fontColor=#4A4A4A;" '
               f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')


def equipo(clave, x, y, w, h, nombre, detalle, tipo=None, vlan=None):
    """Caja de un equipo: los de infraestructura van rellenos; los finales, del color de su VLAN."""
    if tipo:
        relleno, borde, color = TIPO[tipo], TIPO[tipo], "#FFFFFF"
    else:
        relleno, borde, color = tenue(VLAN[vlan][1]), VLAN[vlan][1], "#1F2933"
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{relleno}" stroke="{borde}" stroke-width="2"/>'
               f'<text x="{x + w / 2}" y="{y + h / 2 - 3}" text-anchor="middle" font-size="12" font-weight="700" fill="{color}">{escape(nombre)}</text>'
               f'<text x="{x + w / 2}" y="{y + h / 2 + 12}" text-anchor="middle" font-size="10" fill="{color}">{escape(detalle)}</text>')
    id_ = nuevo_id()
    valor = escape(f"<b>{nombre}</b><br><font style='font-size:10px'>{detalle}</font>", {'"': "&quot;"})
    cel.append(f'<mxCell id="{id_}" value="{valor}" style="rounded=1;whiteSpace=wrap;html=1;fillColor={relleno};'
               f'strokeColor={borde};strokeWidth=2;fontColor={color};fontSize=12;" vertex="1" parent="1">'
               f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    cajas[clave] = (x, y, w, h, id_)


def centro(c, lado):
    """Punto medio del lado indicado de una caja, donde empieza o termina un enlace."""
    x, y, w, h, _ = cajas[c]
    return {"arriba": (x + w / 2, y), "abajo": (x + w / 2, y + h), "izq": (x, y + h / 2), "der": (x + w, y + h / 2)}[lado]


def enlace(a, b, lado_a, lado_b, tipo="cable", puntos=(), etiqueta=None, color="#4A4A4A", desde=None, etiqueta_en=None):
    """cable, doble (EtherChannel) o inalambrico; puntos: codos intermedios."""
    p = [desde or centro(a, lado_a), *puntos, centro(b, lado_b)]
    ruta = " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
    if tipo == "doble":
        svg.append(f'<polyline points="{ruta}" fill="none" stroke="{color}" stroke-width="7"/>'
                   f'<polyline points="{ruta}" fill="none" stroke="#FFFFFF" stroke-width="3"/>')
    elif tipo == "inalambrico":
        svg.append(f'<polyline points="{ruta}" fill="none" stroke="{color}" stroke-width="1.6" stroke-dasharray="5 4"/>')
    else:
        svg.append(f'<polyline points="{ruta}" fill="none" stroke="{color}" stroke-width="1.6"/>')
    estilo = {"doble": "shape=link;width=4;", "inalambrico": "dashed=1;", "cable": ""}[tipo]
    pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in puntos)
    geo = f'<mxGeometry relative="1" as="geometry">{"<Array as=" + chr(34) + "points" + chr(34) + ">" + pts + "</Array>" if pts else ""}</mxGeometry>'
    val = escape(etiqueta or "", {'"': "&quot;"})
    cel.append(f'<mxCell id="{nuevo_id()}" value="{val}" style="endArrow=none;html=1;rounded=0;strokeColor={color};'
               f'fontSize=10;labelBackgroundColor=#FFFFFF;{estilo}" edge="1" parent="1" source="{cajas[a][4]}" '
               f'target="{cajas[b][4]}">{geo}</mxCell>')
    if etiqueta:
        (x1, y1), (x2, y2) = p[0], p[-1]
        xm, ym = etiqueta_en or ((x1 + x2) / 2, (y1 + y2) / 2)
        svg.append(f'<rect x="{xm - len(etiqueta) * 3.1 - 4}" y="{ym - 9}" width="{len(etiqueta) * 6.2 + 8}" height="16" rx="3" fill="#FFFFFF"/>'
                   f'<text x="{xm}" y="{ym + 3}" text-anchor="middle" font-size="10" fill="#4A4A4A">{escape(etiqueta)}</text>')


# ---- Internet simulada ----
zona(640, 20, 900, 175, "Internet (simulada)")
equipo("isp", 830, 70, 140, 50, "R-ISP", "ISR4331 · proveedor", tipo="router")
equipo("swi", 1050, 70, 140, 50, "SW-INTERNET", "2960", tipo="switch")
equipo("nube", 1290, 45, 220, 50, "NUBE", "198.51.100.10 · Vercel y Supabase", tipo="nube")
equipo("dns", 1290, 125, 220, 50, "DNS-PUBLICO", "198.51.100.53", tipo="nube")
enlace("isp", "swi", "der", "izq", etiqueta="198.51.100.0/24")
enlace("swi", "nube", "der", "izq", puntos=[(1240, 95), (1240, 70)])
enlace("swi", "dns", "der", "izq", puntos=[(1240, 95), (1240, 150)])

# ---- Borde ----
zona(700, 215, 400, 90, "Borde del hotel")
equipo("borde", 830, 240, 140, 50, "R-BORDE", "ISR4331 · NAT y filtro", tipo="router")
enlace("isp", "borde", "abajo", "arriba", etiqueta="203.0.113.0/30")

# ---- Nucleo y servidores ----
zona(380, 325, 1160, 175, "Cuarto de comunicaciones")
equipo("nucleo", 810, 385, 180, 54, "SW-NUCLEO", "3650-24PS · capa 3, DHCP, ACL", tipo="switch")
equipo("tel", 440, 387, 230, 50, "R-TELEFONIA", "2811 · central (CME) · 192.168.60.2", tipo="router")
equipo("nodo", 1120, 350, 300, 40, "NODO-CONTINGENCIA", "192.168.40.10 · Docker del bloque 4", tipo="servidor")
equipo("resp", 1120, 397, 300, 40, "SERVIDOR-RESPALDOS", "192.168.40.11 · respaldos y grabador", tipo="servidor")
equipo("serv", 1120, 444, 300, 40, "SERVIDOR-SERVICIOS", "192.168.40.12 · DNS interno, NTP, Syslog", tipo="servidor")
enlace("borde", "nucleo", "abajo", "arriba", etiqueta="10.0.0.0/30 (enrutado)")
enlace("nucleo", "tel", "izq", "der", etiqueta="VLAN 60", color=VLAN[60][1])
for s, yy in (("nodo", 370), ("resp", 417), ("serv", 464)):
    enlace("nucleo", s, "der", "izq", puntos=[(1060, 412), (1060, yy)], color=VLAN[40][1])

# ---- Planta baja ----
zona(20, 530, 840, 495, "Planta baja")
equipo("swr", 360, 560, 160, 50, "SW-RECEPCION", "3560-24PS · 192.168.99.11", tipo="switch")
izquierda = [("pcr2", "PC-RECEPCION-2", "VLAN 10 · DHCP", 10), ("ger", "PC-GERENCIA", "VLAN 20 · DHCP", 20),
             ("ti", "PC-TI", "VLAN 20 · administra la red", 20), ("caja1", "CAJA-RESTAURANTE", "VLAN 30 · PCI DSS", 30),
             ("caja2", "CAJA-BAR", "VLAN 30 · PCI DSS", 30)]
derecha = [("telr", "TEL-RECEPCION", "VLAN 60 · ext. 100", 60), ("app", "AP-PERSONAL", "VLAN 50 · Soluna-Personal", 50),
           ("apl", "AP-LOBBY", "VLAN 80 · Soluna-Huespedes", 80), ("caml", "CAM-LOBBY", "VLAN 70 · 192.168.70.21", 70),
           ("imp", "IMPRESORA-RECEPCION", "VLAN 10 · 192.168.10.20", 10)]
for i, (k, nom, det, v) in enumerate(izquierda):
    y = 650 + i * 72
    equipo(k, 60, y, 210, 48, nom, det, vlan=v)
    enlace("swr", k, "abajo", "der", puntos=[(400, 610), (400, y + 24)], color=VLAN[v][1])
for i, (k, nom, det, v) in enumerate(derecha):
    y = 650 + i * 72
    equipo(k, 520, y, 190, 48, nom, det, vlan=v)
    enlace("swr", k, "abajo", "izq", puntos=[(480, 610), (480, y + 24)], color=VLAN[v][1])
equipo("pcr1", 725, 650, 128, 48, "PC-RECEPCION-1", "VLAN 10 · DHCP", vlan=10)
enlace("telr", "pcr1", "der", "izq", color=VLAN[10][1])
equipo("tab", 725, 722, 128, 48, "TABLET-LIMPIEZA", "inalámbrica", vlan=50)
enlace("app", "tab", "der", "izq", tipo="inalambrico", color=VLAN[50][1])
equipo("lap", 725, 794, 128, 48, "LAPTOP-HUESPED", "inalámbrica", vlan=80)
enlace("apl", "lap", "der", "izq", tipo="inalambrico", color=VLAN[80][1])

# ---- Pisos ----
for n, x0 in ((1, 880), (2, 1195), (3, 1510)):
    zona(x0, 530, 300, 495, f"Piso {n}")
    sw = f"sw{n}"
    equipo(sw, x0 + 70, 560, 160, 50, f"SW-PISO{n}", f"3560-24PS · 192.168.99.{11 + n}", tipo="switch")
    filas = [(f"ap{n}", f"AP-PISO{n}", "VLAN 80 · Wi-Fi", 80), (f"t{n}a", f"TEL-{n}01", "VLAN 60 + 80", 60),
             (f"t{n}b", f"TEL-{n}02", "VLAN 60 + 80", 60), (f"cam{n}", f"CAM-PISO{n}", f"VLAN 70 · .{21 + n}", 70)]
    for i, (k, nom, det, v) in enumerate(filas):
        y = 650 + i * 72
        equipo(k, x0 + 50, y, 122, 48, nom, det, vlan=v)
        enlace(sw, k, "abajo", "izq", puntos=[(x0 + 30, 610), (x0 + 30, y + 24)] if False else [(x0 + 110, 610), (x0 + 110, 640), (x0 + 30, 640), (x0 + 30, y + 24)], color=VLAN[v][1])
    equipo(f"h{n}", x0 + 185, 650, 108, 48, f"HUESPED-{n}", "teléfono", vlan=80)
    enlace(f"ap{n}", f"h{n}", "der", "izq", tipo="inalambrico", color=VLAN[80][1])

# ---- Enlaces dobles del nucleo a cada switch de acceso ----
for i, (sw, po) in enumerate((("swr", "Po1 LACP"), ("sw1", "Po2 LACP"), ("sw2", "Po3 LACP"), ("sw3", "Po4 LACP"))):
    xs = 846 + i * 36                       # cada enlace baja del nucleo por su propio lugar
    yb = (515, 524, 515, 506)[i]            # canal entre zonas: el mas cercano va mas abajo, asi no se cruzan
    xd = cajas[sw][0] + cajas[sw][2] / 2
    enlace("nucleo", sw, "abajo", "arriba", tipo="doble", color="#087E8B", desde=(xs, 439),
           puntos=[(xs, yb), (xd, yb)], etiqueta=po, etiqueta_en=(xd + 34 if i else xd - 34, 545))

# ---- Leyenda ----
ly = 1045
svg.append(f'<text x="20" y="{ly + 12}" font-size="13" font-weight="700" fill="#4A4A4A">VLAN</text>')
x = 70
for vid, (nombre, color) in VLAN.items():
    texto = f"{vid} {nombre}"
    svg.append(f'<rect x="{x}" y="{ly}" width="14" height="14" rx="3" fill="{tenue(color)}" stroke="{color}" stroke-width="2"/>'
               f'<text x="{x + 20}" y="{ly + 12}" font-size="12" fill="#1F2933">{escape(texto)}</text>')
    x += 30 + len(texto) * 7.2
ly2 = 1085
svg.append(f'<polyline points="20,{ly2 + 7} 70,{ly2 + 7}" stroke="#087E8B" stroke-width="7"/>'
           f'<polyline points="20,{ly2 + 7} 70,{ly2 + 7}" stroke="#FFFFFF" stroke-width="3"/>'
           f'<text x="80" y="{ly2 + 11}" font-size="12" fill="#1F2933">Enlace doble (EtherChannel LACP, 2 x 1 Gb/s)</text>'
           f'<polyline points="400,{ly2 + 7} 450,{ly2 + 7}" stroke="#4A4A4A" stroke-width="1.6"/>'
           f'<text x="460" y="{ly2 + 11}" font-size="12" fill="#1F2933">Cable</text>'
           f'<polyline points="520,{ly2 + 7} 570,{ly2 + 7}" stroke="#4A4A4A" stroke-width="1.6" stroke-dasharray="5 4"/>'
           f'<text x="580" y="{ly2 + 11}" font-size="12" fill="#1F2933">Inalámbrico (WPA2)</text>'
           f'<text x="760" y="{ly2 + 11}" font-size="12" fill="#5F6B76">Teléfonos: VLAN 60 de voz y toma de red de la habitación en la 80. '
           f'La VLAN 40 (servidores) llega solo al núcleo.</text>')
svg.append(f'<text x="{ANCHO - 20}" y="{ALTO - 12}" text-anchor="end" font-size="11" fill="#8A8A8A">Hotel Soluna · red del hotel (bloque 5) · Cisco Packet Tracer 9.0.1</text>')

SALIDA.mkdir(parents=True, exist_ok=True)
(SALIDA / "red-hotel.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{ANCHO}" height="{ALTO}" viewBox="0 0 {ANCHO} {ALTO}" '
    f'font-family="{FUENTE}"><rect width="100%" height="100%" fill="#FFFFFF"/>' + "".join(svg) + "</svg>\n")
(SALIDA / "red-hotel.drawio").write_text(
    '<mxfile host="app.diagrams.net"><diagram name="Red del hotel" id="redhotel"><mxGraphModel dx="1200" dy="800" '
    f'grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
    f'pageWidth="{ANCHO}" pageHeight="{ALTO}" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
    + "".join(cel) + "</root></mxGraphModel></diagram></mxfile>\n")
print("listo")
