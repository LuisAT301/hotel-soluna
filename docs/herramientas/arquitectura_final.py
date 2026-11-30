"""Arquitectura final del Hotel Soluna: nube, clientes, Internet y red del hotel, con iconos animados.

Uso: python3 docs/herramientas/arquitectura_final.py docs/diagramas
Escribe:
  arquitectura-final.drawio   para abrir y editar en draw.io (app.diagrams.net o la aplicación de escritorio);
                              los iconos se mueven y las conexiones de datos muestran el flujo animado.
  arquitectura-final.svg      la misma imagen, animada, para verla en el navegador o en GitHub.
El PNG (estático) se obtiene del SVG con un navegador.

Los iconos son los de iconos_animados.py. Las posiciones son las mismas en los dos archivos.
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from iconos_animados import ICONOS, svg_base64  # noqa: E402

FUENTE = "DejaVu Sans, Arial, Helvetica, sans-serif"
ANCHO, ALTO = 2480, 1840
LADO = 64                                    # tamaño de cada icono

# Tipos de conexión: (color, grosor, guiones del SVG, animada, texto de la leyenda)
CONEXIONES = {
    "https": ("#1F6FB2", 2.2, "9 6", True, "HTTPS (navegador, API y servicios)"),
    "datos": ("#1E7F5C", 2.2, "9 6", True, "Conexión a la base (TLS, pooler)"),
    "correo": ("#D9730D", 2.2, "9 6", True, "Correo (SMTP con TLS)"),
    "respaldo": ("#5C4D7D", 2.2, "4 5", True, "Respaldo y restauración"),
    "interno": ("#0E7C86", 2, "6 5", True, "Tareas automáticas (pg_cron y pg_net)"),
    "despliegue": ("#5F6B76", 2, "9 6", True, "Despliegue continuo"),
    "cable": ("#4A4A4A", 1.6, "", False, "Cable de red (Ethernet)"),
    "troncal": ("#0E7C86", 4.5, "", False, "Enlace doble EtherChannel (2 x 1 Gb/s)"),
    "wifi": ("#1F6FB2", 1.8, "3 5", True, "Inalámbrico (WPA2)"),
}

# Zonas: clave: (x, y, ancho, alto, título, relleno, borde)
ZONAS = {
    "clientes": (20, 96, 380, 584, "Clientes en Internet", "#FDF6EC", "#E3B887"),
    "externos": (660, 96, 1700, 150, "Servicios externos (SaaS)", "#F4F6F8", "#B9C2CC"),
    "vercel": (660, 276, 600, 400, "Vercel · plataforma y funciones sin servidor", "#EEF3F9", "#8FB0D3"),
    "supabase": (1340, 276, 1020, 400, "Supabase · base de datos como servicio (us-east-1)", "#EEF7F2", "#8FC1A4"),
    "hotel": (20, 760, 2440, 900, "Hotel Soluna · red local segmentada en VLAN (bloque 5)", "#F7F5F0", "#C9C2B3"),
    "cuarto": (1980, 800, 460, 470, "Cuarto de comunicaciones · VLAN 40", "#F1EEF8", "#B9AED2"),
}

# Nodos: clave: (icono, centro x, centro y, nombre, detalle)
NODOS = {
    # Clientes
    "movil": ("telefono", 110, 220, "Huésped", "teléfono"),
    "laptop": ("laptop", 290, 220, "Huésped", "computadora"),
    "ota": ("edificio", 200, 470, "Agencia de viajes", "OTA, avisos firmados"),
    "internet": ("internet", 540, 440, "Internet", ""),
    "isp": ("router", 540, 690, "R-ISP", "proveedor de Internet"),
    # Servicios externos
    "brevo": ("correo", 1020, 166, "Brevo", "correo transaccional"),
    "github": ("git", 1700, 166, "GitHub", "código y migraciones"),
    # Vercel
    "cdn": ("cdn", 780, 470, "Sitio web", "CDN global"),
    "api": ("funcion", 1020, 380, "API FastAPI", "Python, región iad1"),
    "sim": ("funcion", 1020, 580, "Simulador", "pasarela, Hacienda, OTA"),
    # Supabase
    "pooler": ("pooler", 1460, 380, "Pooler", "Supavisor, puerto 6543"),
    "db": ("base", 1700, 380, "PostgreSQL 17", "esquemas hotel y simulador"),
    "cron": ("reloj", 1940, 380, "pg_cron", "7 tareas programadas"),
    "net": ("envio", 1940, 580, "pg_net", "avisos a la API"),
    # Hotel
    "borde": ("firewall", 900, 860, "R-BORDE", "NAT y filtro de entrada"),
    "nucleo": ("switch_l3", 900, 1040, "SW-NÚCLEO", "capa 3: VLAN, DHCP y ACL"),
    "telefonia": ("central", 600, 1040, "R-TELEFONÍA", "central IP (CME)"),
    "nodo": ("contenedor", 2210, 880, "NODO-CONTINGENCIA", "Docker: API y PostgreSQL"),
    "respaldos": ("servidor", 2210, 1040, "SERVIDOR-RESPALDOS", "pg_dump cada 6 horas"),
    "servicios": ("servidor", 2210, 1200, "SERVIDOR-SERVICIOS", "DNS, NTP y Syslog"),
    "sw_rec": ("switch", 360, 1250, "SW-RECEPCIÓN", "planta baja"),
    "sw_p1": ("switch", 960, 1250, "SW-PISO1", ""),
    "sw_p2": ("switch", 1360, 1250, "SW-PISO2", ""),
    "sw_p3": ("switch", 1760, 1250, "SW-PISO3", ""),
    # Equipos de la planta baja
    "pc_rec": ("pc", 90, 1450, "PC-RECEPCIÓN", "VLAN 10"),
    "pc_ger": ("pc", 200, 1450, "PC-GERENCIA", "VLAN 20"),
    "caja": ("caja", 310, 1450, "CAJAS", "VLAN 30 · PCI DSS"),
    "tel_rec": ("telefono_ip", 420, 1450, "TEL-RECEPCIÓN", "VLAN 60 · voz"),
    "cam_lobby": ("camara", 530, 1450, "CÁMARAS", "VLAN 70"),
    "ap_personal": ("ap", 640, 1450, "AP-PERSONAL", "VLAN 50"),
    "tablet": ("tablet", 640, 1590, "Tablet de limpieza", ""),
    # Equipos de cada piso
    "ap_p1": ("ap", 850, 1450, "AP-PISO1", "VLAN 80 · huéspedes"),
    "tel_p1": ("telefono_ip", 960, 1450, "TEL-101/102", "VLAN 60"),
    "cam_p1": ("camara", 1070, 1450, "CAM-PISO1", "VLAN 70"),
    "huesped_wifi": ("telefono", 850, 1590, "Huésped en el Wi-Fi", ""),
    "ap_p2": ("ap", 1250, 1450, "AP-PISO2", "VLAN 80"),
    "tel_p2": ("telefono_ip", 1360, 1450, "TEL-201/202", "VLAN 60"),
    "cam_p2": ("camara", 1470, 1450, "CAM-PISO2", "VLAN 70"),
    "ap_p3": ("ap", 1650, 1450, "AP-PISO3", "VLAN 80"),
    "tel_p3": ("telefono_ip", 1760, 1450, "TEL-301/302", "VLAN 60"),
    "cam_p3": ("camara", 1870, 1450, "CAM-PISO3", "VLAN 70"),
}

# Conexiones: (origen, destino, tipo, puntos [(x, y), ...] incluidos los extremos, etiqueta, doble sentido)
# Los extremos se escriben a mano para que coincidan con el lado del icono por el que sale o entra la línea.
LINEAS = [
    # Clientes, Internet y nube
    ("movil", "internet", "https", [(142, 230), (508, 430)], "", True),
    ("laptop", "internet", "https", [(322, 236), (508, 436)], "", True),
    ("ota", "internet", "https", [(232, 466), (508, 446)], "", True),
    ("internet", "cdn", "https", [(572, 450), (748, 466)], "HTTPS", True),
    ("cdn", "api", "https", [(812, 458), (900, 458), (900, 380), (988, 380)], "/api/*", False),
    ("cdn", "sim", "https", [(812, 484), (920, 484), (920, 580), (988, 580)], "tarjeta (tokens)", False),
    ("api", "sim", "https", [(1020, 412), (1020, 548)], "cobros, facturas · avisos HMAC", True),
    ("api", "pooler", "datos", [(1052, 380), (1428, 380)], "app_hotel", False),
    ("sim", "pooler", "datos", [(1052, 580), (1300, 580), (1300, 398), (1428, 398)], "app_simulador", False),
    ("pooler", "db", "datos", [(1492, 380), (1668, 380)], "", False),
    ("cron", "db", "interno", [(1908, 380), (1732, 380)], "ejecuta", False),
    ("cron", "net", "interno", [(1940, 412), (1940, 548)], "si hay avisos", False),
    ("net", "api", "interno", [(1972, 580), (2100, 580), (2100, 322), (1040, 322), (1040, 348)],
     "POST /api/avisos/enviar", False),
    ("api", "brevo", "correo", [(1020, 348), (1020, 198)], "SMTP", False),
    ("brevo", "laptop", "correo", [(988, 158), (290, 150), (290, 188)], "confirmaciones, facturas y avisos", False),
    ("github", "vercel", "despliegue", [(1668, 166), (1200, 166), (1200, 276)], "cada cambio", False),
    ("github", "supabase", "despliegue", [(1700, 198), (1700, 276)], "migraciones", False),
    ("db", "respaldos", "respaldo", [(1700, 412), (1700, 712), (2330, 712), (2330, 1040), (2242, 1040)],
     "pg_dump del esquema hotel (TLS)", False),
    ("respaldos", "nodo", "respaldo", [(2210, 1008), (2210, 912)], "restaura", False),
    # Internet y hotel
    ("internet", "isp", "cable", [(540, 472), (540, 658)], "", False),
    ("isp", "borde", "cable", [(572, 690), (900, 690), (900, 828)], "203.0.113.0/30", False),
    ("borde", "nucleo", "cable", [(900, 892), (900, 1008)], "10.0.0.0/30", False),
    ("nucleo", "telefonia", "cable", [(868, 1040), (632, 1040)], "VLAN 60", False),
    ("nucleo", "nodo", "cable", [(932, 1030), (2100, 1030), (2100, 880), (2178, 880)], "", False),
    ("nucleo", "respaldos", "cable", [(932, 1040), (2178, 1040)], "", False),
    ("nucleo", "servicios", "cable", [(932, 1050), (2100, 1050), (2100, 1200), (2178, 1200)], "", False),
    ("nucleo", "sw_rec", "troncal", [(875, 1072), (875, 1160), (360, 1160), (360, 1228)], "Po1", False),
    ("nucleo", "sw_p1", "troncal", [(930, 1072), (930, 1145), (960, 1145), (960, 1228)], "Po2", False),
    ("nucleo", "sw_p2", "troncal", [(915, 1072), (915, 1160), (1360, 1160), (1360, 1228)], "Po3", False),
    ("nucleo", "sw_p3", "troncal", [(945, 1072), (945, 1135), (1760, 1135), (1760, 1228)], "Po4", False),
]
# Cada switch de acceso reparte a sus equipos por un tronco común
for sw, equipos in (("sw_rec", ("pc_rec", "pc_ger", "caja", "tel_rec", "cam_lobby", "ap_personal")),
                    ("sw_p1", ("ap_p1", "tel_p1", "cam_p1")), ("sw_p2", ("ap_p2", "tel_p2", "cam_p2")),
                    ("sw_p3", ("ap_p3", "tel_p3", "cam_p3"))):
    xs = NODOS[sw][1]
    for eq in equipos:
        xe = NODOS[eq][1]
        LINEAS.append((sw, eq, "cable", [(xs, 1272), (xs, 1378), (xe, 1378), (xe, 1428)], "", False))
LINEAS += [
    ("ap_personal", "tablet", "wifi", [(640, 1472), (640, 1558)], "Soluna-Personal", False),
    ("ap_p1", "huesped_wifi", "wifi", [(850, 1472), (850, 1558)], "Soluna-Huespedes", False),
]

# Posición de las etiquetas que, en el centro de su línea, quedarían sobre otro texto
ETIQUETA_EN = {
    ("github", "supabase"): (1760, 252),
    ("cdn", "sim"): (848, 540),
    ("ap_personal", "tablet"): (722, 1540),
    ("ap_p1", "huesped_wifi"): (935, 1540),
}


def etiqueta_svg(x, y, texto, tamano=11, color="#1F2933", negrita=False, fondo=True):
    """Texto centrado con un recuadro blanco detrás, para que se lea sobre las líneas."""
    if not texto:
        return ""
    w = len(texto) * tamano * 0.58 + 8
    rect = (f'<rect x="{x - w / 2:.1f}" y="{y - tamano + 1:.1f}" width="{w:.1f}" height="{tamano + 4}" rx="3" '
            f'fill="white" fill-opacity="0.92"/>') if fondo else ""
    peso = ' font-weight="700"' if negrita else ""
    return (rect + f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tamano}" text-anchor="middle" fill="{color}"{peso}>'
            f'{escape(texto)}</text>')


def medio(puntos):
    """Centro del tramo más largo: ahí va la etiqueta de la conexión."""
    tramos = list(zip(puntos, puntos[1:]))
    (x1, y1), (x2, y2) = max(tramos, key=lambda t: abs(t[1][0] - t[0][0]) + abs(t[1][1] - t[0][1]))
    return (x1 + x2) / 2, (y1 + y2) / 2


def generar(salida):
    """Escribe el SVG animado y el archivo de draw.io."""
    svg, celdas, aristas = [], [], []
    ids = {}

    # Zonas (contenedores)
    for clave, (x, y, w, h, titulo, relleno, borde) in ZONAS.items():
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{relleno}" stroke="{borde}" '
                   f'stroke-width="2" stroke-dasharray="8 5"/><text x="{x + 16}" y="{y + 24}" font-size="15" '
                   f'font-weight="700" fill="#3D4852">{escape(titulo)}</text>')
        ids[clave] = f"z_{clave}"
        celdas.append(f'<mxCell id="z_{clave}" value="{escape(titulo)}" style="rounded=1;arcSize=3;dashed=1;'
                      f'fillColor={relleno};strokeColor={borde};strokeWidth=2;verticalAlign=top;align=left;'
                      f'spacingLeft=14;spacingTop=4;fontStyle=1;fontSize=15;fontColor=#3D4852;container=0;" '
                      f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
                      f'</mxCell>')

    # Conexiones (debajo de los iconos)
    etiquetas = []
    for n, (origen, destino, tipo, puntos, texto, doble) in enumerate(LINEAS):
        color, grosor, guiones, animada, _ = CONEXIONES[tipo]
        ruta = " ".join(f"{x},{y}" for x, y in puntos)
        if tipo == "troncal":
            svg.append(f'<polyline points="{ruta}" fill="none" stroke="{color}" stroke-width="7"/>'
                       f'<polyline points="{ruta}" fill="none" stroke="white" stroke-width="2.5"/>')
        else:
            anim = ('<animate attributeName="stroke-dashoffset" from="30" to="0" dur="1.1s" '
                    'repeatCount="indefinite"/>' if animada else "")
            marcas = f' marker-end="url(#p{tipo})"' + (f' marker-start="url(#p{tipo})"' if doble else "")
            marcas = marcas if animada else ""
            dash = f' stroke-dasharray="{guiones}"' if guiones else ""
            svg.append(f'<polyline points="{ruta}" fill="none" stroke="{color}" stroke-width="{grosor}"{dash}'
                       f'{marcas}>{anim}</polyline>')
        if texto:
            ex, ey = ETIQUETA_EN.get((origen, destino), medio(puntos))
            etiquetas.append(etiqueta_svg(ex, ey + 4, texto, 11, color, False))
        estilo = (f"edgeStyle=none;html=1;rounded=0;strokeColor={color};strokeWidth={grosor};fontSize=11;"
                  f"fontColor={color};labelBackgroundColor=#FFFFFF;")
        if tipo == "troncal":
            estilo += "shape=link;width=3;endArrow=none;"
        elif animada:
            estilo += ("flowAnimation=1;endArrow=block;endFill=1;" + ("startArrow=block;startFill=1;" if doble
                                                                       else "startArrow=none;"))
        else:
            estilo += "endArrow=none;"
        if tipo == "wifi":
            estilo += "dashed=1;dashPattern=3 5;"
        pts = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in puntos[1:-1])
        (x1, y1), (x2, y2) = puntos[0], puntos[-1]
        aristas.append((n, origen, destino, estilo, texto, x1, y1, x2, y2, pts))

    # Iconos y nombres
    for clave, (icono, cx, cy, nombre, detalle) in NODOS.items():
        x, y = cx - LADO / 2, cy - LADO / 2
        svg.append(f'<svg x="{x}" y="{y}" width="{LADO}" height="{LADO}" viewBox="0 0 64 64">'
                   + ICONOS[icono].split(">", 1)[1].rsplit("</svg>", 1)[0] + "</svg>")
        svg.append(etiqueta_svg(cx, cy + LADO / 2 + 15, nombre, 12.5, "#1F2933", True))
        if detalle:
            svg.append(etiqueta_svg(cx, cy + LADO / 2 + 30, detalle, 10.5, "#5F6B76"))
        ids[clave] = f"n_{clave}"
        valor = f"<b>{escape(nombre)}</b>" + (f"<br><font style='font-size:10px' color='#5F6B76'>"
                                              f"{escape(detalle)}</font>" if detalle else "")
        celdas.append(f'<mxCell id="n_{clave}" value="{escape(valor, {chr(34): "&quot;"})}" style="shape=image;'
                      f'html=1;verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#FFFFFF;'
                      f'imageAspect=0;aspect=fixed;fontSize=12;image=data:image/svg+xml,{svg_base64(icono)};" '
                      f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{LADO}" height="{LADO}" '
                      f'as="geometry"/></mxCell>')
    svg += etiquetas

    def relativo(clave, x, y):
        """Posición del punto dentro de la forma (0 a 1), para fijar por dónde sale o entra la línea."""
        if clave in NODOS:
            bx, by, bw, bh = NODOS[clave][1] - LADO / 2, NODOS[clave][2] - LADO / 2, LADO, LADO
        else:
            bx, by, bw, bh = ZONAS[clave][:4]
        return (min(max((x - bx) / bw, 0), 1), min(max((y - by) / bh, 0), 1))

    for n, origen, destino, estilo, texto, x1, y1, x2, y2, pts in aristas:
        sx, sy = relativo(origen, x1, y1)
        tx, ty = relativo(destino, x2, y2)
        estilo += (f"exitX={sx:.3f};exitY={sy:.3f};exitDx=0;exitDy=0;exitPerimeter=0;"
                   f"entryX={tx:.3f};entryY={ty:.3f};entryDx=0;entryDy=0;entryPerimeter=0;")
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        celdas.append(f'<mxCell id="e{n}" value="{escape(texto)}" style="{estilo}" edge="1" parent="1" '
                      f'source="{ids[origen]}" target="{ids[destino]}"><mxGeometry relative="1" as="geometry">'
                      f'<mxPoint x="{x1}" y="{y1}" as="sourcePoint"/><mxPoint x="{x2}" y="{y2}" as="targetPoint"/>'
                      f'{arr}</mxGeometry></mxCell>')

    # Título y leyenda
    titulo = "Hotel Soluna: arquitectura final"
    subtitulo = ("Clientes, nube y red del hotel. Las líneas punteadas que se mueven son flujos de datos; las "
                 "continuas, cableado físico.")
    svg.insert(0, f'<text x="20" y="44" font-size="26" font-weight="700" fill="#1E3A5F">{titulo}</text>'
                  f'<text x="20" y="74" font-size="14" fill="#5F6B76">{escape(subtitulo)}</text>')
    celdas.insert(0, f'<mxCell id="titulo" value="&lt;b&gt;{titulo}&lt;/b&gt;&lt;br&gt;&lt;font style=&quot;'
                     f'font-size:14px&quot; color=&quot;#5F6B76&quot;&gt;{escape(subtitulo)}&lt;/font&gt;" '
                     f'style="text;html=1;align=left;verticalAlign=top;fontSize=26;fontColor=#1E3A5F;" vertex="1" '
                     f'parent="1"><mxGeometry x="20" y="14" width="1500" height="70" as="geometry"/></mxCell>')
    ly = 1700
    svg.append(f'<text x="20" y="{ly}" font-size="14" font-weight="700" fill="#3D4852">Conexiones</text>')
    x = 130
    leyenda_drawio = []
    for tipo, (color, grosor, guiones, animada, texto) in CONEXIONES.items():
        if tipo == "troncal":
            muestra = (f'<line x1="{x}" y1="{ly - 5}" x2="{x + 40}" y2="{ly - 5}" stroke="{color}" stroke-width="7"/>'
                       f'<line x1="{x}" y1="{ly - 5}" x2="{x + 40}" y2="{ly - 5}" stroke="white" stroke-width="2.5"/>')
        else:
            dash = f' stroke-dasharray="{guiones}"' if guiones else ""
            anim = ('<animate attributeName="stroke-dashoffset" from="30" to="0" dur="1.1s" repeatCount="indefinite"/>'
                    if animada else "")
            muestra = (f'<line x1="{x}" y1="{ly - 5}" x2="{x + 40}" y2="{ly - 5}" stroke="{color}" '
                       f'stroke-width="{grosor}"{dash}>{anim}</line>')
        svg.append(muestra + f'<text x="{x + 48}" y="{ly}" font-size="12" fill="#1F2933">{escape(texto)}</text>')
        leyenda_drawio.append(f'<font color="{color}">━━</font> {escape(texto)}')
        x += 90 + len(texto) * 6.6
        if x > ANCHO - 360:
            x, ly = 130, ly + 30
    nota = ("El personal del hotel usa el mismo sitio que los huéspedes: sale por R-BORDE (NAT) a Internet. Si la "
            "nube falla, el NODO-CONTINGENCIA restaura la última copia y el hotel sigue operando en la red local.")
    svg.append(f'<text x="20" y="{ly + 38}" font-size="12.5" fill="#5F6B76">{escape(nota)}</text>')
    celdas.append(f'<mxCell id="leyenda" value="{escape("<b>Conexiones</b><br>" + "<br>".join(leyenda_drawio) + "<br><br>" + nota, {chr(34): "&quot;"})}" '
                  f'style="text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=12;" vertex="1" '
                  f'parent="1"><mxGeometry x="20" y="{ALTO - 150}" width="1400" height="140" as="geometry"/>'
                  f'</mxCell>')

    marcadores = "".join(
        f'<marker id="p{tipo}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        for tipo, (color, *_r) in CONEXIONES.items())
    (salida / "arquitectura-final.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ANCHO}" height="{ALTO}" viewBox="0 0 {ANCHO} {ALTO}" '
        f'font-family="{FUENTE}"><defs>{marcadores}</defs><rect width="100%" height="100%" fill="white"/>'
        + "".join(svg) + "</svg>\n", encoding="utf-8")
    (salida / "arquitectura-final.drawio").write_text(
        '<mxfile host="app.diagrams.net"><diagram name="Arquitectura final" id="arquitecturafinal">'
        f'<mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
        f'fold="1" page="1" pageScale="1" pageWidth="{ANCHO}" pageHeight="{ALTO}" math="0" shadow="0"><root>'
        '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(celdas)
        + "</root></mxGraphModel></diagram></mxfile>\n", encoding="utf-8")


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/diagramas")
    carpeta.mkdir(parents=True, exist_ok=True)
    generar(carpeta)
