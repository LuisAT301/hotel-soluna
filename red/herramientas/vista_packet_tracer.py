"""Vista de referencia de cómo debe quedar la red del hotel en el espacio lógico de Cisco Packet Tracer 9.0.1.

Uso: python3 red/herramientas/vista_packet_tracer.py docs/diagramas
Escribe red-packet-tracer.svg; el PNG se obtiene del SVG con un navegador.

A diferencia de red-hotel (la topología conceptual por VLAN), esta vista imita lo que se ve en Packet Tracer:
iconos parecidos a los del programa, el modelo de cada equipo, el puerto en cada extremo de cada cable (como con
la opción "Always Show Port Labels"), cable directo continuo y cruzado punteado, como los dibuja Packet Tracer,
las áreas del hotel como rectángulos de color y el orden de armado numerado. Los puertos y modelos son los de
red/README.md (secciones 1 y 2).
"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

FUENTE = "DejaVu Sans, Arial, Helvetica, sans-serif"
ANCHO, ALTO = 2240, 1620
AZUL, AZUL_OSC, GRIS, VERDE = "#2E7CC4", "#1B4F7E", "#5F6B76", "#2FB344"

# --- Iconos parecidos a los de Packet Tracer (centrados en 0,0) ---------------------------------------
ICONOS = {
    "router": ('<ellipse cx="0" cy="8" rx="26" ry="9" fill="#174A78"/><rect x="-26" y="-8" width="52" height="16" '
               f'fill="{AZUL}"/><ellipse cx="0" cy="-8" rx="26" ry="9" fill="#5FA4E0"/>'
               '<path d="M-12 -12 L-4 -8 M-12 -12 L-11 -6 M12 -4 L4 -8 M12 -4 L11 -10 M-12 -4 L-4 -8 M-12 -4 L-6 -3 '
               'M12 -12 L4 -8 M12 -12 L6 -13" stroke="white" stroke-width="2"/>'),
    "switch": (f'<path d="M-28 -6 L-20 -14 H28 L20 -6 Z" fill="#5FA4E0"/><rect x="-28" y="-6" width="48" height="16" '
               f'fill="{AZUL}"/><path d="M20 -6 L28 -14 V2 L20 10 Z" fill="#174A78"/>'
               '<path d="M-20 -10 H6 M2 -13 L6 -10 L2 -7 M10 -10 H-14 M-10 -13 L-14 -10 L-10 -7" stroke="white" '
               'stroke-width="1.6" fill="none" transform="translate(0 0)"/>'),
    "multicapa": ('<path d="M-30 -8 L-22 -16 H30 L22 -8 Z" fill="#7BC4C4"/><rect x="-30" y="-8" width="52" height="20" '
                  'fill="#178A8A"/><path d="M22 -8 L30 -16 V4 L22 12 Z" fill="#0C5C5C"/>'
                  '<circle cx="-4" cy="-12" r="5" fill="none" stroke="white" stroke-width="1.6"/>'
                  '<path d="M-22 -12 H-10 M2 -12 H14" stroke="white" stroke-width="1.6"/>'),
    "servidor": ('<rect x="-14" y="-24" width="28" height="48" rx="2" fill="#8A97A6"/>'
                 '<rect x="-10" y="-19" width="20" height="5" fill="#3D4852"/><rect x="-10" y="-11" width="20" '
                 f'height="5" fill="#3D4852"/><circle cx="6" cy="14" r="2.5" fill="{VERDE}"/>'),
    "pc": ('<rect x="-22" y="-20" width="30" height="22" rx="2" fill="#3D4852"/><rect x="-19" y="-17" width="24" '
           'height="16" fill="#8ECAE6"/><rect x="-11" y="2" width="8" height="6" fill="#8A97A6"/>'
           '<rect x="-17" y="8" width="20" height="3" fill="#8A97A6"/><rect x="11" y="-20" width="12" height="31" '
           'rx="1" fill="#8A97A6"/>'),
    "telefono": ('<path d="M-18 -2 L-14 14 H14 L18 -2 Z" fill="#3D4852"/><path d="M-20 -8 C-20 -18 20 -18 20 -8 L15 -3 '
                 'L10 -6 H-10 L-15 -3 Z" fill="#8A97A6"/><rect x="-7" y="1" width="14" height="5" fill="#8ECAE6"/>'),
    "ap": ('<rect x="-22" y="0" width="44" height="12" rx="2" fill="#8A97A6"/><line x1="12" y1="0" x2="16" y2="-16" '
           'stroke="#3D4852" stroke-width="3"/><path d="M8 -16 A9 9 0 0 1 24 -16 M3 -20 A15 15 0 0 1 29 -20" '
           f'fill="none" stroke="{AZUL}" stroke-width="2"/><circle cx="-12" cy="6" r="2" fill="{VERDE}"/>'),
    "laptop": ('<rect x="-18" y="-16" width="36" height="22" rx="2" fill="#3D4852"/><rect x="-15" y="-13" width="30" '
               'height="16" fill="#8ECAE6"/><path d="M-24 8 H24 L20 14 H-20 Z" fill="#8A97A6"/>'),
    "smartphone": ('<rect x="-10" y="-20" width="20" height="40" rx="4" fill="#3D4852"/><rect x="-7" y="-15" '
                   'width="14" height="28" fill="#8ECAE6"/>'),
    "tablet": ('<rect x="-16" y="-20" width="32" height="40" rx="4" fill="#3D4852"/><rect x="-12" y="-16" width="24" '
               'height="30" fill="#8ECAE6"/>'),
    "impresora": ('<rect x="-12" y="-20" width="24" height="12" fill="white" stroke="#8A97A6"/><rect x="-22" y="-8" '
                  'width="44" height="20" rx="3" fill="#8A97A6"/><rect x="-14" y="6" width="28" height="10" '
                  'fill="white" stroke="#8A97A6"/>'),
    "camara": ('<g transform="rotate(-10)"><rect x="-20" y="-10" width="32" height="14" rx="3" fill="#D5DBE1" '
               'stroke="#8A97A6" stroke-width="2"/><circle cx="14" cy="-3" r="6" fill="#3D4852"/></g>'
               '<rect x="-4" y="4" width="5" height="12" fill="#8A97A6"/><circle cx="-12" cy="-4" r="2.5" '
               'fill="#C0392B"/>'),
}

# --- Áreas (rectángulos de Packet Tracer): (x, y, ancho, alto, título, color) -------------------------
AREAS = [
    (1180, 36, 860, 210, "INTERNET (simulada)", "#E8F1FB"),
    (1200, 262, 260, 100, "BORDE", "#FBE9E7"),
    (520, 380, 1700, 250, "CUARTO DE COMUNICACIONES", "#EEF7F2"),
    (20, 700, 1150, 560, "PLANTA BAJA · RECEPCIÓN, ADMINISTRACIÓN Y CAJAS", "#FFF8E6"),
    (1185, 700, 340, 560, "PISO 1", "#F3EEF9"),
    (1540, 700, 340, 560, "PISO 2", "#F3EEF9"),
    (1895, 700, 325, 560, "PISO 3", "#F3EEF9"),
]

# --- Equipos: clave: (icono, x, y, nombre, modelo, posición de la etiqueta) --------------------------
# La etiqueta va "abajo" (por defecto), a la "derecha", a la "izquierda", "arriba" o "arriba-izq", donde no la crucen cables.
EQUIPOS = {
    "isp": ("router", 1330, 140, "R-ISP", "ISR4331", "izquierda"),
    "swi": ("switch", 1600, 140, "SW-INTERNET", "2960-24TT", "abajo"),
    "nube": ("servidor", 1860, 96, "NUBE", "Server-PT", "derecha"),
    "dns": ("servidor", 1860, 196, "DNS-PUBLICO", "Server-PT", "derecha"),
    "borde": ("router", 1330, 305, "R-BORDE", "ISR4331", "derecha"),
    "nucleo": ("multicapa", 1330, 570, "SW-NUCLEO", "3650-24PS + AC-POWER-SUPPLY", "arriba-izq"),
    "tel": ("router", 860, 570, "R-TELEFONIA", "2811", "abajo"),
    "nodo": ("servidor", 1600, 480, "NODO-CONTINGENCIA", "Server-PT · 192.168.40.10", "arriba"),
    "resp": ("servidor", 1800, 480, "SERVIDOR-RESPALDOS", "Server-PT · 192.168.40.11", "arriba"),
    "serv": ("servidor", 2000, 480, "SERVIDOR-SERVICIOS", "Server-PT · 192.168.40.12", "arriba"),
    "swr": ("switch", 595, 760, "SW-RECEPCION", "3560-24PS", "izquierda"),
    "sw1": ("switch", 1355, 760, "SW-PISO1", "3560-24PS", "derecha"),
    "sw2": ("switch", 1710, 760, "SW-PISO2", "3560-24PS", "derecha"),
    "sw3": ("switch", 2060, 760, "SW-PISO3", "3560-24PS", "derecha"),
    # Planta baja
    "telr": ("telefono", 80, 980, "TEL-RECEPCION", "IP Phone 7960", "abajo"),
    "pcr2": ("pc", 190, 980, "PC-RECEPCION-2", "PC-PT", "abajo"),
    "imp": ("impresora", 300, 980, "IMPRESORA", "Printer-PT", "abajo"),
    "ger": ("pc", 410, 980, "PC-GERENCIA", "PC-PT", "abajo"),
    "ti": ("pc", 520, 980, "PC-TI", "PC-PT", "abajo"),
    "caja1": ("pc", 630, 980, "CAJA-RESTAURANTE", "PC-PT", "abajo"),
    "caja2": ("pc", 745, 980, "CAJA-BAR", "PC-PT", "abajo"),
    "app": ("ap", 855, 980, "AP-PERSONAL", "AccessPoint-PT", "abajo"),
    "apl": ("ap", 965, 980, "AP-LOBBY", "AccessPoint-PT", "abajo"),
    "caml": ("camara", 1075, 980, "CAM-LOBBY", "IoT Webcam", "abajo"),
    "pcr1": ("pc", 80, 1150, "PC-RECEPCION-1", "PC-PT", "abajo"),
    "tab": ("tablet", 820, 1150, "TABLET-LIMPIEZA", "Tablet PC", "abajo"),
    "lap": ("laptop", 1000, 1150, "LAPTOP-HUESPED", "Laptop-PT + WPC300N", "abajo"),
}
for n, x0 in ((1, 1355), (2, 1710), (3, 2060)):
    EQUIPOS[f"ap{n}"] = ("ap", x0 - 122, 980, f"AP-PISO{n}", "AccessPoint-PT", "abajo")
    EQUIPOS[f"t{n}a"] = ("telefono", x0 - 40, 980, f"TEL-{n}01", "IP Phone 7960", "abajo")
    EQUIPOS[f"t{n}b"] = ("telefono", x0 + 40, 980, f"TEL-{n}02", "IP Phone 7960", "abajo")
    EQUIPOS[f"cam{n}"] = ("camara", x0 + 122, 980, f"CAM-PISO{n}", "IoT Webcam", "abajo")
    EQUIPOS[f"h{n}"] = ("smartphone", x0 - 122, 1150, f"HUESPED-{n}", "Smartphone-PT", "abajo")

# En los equipos de los que salen muchos cables, la etiqueta del puerto se aleja del icono (fracción del largo
# del cable), para que las etiquetas queden separadas donde los cables ya se abrieron en abanico. Solo aplica
# en el extremo de origen del cable (los enlaces de bajada), no en el de llegada.
FRACCION_ETIQUETA = {"nucleo": 0.3, "swr": 0.42, "sw1": 0.42, "sw2": 0.42, "sw3": 0.42}

# --- Cables: (desde, puerto, hasta, puerto, tipo); tipo: directo, cruzado, doble (EtherChannel), wifi ----------
CABLES = [
    ("isp", "G0/0/1", "swi", "G0/1", "directo"),
    ("swi", "Fa0/1", "nube", "Fa0", "directo"),
    ("swi", "Fa0/2", "dns", "Fa0", "directo"),
    ("isp", "G0/0/0", "borde", "G0/0/1", "cruzado"),
    ("borde", "G0/0/0", "nucleo", "G1/0/24", "directo"),
    ("nucleo", "G1/0/20", "tel", "Fa0/0", "directo"),
    ("nucleo", "G1/0/10", "nodo", "Fa0", "directo"),
    ("nucleo", "G1/0/11", "resp", "Fa0", "directo"),
    ("nucleo", "G1/0/12", "serv", "Fa0", "directo"),
    ("nucleo", "G1/0/1-2", "swr", "G0/1-2", "doble"),
    ("nucleo", "G1/0/3-4", "sw1", "G0/1-2", "doble"),
    ("nucleo", "G1/0/5-6", "sw2", "G0/1-2", "doble"),
    ("nucleo", "G1/0/7-8", "sw3", "G0/1-2", "doble"),
    ("swr", "Fa0/1", "telr", "Switch", "directo"),
    ("telr", "PC", "pcr1", "Fa0", "directo"),
    ("swr", "Fa0/2", "pcr2", "Fa0", "directo"),
    ("swr", "Fa0/3", "imp", "Fa0", "directo"),
    ("swr", "Fa0/5", "ger", "Fa0", "directo"),
    ("swr", "Fa0/6", "ti", "Fa0", "directo"),
    ("swr", "Fa0/8", "caja1", "Fa0", "directo"),
    ("swr", "Fa0/9", "caja2", "Fa0", "directo"),
    ("swr", "Fa0/11", "app", "Port 0", "directo"),
    ("swr", "Fa0/12", "apl", "Port 0", "directo"),
    ("swr", "Fa0/14", "caml", "Fa0", "directo"),
    ("app", "", "tab", "", "wifi"),
    ("apl", "", "lap", "", "wifi"),
]
for n in (1, 2, 3):
    CABLES += [(f"sw{n}", "Fa0/1", f"ap{n}", "Port 0", "directo"), (f"sw{n}", "Fa0/2", f"t{n}a", "Switch", "directo"),
               (f"sw{n}", "Fa0/3", f"t{n}b", "Switch", "directo"), (f"sw{n}", "Fa0/5", f"cam{n}", "Fa0", "directo"),
               (f"ap{n}", "", f"h{n}", "", "wifi")]

# --- Orden de armado: (número, x, y del círculo, texto del panel) --------------------------------------
PASOS = [
    (1, 1100, 535, "Coloque los equipos por área y cambie el Display Name. Al SW-NUCLEO (3650) póngale el "
                   "módulo AC-POWER-SUPPLY en la pestaña Physical."),
    (2, 1180, 665, "Cablee con los puertos indicados: cruzado (punteado) entre routers y entre switches; directo "
                   "en lo demás. Los enlaces dobles son dos cables cada uno."),
    (3, 1250, 92, "Pegue R-ISP.txt y luego R-BORDE.txt en la CLI (enable, configure terminal)."),
    (4, 1420, 570, "Pegue SW-NUCLEO.txt: crea las VLAN, el DHCP, las ACL y los EtherChannel Po1 a Po4."),
    (5, 595, 720, "Pegue SW-RECEPCION.txt y SW-PISO1 a SW-PISO3.txt: los enlaces dobles pasan de naranja a verde."),
    (6, 860, 525, "Pegue R-TELEFONIA.txt (central telefónica CME)."),
    (7, 2085, 480, "Servidores: IP fija, DNS, HTTP, NTP y Syslog según red/README.md, sección 3.3."),
    (8, 300, 1070, "Equipos finales en DHCP; impresora y cámaras con IP fija (sección 3.4)."),
    (9, 910, 1070, "Wi-Fi: SSID, WPA2-PSK y canal en cada AccessPoint-PT y en sus clientes (sección 3.5)."),
    (10, 130, 1070, "Teléfonos: conéctelos en orden (100, 101, 102, 201, 202, 301, 302) para que la extensión "
                   "coincida con la habitación."),
]


def texto(x, y, contenido, tamano=11, color="#1F2933", negrita=False, ancla="middle", fondo=False):
    """Texto (con recuadro blanco detrás si se pide, para leerse sobre los cables)."""
    peso = ' font-weight="700"' if negrita else ""
    caja = ""
    if fondo:
        w = len(contenido) * tamano * 0.6 + 6
        x0 = {"middle": x - w / 2, "start": x - 3, "end": x - w + 3}[ancla]
        caja = f'<rect x="{x0:.1f}" y="{y - tamano + 1:.1f}" width="{w:.1f}" height="{tamano + 3}" rx="2" fill="white"/>'
    return (caja + f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tamano}" text-anchor="{ancla}" fill="{color}"{peso}>'
            f'{escape(contenido)}</text>')


def recortar(x1, y1, x2, y2, margen):
    """Acorta el segmento en ambos extremos para que el cable termine en el borde del icono."""
    largo = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / largo, (y2 - y1) / largo
    return x1 + ux * margen, y1 + uy * margen, x2 - ux * margen, y2 - uy * margen, ux, uy


def generar(salida):
    """Dibuja la vista y escribe red-packet-tracer.svg."""
    capas = {"areas": [], "cables": [], "puertos": [], "equipos": [], "pasos": []}
    for x, y, w, h, titulo, color in AREAS:
        capas["areas"].append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" stroke="#B8C2CC" '
                              f'stroke-width="1.5"/>' + texto(x + 10, y + 20, titulo, 13, "#3D4852", True, "start"))

    for a, pa, b, pb, tipo in CABLES:
        _, x1, y1, *_r = EQUIPOS[a]
        _, x2, y2, *_r = EQUIPOS[b]
        sx, sy, ex, ey, ux, uy = recortar(x1, y1, x2, y2, 30)
        if tipo == "wifi":
            capas["cables"].append(f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{GRIS}" '
                                   'stroke-width="1.6" stroke-dasharray="2 5"/>')
            continue
        desplazamientos = (-4, 4) if tipo == "doble" else (0,)
        for d in desplazamientos:
            nx, ny = -uy * d, ux * d
            guiones = ' stroke-dasharray="7 5"' if tipo in ("cruzado", "doble") else ""
            capas["cables"].append(f'<line x1="{sx + nx:.1f}" y1="{sy + ny:.1f}" x2="{ex + nx:.1f}" y2="{ey + ny:.1f}" '
                                   f'stroke="#1F2933" stroke-width="1.6"{guiones}/>')
        # Luces de enlace (los triángulos verdes de Packet Tracer) y etiquetas de puerto
        largo = math.hypot(x2 - x1, y2 - y1)
        for px, py, puerto, signo, equipo in ((sx, sy, pa, 1, a), (ex, ey, pb, -1, b)):
            lx, ly = px + ux * 8 * signo, py + uy * 8 * signo
            capas["puertos"].append(f'<polygon points="{lx - 4:.1f},{ly + 3:.1f} {lx + 4:.1f},{ly + 3:.1f} '
                                    f'{lx:.1f},{ly - 4:.1f}" fill="{VERDE}"/>')
            if puerto:
                fraccion = FRACCION_ETIQUETA.get(equipo, 0) if signo == 1 else 0
                distancia = max(30, fraccion * largo)
                tx, ty = px + ux * distancia * signo, py + uy * distancia * signo
                capas["puertos"].append(texto(tx, ty + 4, puerto, 9.5, "#1B4F7E", False, "middle", True))

    for icono, x, y, nombre, modelo, lugar in EQUIPOS.values():
        capas["equipos"].append(f'<g transform="translate({x} {y})">{ICONOS[icono]}</g>')
        if lugar == "derecha":
            capas["equipos"].append(texto(x + 36, y - 2, nombre, 11.5, "#1F2933", True, "start", True)
                                    + texto(x + 36, y + 13, modelo, 9.5, GRIS, False, "start", True))
        elif lugar == "izquierda":
            capas["equipos"].append(texto(x - 36, y - 2, nombre, 11.5, "#1F2933", True, "end", True)
                                    + texto(x - 36, y + 13, modelo, 9.5, GRIS, False, "end", True))
        elif lugar == "arriba":
            capas["equipos"].append(texto(x, y - 48, nombre, 11, "#1F2933", True, "middle", True)
                                    + texto(x, y - 35, modelo, 9.2, GRIS, False, "middle", True))
        elif lugar == "arriba-izq":
            capas["equipos"].append(texto(x - 36, y - 32, nombre, 11.5, "#1F2933", True, "end", True)
                                    + texto(x - 36, y - 18, modelo, 9.5, GRIS, False, "end", True))
        else:
            capas["equipos"].append(texto(x, y + 38, nombre, 11, "#1F2933", True, "middle", True)
                                    + texto(x, y + 51, modelo, 9.2, GRIS, False, "middle", True))

    for numero, x, y, _t in PASOS:
        capas["pasos"].append(f'<circle cx="{x}" cy="{y}" r="13" fill="#D9730D" stroke="white" stroke-width="2"/>'
                              + texto(x, y + 5, str(numero), 13, "white", True))

    # Panel inferior: orden de armado y convenciones
    py = 1290
    panel = [f'<rect x="20" y="{py}" width="{ANCHO - 40}" height="{ALTO - py - 20}" rx="6" fill="#F7F9FC" '
             f'stroke="#C9D3E3"/>', texto(36, py + 26, "Orden de armado (los números naranjas del diagrama)", 14,
                                          "#1F2933", True, "start")]
    columnas = 2
    for i, (numero, _x, _y, contenido) in enumerate(PASOS):
        cx = 36 + (i % columnas) * 1080
        cy = py + 56 + (i // columnas) * 38
        panel.append(f'<circle cx="{cx + 10}" cy="{cy - 4}" r="11" fill="#D9730D"/>' + texto(cx + 10, cy + 1, str(numero),
                                                                                          11.5, "white", True))
        panel.append(texto(cx + 30, cy, contenido, 12, "#1F2933", False, "start"))
    ly = ALTO - 40
    panel.append(texto(36, ly, "Convenciones:", 12, "#1F2933", True, "start"))
    panel.append(f'<line x1="140" y1="{ly - 4}" x2="190" y2="{ly - 4}" stroke="#1F2933" stroke-width="1.6"/>'
                 + texto(198, ly, "cable directo (Copper Straight-Through)", 12, "#1F2933", False, "start"))
    panel.append(f'<line x1="500" y1="{ly - 4}" x2="550" y2="{ly - 4}" stroke="#1F2933" stroke-width="1.6" '
                 'stroke-dasharray="7 5"/>' + texto(558, ly, "cable cruzado (Copper Cross-Over)", 12, "#1F2933", False,
                                                    "start"))
    panel.append(f'<line x1="830" y1="{ly - 8}" x2="880" y2="{ly - 8}" stroke="#1F2933" stroke-width="1.6" '
                 f'stroke-dasharray="7 5"/><line x1="830" y1="{ly}" x2="880" y2="{ly}" stroke="#1F2933" '
                 'stroke-width="1.6" stroke-dasharray="7 5"/>'
                 + texto(888, ly, "enlace doble EtherChannel: dos cables cruzados", 12, "#1F2933", False, "start"))
    panel.append(f'<line x1="1230" y1="{ly - 4}" x2="1280" y2="{ly - 4}" stroke="{GRIS}" stroke-width="1.6" '
                 'stroke-dasharray="2 5"/>' + texto(1288, ly, "inalámbrico (WPA2)", 12, "#1F2933", False, "start"))
    panel.append(texto(1450, ly, "Azul junto a cada cable: puerto de ese extremo (active Options > Preferences > "
                                 "Always Show Port Labels).", 12, "#1B4F7E", False, "start"))

    cabecera = [texto(20, 26, "Hotel Soluna en Cisco Packet Tracer 9.0.1: cómo debe quedar el espacio lógico", 20,
                      "#1B4F7E", True, "start")]
    svg = ([f'<svg xmlns="http://www.w3.org/2000/svg" width="{ANCHO}" height="{ALTO}" viewBox="0 0 {ANCHO} {ALTO}" '
            f'font-family="{FUENTE}"><rect width="100%" height="100%" fill="white"/>']
           + cabecera + capas["areas"] + capas["cables"] + capas["equipos"] + capas["puertos"] + capas["pasos"]
           + panel + ["</svg>\n"])
    (salida / "red-packet-tracer.svg").write_text("".join(svg), encoding="utf-8")


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/diagramas")
    carpeta.mkdir(parents=True, exist_ok=True)
    generar(carpeta)
