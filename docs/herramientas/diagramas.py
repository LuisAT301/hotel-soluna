"""Diagramas del bloque 6 del Hotel Soluna, en SVG y draw.io (mismas posiciones en ambos).

Genera en docs/diagramas/:
  arquitectura-nube      componentes en la nube, proveedores y nodo local de contingencia
  despliegue-docker      contenedores, redes, puertos y volúmenes del prototipo en Docker
  ciclo-reserva          estados de una reserva y qué los cambia (personas y tareas automáticas)
  flujo-pago             secuencia del pago con tarjeta y del pago con comprobante
  tareas-automaticas     tareas de pg_cron, avisos por correo con pg_net y la simulación

Uso: python docs/herramientas/diagramas.py docs/diagramas
Después, los PNG se obtienen del SVG con cualquier navegador (ver README, sección Arquitectura).
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

FUENTE = "DejaVu Sans, Arial, Helvetica, sans-serif"
TINTA, GRIS, SUAVE = "#1F2933", "#5F6B76", "#4A4A4A"
COLOR = {  # tipo de elemento: (relleno, borde, texto)
    "persona": ("#FDF3E7", "#D9730D", TINTA),
    "vercel": ("#0B3954", "#0B3954", "#FFFFFF"),
    "supabase": ("#1E7F5C", "#1E7F5C", "#FFFFFF"),
    "externo": ("#E8EEF4", "#3A506B", TINTA),
    "local": ("#EFEAF7", "#5C4D7D", TINTA),
    "contenedor": ("#087E8B", "#087E8B", "#FFFFFF"),
    "dato": ("#FFFFFF", "#1E7F5C", TINTA),
    "estado": ("#E8F1FA", "#1F6FB2", TINTA),
    "final": ("#F2F2F2", "#5F6B76", TINTA),
    "nota": ("#FFFBEA", "#C9A227", TINTA),
}
ACTOR = {"persona": "#D9730D", "sistema": "#1E7F5C", "nube": "#0B3954"}


def esc(texto):
    """Escapa el texto para usarlo dentro de un atributo XML (también las comillas dobles)."""
    return escape(texto, {'"': "&quot;"})


class Diagrama:
    """Lienzo con zonas, cajas, flechas y textos que se escribe a la vez en SVG y en draw.io."""

    def __init__(self, nombre, titulo, ancho, alto):
        """Prepara un lienzo vacío: nombre del archivo, título, tamaño en píxeles y las listas de salida."""
        self.nombre, self.titulo, self.ancho, self.alto = nombre, titulo, ancho, alto
        self.svg, self.cel, self.cajas, self.n = [], [], {}, 0

    def _id(self):
        """Identificador correlativo para cada celda de draw.io (c1, c2, ...)."""
        self.n += 1
        return f"c{self.n}"

    # ---- elementos ----
    def zona(self, x, y, w, h, titulo, relleno="#F7F5F0", borde="#C9C2B3"):
        """Rectángulo punteado con título que agrupa cajas (un proveedor, una red, un equipo)."""
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{relleno}" stroke="{borde}" '
                        f'stroke-dasharray="6 4"/><text x="{x + 14}" y="{y + 22}" font-size="14" font-weight="700" '
                        f'fill="{SUAVE}">{escape(titulo)}</text>')
        self.cel.append(f'<mxCell id="{self._id()}" value="{esc(titulo)}" style="rounded=1;arcSize=3;dashed=1;'
                        f'fillColor={relleno};strokeColor={borde};verticalAlign=top;align=left;spacingLeft=10;'
                        f'fontStyle=1;fontSize=14;fontColor={SUAVE};" vertex="1" parent="1">'
                        f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def caja(self, clave, x, y, w, h, nombre, lineas=(), tipo="externo", forma="caja"):
        """Caja con un nombre en negrita y líneas de detalle; forma "base" dibuja un cilindro."""
        relleno, borde, color = COLOR[tipo]
        if forma == "base":
            e = 9
            self.svg.append(f'<path d="M{x},{y + e} a{w / 2},{e} 0 0,0 {w},0 a{w / 2},{e} 0 0,0 {-w},0 v{h - 2 * e} '
                            f'a{w / 2},{e} 0 0,0 {w},0 v{-(h - 2 * e)}" fill="{relleno}" stroke="{borde}" stroke-width="2"/>')
            estilo = f"shape=cylinder3;boundedLbl=1;size={e};"
        elif forma == "estado":
            self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{relleno}" '
                            f'stroke="{borde}" stroke-width="2"/>')
            estilo = "rounded=1;arcSize=50;"
        else:
            self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{relleno}" '
                            f'stroke="{borde}" stroke-width="2"/>')
            estilo = "rounded=1;arcSize=8;"
        total = 1 + len(lineas)
        y0 = y + h / 2 - (total - 1) * 7.5 + 4 + (4 if forma == "base" else 0)
        self.svg.append(f'<text x="{x + w / 2}" y="{y0}" text-anchor="middle" font-size="13" font-weight="700" '
                        f'fill="{color}">{escape(nombre)}</text>')
        for i, linea in enumerate(lineas, 1):
            self.svg.append(f'<text x="{x + w / 2}" y="{y0 + i * 15}" text-anchor="middle" font-size="11" '
                            f'fill="{color}">{escape(linea)}</text>')
        html = f"<b>{escape(nombre)}</b>" + "".join(f"<br><font style='font-size:11px'>{escape(l)}</font>" for l in lineas)
        id_ = self._id()
        self.cel.append(f'<mxCell id="{id_}" value="{esc(html)}" style="{estilo}whiteSpace=wrap;html=1;'
                        f'fillColor={relleno};strokeColor={borde};strokeWidth=2;fontColor={color};fontSize=13;" '
                        f'vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
                        f'</mxCell>')
        self.cajas[clave] = (x, y, w, h, id_)

    def punto(self, clave, lado, desplazamiento=0):
        """Punto medio del lado indicado de una caja, corrido ``desplazamiento`` píxeles a lo largo del lado."""
        x, y, w, h, _ = self.cajas[clave]
        return {"arriba": (x + w / 2 + desplazamiento, y), "abajo": (x + w / 2 + desplazamiento, y + h),
                "izq": (x, y + h / 2 + desplazamiento), "der": (x + w, y + h / 2 + desplazamiento)}[lado]

    def flecha(self, a, b, lado_a, lado_b, etiqueta=None, codos=(), color=SUAVE, punteada=False, doble=False,
               en=None, da=0, db=0, ancho_etiqueta=None):
        """Flecha de la caja a a la b; codos: puntos intermedios; en: posición de la etiqueta."""
        p = [self.punto(a, lado_a, da), *codos, self.punto(b, lado_b, db)]
        self._linea(p, color, punteada, doble)
        estilo = "dashed=1;" if punteada else ""
        inicio = "startArrow=block;startFill=1;" if doble else "startArrow=none;"
        pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in codos)
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        self.cel.append(f'<mxCell id="{self._id()}" value="{esc(etiqueta or "")}" style="edgeStyle=none;html=1;'
                        f'rounded=0;endArrow=block;endFill=1;{inicio}strokeColor={color};strokeWidth=1.6;{estilo}'
                        f'fontSize=11;fontColor={TINTA};labelBackgroundColor=#FFFFFF;" edge="1" parent="1" '
                        f'source="{self.cajas[a][4]}" target="{self.cajas[b][4]}"><mxGeometry relative="1" '
                        f'as="geometry">{arr}</mxGeometry></mxCell>')
        if etiqueta:
            self._etiqueta(etiqueta, en or self._medio(p), ancho_etiqueta)

    def linea_libre(self, p, color=SUAVE, punteada=False, flecha=True, etiqueta=None, en=None, grosor=1.6):
        """Flecha entre dos puntos cualesquiera (se usa en el diagrama de secuencia)."""
        self._linea(p, color, punteada, False, flecha, grosor)
        (x1, y1), (x2, y2) = p[0], p[-1]
        estilo = "dashed=1;" if punteada else ""
        fin = "endArrow=block;endFill=1;" if flecha else "endArrow=none;"
        pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in p[1:-1])
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        self.cel.append(f'<mxCell id="{self._id()}" value="{esc(etiqueta or "")}" style="html=1;rounded=0;{fin}'
                        f'strokeColor={color};strokeWidth={grosor};{estilo}fontSize=11;fontColor={TINTA};'
                        f'labelBackgroundColor=#FFFFFF;verticalAlign=bottom;" edge="1" parent="1"><mxGeometry '
                        f'relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/><mxPoint x="{x2}" '
                        f'y="{y2}" as="targetPoint"/>{arr}</mxGeometry></mxCell>')
        if etiqueta:
            self._etiqueta(etiqueta, en or self._medio(p))

    def texto(self, x, y, contenido, tamano=11, color=GRIS, negrita=False, ancla="start", fondo=False):
        """Texto suelto; con ``fondo`` lleva un recuadro blanco para leerse sobre las líneas."""
        peso = ' font-weight="700"' if negrita else ""
        if fondo:
            w = len(contenido) * tamano * 0.6 + 8
            x0 = {"start": x - 4, "middle": x - w / 2, "end": x - w + 4}[ancla]
            self.svg.append(f'<rect x="{x0}" y="{y - tamano}" width="{w}" height="{tamano + 4}" rx="2" fill="#FFFFFF"/>')
        self.svg.append(f'<text x="{x}" y="{y}" text-anchor="{ancla}" font-size="{tamano}" fill="{color}"{peso}>'
                        f'{escape(contenido)}</text>')
        w = len(contenido) * tamano * 0.6 + 10
        x0 = {"start": x, "middle": x - w / 2, "end": x - w}[ancla]
        alin = {"start": "left", "middle": "center", "end": "right"}[ancla]
        self.cel.append(f'<mxCell id="{self._id()}" value="{esc(contenido)}" style="text;html=1;align={alin};'
                        f'verticalAlign=middle;fontSize={tamano};fontColor={color};fontStyle={1 if negrita else 0};" '
                        f'vertex="1" parent="1"><mxGeometry x="{x0:.0f}" y="{y - tamano - 2}" width="{w:.0f}" '
                        f'height="{tamano + 8}" as="geometry"/></mxCell>')

    def rect(self, x, y, w, h, relleno, borde, punteado=False):
        """Rectángulo sin texto (barras de activación y bandas)."""
        guiones = ' stroke-dasharray="5 4"' if punteado else ""
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{relleno}" stroke="{borde}"{guiones}/>')
        self.cel.append(f'<mxCell id="{self._id()}" value="" style="rounded=0;fillColor={relleno};strokeColor={borde};'
                        f'{"dashed=1;" if punteado else ""}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" '
                        f'width="{w}" height="{h}" as="geometry"/></mxCell>')

    # ---- auxiliares ----
    def _linea(self, p, color, punteada, doble, flecha=True, grosor=1.6):
        """Dibuja la polilínea en el SVG (con punta de flecha en el extremo final) y recuerda su color."""
        ruta = " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
        guiones = ' stroke-dasharray="6 4"' if punteada else ""
        marcas = f' marker-end="url(#f{color[1:]})"' if flecha else ""
        if doble:
            marcas += f' marker-start="url(#i{color[1:]})"'
        self.svg.append(f'<polyline points="{ruta}" fill="none" stroke="{color}" stroke-width="{grosor}"{guiones}{marcas}/>')
        self._colores = getattr(self, "_colores", set()) | {color}

    @staticmethod
    def _medio(p):
        """Centro del tramo más largo de la ruta: ahí se coloca la etiqueta por omisión."""
        tramos = list(zip(p, p[1:]))
        (x1, y1), (x2, y2) = max(tramos, key=lambda t: abs(t[1][0] - t[0][0]) + abs(t[1][1] - t[0][1]))
        return (x1 + x2) / 2, (y1 + y2) / 2

    def _etiqueta(self, texto, en, ancho=None):
        """Etiqueta de una flecha (una o varias líneas) sobre un recuadro blanco."""
        xm, ym = en
        lineas = texto.split("\n")
        w = ancho or max(len(l) for l in lineas) * 6.3 + 10
        h = 15 * len(lineas) + 2
        self.svg.append(f'<rect x="{xm - w / 2}" y="{ym - h / 2}" width="{w}" height="{h}" rx="3" fill="#FFFFFF" '
                        f'fill-opacity="0.95"/>')
        for i, l in enumerate(lineas):
            self.svg.append(f'<text x="{xm}" y="{ym - h / 2 + 12 + i * 15}" text-anchor="middle" font-size="11" '
                            f'fill="{TINTA}">{escape(l)}</text>')

    def guardar(self, carpeta):
        """Escribe el SVG (con las puntas de flecha de cada color usado) y el archivo de draw.io."""
        self.texto(self.ancho - 20, self.alto - 12, f"Hotel Soluna · {self.titulo} · bloque 6", 11, "#8A8A8A",
                   ancla="end")
        marcadores = "".join(
            f'<marker id="f{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
            f'<marker id="i{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
            for c in sorted(getattr(self, "_colores", set())))
        (carpeta / f"{self.nombre}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.ancho}" height="{self.alto}" viewBox="0 0 '
            f'{self.ancho} {self.alto}" font-family="{FUENTE}"><defs>{marcadores}</defs><rect width="100%" '
            f'height="100%" fill="#FFFFFF"/>' + "".join(self.svg) + "</svg>\n")
        (carpeta / f"{self.nombre}.drawio").write_text(
            f'<mxfile host="app.diagrams.net"><diagram name="{esc(self.titulo)}" id="{self.nombre}"><mxGraphModel '
            f'dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
            f'page="1" pageScale="1" pageWidth="{self.ancho}" pageHeight="{self.alto}" math="0" shadow="0"><root>'
            f'<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cel) + "</root></mxGraphModel></diagram>"
            "</mxfile>\n")


# =====================================================================
# 1. Arquitectura en la nube
# =====================================================================
def arquitectura_nube():
    """Usuarios, Vercel, Supabase, proveedores externos y el nodo local, con sus comunicaciones."""
    d = Diagrama("arquitectura-nube", "arquitectura en la nube", 1680, 1100)
    d.texto(20, 34, "Arquitectura en la nube del Hotel Soluna", 20, TINTA, True)
    d.texto(20, 56, "Componentes, proveedores y comunicaciones. Todas las conexiones viajan cifradas (HTTPS o TLS).", 12)

    d.zona(20, 80, 240, 540, "Usuarios")
    d.caja("huesped", 45, 130, 190, 64, "Huésped", ["navegador o teléfono"], "persona")
    d.caja("personal", 45, 250, 190, 78, "Personal del hotel", ["recepción, limpieza,", "mantenimiento, gerencia"], "persona")
    d.caja("buzon", 45, 520, 190, 56, "Buzón del huésped", ["correo personal"], "persona")

    d.zona(300, 80, 720, 540, "Vercel (plataforma y funciones sin servidor)")
    d.caja("sitio", 340, 130, 250, 78, "Sitio web", ["hotel-soluna-web", "red de distribución (CDN)", "HTML, CSS y JavaScript"], "vercel")
    d.caja("api", 340, 330, 250, 94, "API del hotel", ["hotel-soluna · FastAPI", "Python, región iad1",
                                                       "roles, reservas, pagos, avisos"], "vercel")
    d.caja("sim", 730, 330, 250, 94, "Simulador de servicios", ["hotel-soluna-simulador", "pasarela de pago, Hacienda",
                                                                 "y agencia de viajes (OTA)"], "vercel")
    d.texto(730, 150, "Secretos en variables cifradas de Vercel:", 11, GRIS, True)
    d.texto(730, 168, "contraseña de la base, firma de sesiones,", 11)
    d.texto(730, 184, "llave de servicios, secreto de la OTA y", 11)
    d.texto(730, 200, "clave SMTP. Nunca en el repositorio.", 11)

    d.zona(1060, 80, 600, 540, "Supabase (base de datos como servicio, us-east-1)")
    d.caja("pooler", 1100, 130, 250, 64, "Pooler de conexiones", ["Supavisor · puerto 6543 · TLS"], "supabase")
    d.caja("pg", 1100, 250, 250, 150, "PostgreSQL 17", ["esquemas hotel, simulador y simulacion",
                                                        "usuarios: app_hotel (API),", "app_simulador (simulador),",
                                                        "respaldo (solo lectura)"], "dato", forma="base")
    d.caja("cron", 1410, 250, 220, 78, "pg_cron", ["7 tareas programadas:", "liberar, vencer, mantener..."], "supabase")
    d.caja("net", 1410, 420, 220, 64, "pg_net", ["llamadas HTTP desde la base"], "supabase")
    d.flecha("pooler", "pg", "abajo", "arriba")
    d.flecha("cron", "pg", "izq", "der", db=-36)
    d.texto(1380, 236, "ejecuta funciones", 11, TINTA, ancla="middle")
    d.flecha("cron", "net", "abajo", "arriba", "si hay avisos")

    d.zona(20, 660, 1000, 180, "Servicios externos")
    d.caja("brevo", 340, 720, 250, 76, "Brevo", ["correo transaccional (SaaS)", "SMTP con STARTTLS, puerto 587"], "externo")
    d.caja("github", 730, 712, 250, 92, "GitHub", ["código, revisiones y migraciones;", "cada cambio se despliega en Vercel:",
                                                    "vista previa y, al fusionar, producción"], "externo")

    d.zona(1060, 660, 600, 330, "Equipo del hotel (nodo local de contingencia, bloque 4)")
    d.caja("respaldo", 1100, 720, 250, 78, "Respaldo", ["contenedor con pg_dump", "cada 6 horas, 7 días", "huella SHA-256"], "local")
    d.caja("nodo", 1410, 720, 220, 78, "Nodo de contingencia", ["Docker: API + PostgreSQL", "con la última copia"], "local")
    d.caja("copias", 1100, 860, 250, 70, "Copias validadas", ["pg_restore --list", "antes de aceptarlas"], "dato", forma="base")
    d.flecha("respaldo", "copias", "abajo", "arriba")
    d.flecha("copias", "nodo", "der", "abajo", "restaurar.sh", codos=[(1520, 895)], en=(1435, 895))

    # Comunicaciones
    d.flecha("huesped", "sitio", "der", "izq", "HTTPS", db=-7, en=(285, 162))
    d.flecha("personal", "sitio", "der", "izq", codos=[(275, 289), (275, 190)], db=21)
    d.flecha("sitio", "api", "abajo", "arriba", "/api/*", da=-40, db=-40, en=(425, 270))
    d.flecha("sitio", "sim", "abajo", "arriba", "tarjeta: /pasarela/tokens (no pasa por la API)",
             codos=[(545, 265), (855, 265)], da=80, en=(700, 265))
    d.flecha("api", "sim", "der", "izq", da=-17, db=-17)
    d.texto(660, 349, "cobros y facturas", 11, TINTA, ancla="middle")
    d.flecha("sim", "api", "izq", "der", da=18, db=18)
    d.texto(660, 416, "avisos de la OTA", 11, TINTA, ancla="middle")
    d.flecha("api", "pooler", "abajo", "izq", "conexiones con TLS", codos=[(535, 450), (1040, 450), (1040, 174)],
             da=70, db=12, en=(800, 450))
    d.flecha("sim", "pooler", "der", "izq", codos=[(1025, 377), (1025, 150)], db=-12)
    d.flecha("net", "api", "abajo", "abajo", "POST /api/avisos/enviar", codos=[(1520, 580), (465, 580)], en=(760, 580))
    d.flecha("api", "brevo", "abajo", "arriba", "correos (SMTP)", da=-70, db=-70, en=(395, 690))
    d.flecha("brevo", "buzon", "izq", "der", codos=[(280, 758), (280, 548)])
    d.linea_libre([(855, 712), (855, 626)], etiqueta="despliega", en=(855, 668))
    d.flecha("pg", "respaldo", "abajo", "arriba", "pg_dump del esquema hotel\n(usuario respaldo, TLS)", en=(1225, 640))

    # Leyenda
    ly = 1030
    d.texto(20, ly, "Leyenda", 13, SUAVE, True)
    x = 100
    for tipo, nombre in (("persona", "Personas"), ("vercel", "Vercel"), ("supabase", "Supabase"),
                         ("externo", "Otros proveedores"), ("local", "Equipo del hotel"), ("dato", "Datos")):
        relleno, borde, _ = COLOR[tipo]
        d.svg.append(f'<rect x="{x}" y="{ly - 12}" width="16" height="16" rx="3" fill="{relleno}" stroke="{borde}" stroke-width="2"/>')
        d.texto(x + 24, ly + 1, nombre, 12, TINTA)
        x += 50 + len(nombre) * 7.5
    d.texto(20, ly + 28, "Modelos de servicio (NIST): sitio en PaaS, API y simulador en FaaS, base de datos como servicio, "
                         "correo en SaaS. La API firma sus cobros con la llave de servicios y la OTA, sus avisos con HMAC.", 12)
    d.guardar(SALIDA)


# =====================================================================
# 2. Despliegue en Docker
# =====================================================================
def despliegue_docker():
    """Contenedores del docker-compose.yml en sus dos redes, más los respaldos del bloque 4."""
    d = Diagrama("despliegue-docker", "despliegue en Docker", 1600, 1000)
    d.texto(20, 34, "Despliegue del prototipo en Docker Compose", 20, TINTA, True)
    d.texto(20, 56, "Un solo equipo con Docker: contenedores, redes, puertos publicados, volúmenes y secretos.", 12)

    d.caja("navegador", 40, 230, 200, 60, "Navegador", ["https://localhost"], "persona")
    d.caja("anfitrion", 40, 420, 200, 100, "Equipo anfitrión", ["paneles solo en 127.0.0.1:", "simulador :8090",
                                                                 "mailpit :8025, adminer :8081"], "persona")

    d.zona(290, 80, 1100, 800, "Docker Compose · proyecto hotel-soluna")
    d.zona(320, 120, 1040, 290, "Red backend", "#EEF6F7", "#8CC5CB")
    d.caja("nginx", 350, 214, 230, 92, "nginx", ["HTTPS (certificado local)", "balanceo entre réplicas",
                                                  "límite de intentos, cabeceras"], "contenedor")
    for i in range(3):
        d.caja(f"api{i + 1}", 680, 150 + i * 80, 210, 60, f"api (réplica {i + 1})", ["FastAPI · uvicorn"], "contenedor")
    d.caja("sim", 1010, 145, 250, 70, "simulador", ["pasarela, Hacienda y OTA", "estado en memoria"], "contenedor")
    d.caja("mailpit", 1010, 300, 250, 70, "mailpit", ["captura los correos", "nunca salen del equipo"], "contenedor")
    d.texto(1272, 184, "127.0.0.1:8090", 11, GRIS)
    d.texto(1272, 339, "127.0.0.1:8025", 11, GRIS)

    d.zona(320, 450, 1040, 200, "Red datos (interna: sin salida a Internet ni acceso desde el anfitrión)",
           "#F1F7F3", "#8FC1A4")
    d.caja("adminer", 350, 520, 230, 70, "adminer (opcional)", ["visor web de la base", "127.0.0.1:8081"], "local")
    d.caja("db", 680, 490, 210, 130, "db", ["PostgreSQL 17", "esquema y datos", "de db/init/"], "dato", forma="base")
    d.caja("volumen", 1010, 520, 250, 70, "volumen db_datos", ["los datos sobreviven", "al recrear el contenedor"], "local")

    d.zona(320, 690, 1040, 170, "Bloque 4: respaldos de Supabase y nodo de contingencia", "#F5F2FA", "#B9AED2")
    d.caja("respaldo", 350, 760, 230, 70, "respaldo", ["pg_dump de Supabase", "copia validada"], "local")
    d.caja("copias", 680, 760, 210, 70, "volumen respaldos", ["7 días de copias"], "dato", forma="base")
    d.caja("contingencia", 1010, 760, 250, 70, "API de contingencia", ["base hotel_contingencia", "restaurada de la copia"], "local")
    d.caja("supabase", 1420, 760, 160, 70, "Supabase", ["base en la nube"], "supabase")

    d.flecha("navegador", "nginx", "der", "izq", "HTTPS 443", en=(295, 260))
    for i in (1, 2, 3):
        cy = d.cajas[f"api{i}"][1] + 30
        d.flecha("nginx", f"api{i}", "der", "izq", codos=[] if i == 2 else [(630, 260), (630, cy)])
    d.texto(630, 140, "/api/* en turnos", 11, GRIS, ancla="middle")
    d.flecha("api1", "sim", "der", "izq")
    d.texto(950, 172, "cobros y facturas", 11, TINTA, ancla="middle")
    d.flecha("sim", "api2", "izq", "der", "avisos OTA", codos=[(960, 205), (960, 260)], da=25, en=(960, 232))
    d.flecha("api3", "mailpit", "der", "izq", "SMTP", da=-5, en=(950, 335))
    d.flecha("api3", "db", "abajo", "arriba", "las 3 réplicas · usuario app_hotel", en=(785, 430))
    d.flecha("db", "volumen", "der", "izq")
    d.flecha("adminer", "db", "der", "izq", punteada=True)
    d.flecha("supabase", "respaldo", "arriba", "arriba", "pg_dump con TLS, cada 6 horas",
             codos=[(1500, 732), (465, 732)], en=(1000, 732))
    d.flecha("respaldo", "copias", "der", "izq")
    d.flecha("copias", "contingencia", "der", "izq", "restaurar.sh", en=(950, 795))

    d.texto(20, 920, "Secretos de Docker (archivos en secrets/, montados en /run/secrets): contraseñas de la base "
                     "(administrador, API y respaldo), firma de sesiones, contraseña de demostración,", 12)
    d.texto(20, 938, "llave de servicios y secreto de la OTA. Hacia afuera solo nginx publica puertos (80, que redirige, "
                     "y 443). Línea punteada: herramienta de desarrollo, solo desde el propio equipo.", 12)
    d.guardar(SALIDA)


# =====================================================================
# 3. Ciclo de vida de una reserva
# =====================================================================
def ciclo_reserva():
    """Diagrama de estados de la reserva: quién o qué la lleva de un estado a otro."""
    d = Diagrama("ciclo-reserva", "ciclo de vida de una reserva", 1600, 860)
    d.texto(20, 34, "Ciclo de vida de una reserva", 20, TINTA, True)
    d.texto(20, 56, "Estados (columna estado de la tabla reservas) y qué los cambia. Naranja: una persona; verde "
                    "punteado: una tarea automática de la base.", 12)

    d.caja("inicio_web", 40, 150, 210, 70, "Reserva en línea", ["el cliente reserva en el sitio"], "persona")
    d.caja("inicio_rec", 40, 393, 210, 84, "Reserva en recepción", ["mostrador o teléfono:", "paga al llegar"], "persona")
    d.caja("inicio_ota", 40, 560, 210, 70, "Agencia (OTA)", ["aviso firmado"], "externo")

    d.caja("pendiente", 400, 150, 240, 70, "pendiente_pago", ["plazo de pago: 24 horas"], "estado", "estado")
    d.caja("cancelada", 820, 150, 240, 70, "cancelada", ["habitación libre otra vez"], "final", "estado")
    d.caja("confirmada", 400, 400, 240, 70, "confirmada", ["habitación garantizada"], "estado", "estado")
    d.caja("en_curso", 820, 400, 240, 70, "en_curso", ["huésped alojado"], "estado", "estado")
    d.caja("finalizada", 1240, 400, 240, 70, "finalizada", ["puede dejar una reseña"], "final", "estado")

    p, s = ACTOR["persona"], ACTOR["sistema"]
    d.flecha("inicio_web", "pendiente", "der", "izq")
    d.flecha("inicio_rec", "confirmada", "der", "izq")
    d.flecha("inicio_ota", "confirmada", "der", "abajo", codos=[(520, 595)])
    d.flecha("pendiente", "confirmada", "abajo", "arriba", "pago con tarjeta aprobado o\ncomprobante aceptado",
             color=p, en=(395, 318))
    d.flecha("pendiente", "cancelada", "der", "izq", "cancela el cliente o el personal", color=p, da=-16, db=-16,
             en=(730, 150))
    d.flecha("pendiente", "cancelada", "der", "izq", "vence el plazo de pago\n(vencer_reservas_sin_pago)", color=s,
             da=16, db=16, en=(730, 232), punteada=True)
    d.flecha("confirmada", "cancelada", "arriba", "abajo", "cancela el cliente o el personal\n(reembolso y nota de crédito)",
             color=p, codos=[(570, 270), (900, 270)], da=50, db=-40, en=(735, 291))
    d.flecha("confirmada", "cancelada", "arriba", "der", "garantía vencida sin ingreso\n(liberar_no_presentados)",
             color=s, codos=[(620, 360), (1110, 360), (1110, 185)], da=100, punteada=True, en=(865, 360))
    d.flecha("confirmada", "en_curso", "der", "izq", "check-in\n(recepción)", color=p, en=(730, 410))
    d.flecha("en_curso", "finalizada", "der", "izq", "check-out: cobra el saldo\ny emite la factura final", color=p,
             en=(1150, 410))

    d.caja("n1", 1180, 110, 400, 130, "Correos al huésped", ["cancelación (reembolso y nota de crédito)",
                                                              "reserva sin pagar cancelada",
                                                              "reserva liberada (no se presentó)",
                                                              "confirmación, factura y agradecimiento"], "nota")
    d.caja("n2", 820, 540, 660, 150, "Reglas que aplica la base de datos", [
        "sin traslape: dos reservas activas no comparten habitación y fechas",
        "un comprobante en revisión detiene el plazo de pago; un rechazo lo renueva",
        "un adelanto en caja impide liberar la reserva al vencer la garantía",
        "una estadía en curso o finalizada no se cancela",
        "cada cambio de estado queda en la bitácora"], "nota")
    d.texto(20, 745, "Las tareas automáticas las ejecuta pg_cron cada hora en Supabase; recepción tiene un botón "
                     "equivalente para cada una.", 12)
    d.texto(20, 763, "Cancelada y finalizada son estados finales: no vuelven a cambiar.", 12)
    d.guardar(SALIDA)


# =====================================================================
# 4. Flujo de pago (diagrama de secuencia)
# =====================================================================
def flujo_pago():
    """Diagrama de secuencia: participantes en columnas y mensajes de arriba abajo."""
    participantes = [("Navegador", "cliente", "persona"), ("Pasarela", "simulador", "vercel"), ("API", "Vercel", "vercel"),
                     ("Hacienda", "simulador", "vercel"), ("Base de datos", "Supabase", "supabase"),
                     ("Recepción", "panel del personal", "persona"), ("Correo", "Brevo", "externo")]
    ancho, paso = 1700, 230
    d = Diagrama("flujo-pago", "flujo de pago", ancho, 1290)
    d.texto(20, 34, "Flujo de pago de una reserva en línea", 20, TINTA, True)
    d.texto(20, 56, "A: con tarjeta (la tarjeta nunca llega a la API). B: por SINPE Móvil o transferencia, con el "
                    "comprobante que revisa recepción.", 12)
    xs = {}
    for i, (nombre, detalle, tipo) in enumerate(participantes):
        x = 40 + i * paso
        d.caja(nombre, x, 80, 190, 56, nombre, [detalle], tipo)
        xs[nombre] = x + 95

    y = [150]
    flechas = []
    inicio = len(d.svg)                          # las líneas de vida se insertan aquí, detrás de todo

    def msj(de, a, texto, respuesta=False):
        """Agrega un mensaje (flecha horizontal con su texto) en la siguiente fila; ``respuesta`` lo dibuja punteado."""
        y[0] += 36
        x1, x2 = xs[de], xs[a]
        ajuste = 6 if x2 > x1 else -6
        flechas.append(([(x1 + ajuste, y[0]), (x2 - ajuste, y[0])], respuesta))
        d.texto((x1 + x2) / 2, y[0] - 6, texto, 11, TINTA, ancla="middle", fondo=True)

    def seccion(texto):
        """Banda gris con el título de una parte del flujo."""
        y[0] += 46
        d.rect(20, y[0] - 22, ancho - 40, 30, "#F7F5F0", "#C9C2B3")
        d.texto(32, y[0] - 2, texto, 13, SUAVE, True)

    seccion("A. Pago con tarjeta")
    msj("Navegador", "Pasarela", "número de tarjeta (/pasarela/tokens)")
    msj("Pasarela", "Navegador", "token de un solo uso", True)
    msj("Navegador", "API", "pagar la reserva con el token")
    msj("API", "Base de datos", "bloquea la reserva (FOR UPDATE)")
    msj("API", "Pasarela", "cobro con llave de idempotencia")
    msj("Pasarela", "API", "aprobado: marca y últimos 4 dígitos", True)
    msj("API", "Base de datos", "pago, reserva confirmada y factura (una transacción)")
    msj("API", "Hacienda", "factura electrónica (tipo 01)")
    msj("Hacienda", "API", "aceptada", True)
    msj("API", "Correo", "confirmación con la factura")
    msj("API", "Navegador", "reserva confirmada", True)

    seccion("B. Pago por SINPE Móvil o transferencia")
    msj("Navegador", "API", "comprobante: método, número, monto e imagen")
    msj("API", "Base de datos", "comprobante pendiente (el plazo de pago se detiene)")
    msj("API", "Correo", "acuse al cliente y aviso a recepción")
    msj("Recepción", "API", "aceptar (o rechazar con motivo)")
    msj("API", "Base de datos", "pago, reserva confirmada y factura")
    msj("API", "Hacienda", "factura electrónica (tipo 01)")
    msj("API", "Correo", "confirmación con la factura (o el motivo del rechazo y el nuevo plazo)")

    seccion("Si el cliente cancela una reserva ya pagada")
    msj("Navegador", "API", "cancelar")
    msj("API", "Pasarela", "reembolso (con tarjeta)")
    msj("API", "Base de datos", "reembolso, nota de crédito y reserva cancelada")
    msj("API", "Hacienda", "nota de crédito (tipo 03) que anula la factura")
    msj("API", "Correo", "cancelación, reembolso y nota de crédito")

    fin = y[0] + 24
    resto, d.svg = d.svg[inicio:], d.svg[:inicio]
    for nombre in xs:                           # líneas de vida, detrás de las bandas y los mensajes
        d.linea_libre([(xs[nombre], 136), (xs[nombre], fin)], "#B0B7BF", punteada=True, flecha=False, grosor=1)
    d.svg += resto
    for puntos, respuesta in flechas:
        d.linea_libre(puntos, SUAVE, punteada=respuesta)
    d.texto(20, fin + 40, "Si el pago se hizo por SINPE Móvil o transferencia, la devolución la hace el hotel por el "
                          "mismo medio y queda registrada; no pasa por la pasarela.", 12)
    d.texto(20, fin + 58, "Si nadie paga en 24 horas (y no hay un comprobante en revisión), vencer_reservas_sin_pago "
                          "cancela la reserva, libera la habitación y el huésped recibe un aviso por correo.", 12)
    d.texto(20, fin + 76, "Línea continua: solicitud. Línea punteada: respuesta.", 12)
    d.alto = fin + 120
    d.guardar(SALIDA)


# =====================================================================
# 5. Tareas automáticas
# =====================================================================
def tareas_automaticas():
    """Tareas de pg_cron, la cola de avisos y el envío de correos a través de la API."""
    d = Diagrama("tareas-automaticas", "tareas automáticas", 1640, 920)
    d.texto(20, 34, "Tareas automáticas en Supabase", 20, TINTA, True)
    d.texto(20, 56, "pg_cron ejecuta funciones de la base; lo que necesita correo vuelve a la API con pg_net. Horas de "
                    "Costa Rica (UTC-6).", 12)

    d.zona(20, 80, 1000, 740, "Supabase · PostgreSQL")
    d.caja("cron", 50, 134, 210, 72, "pg_cron", ["programador de tareas", "dentro de la base"], "supabase")
    tareas = [
        ("liberar", "soluna-liberar-no-presentados", "cada hora, minuto 5 · liberar_no_presentados()",
         "cancela las llegadas sin ingreso tras las 5:00 p. m."),
        ("vencer", "soluna-vencer-sin-pago", "cada hora, minuto 35 · vencer_reservas_sin_pago()",
         "cancela las reservas en línea sin pagar en 24 horas"),
        ("avisos", "soluna-enviar-avisos", "cada 15 minutos · solicitar_envio_avisos()",
         "si hay avisos pendientes, llama a la API"),
        ("vigilar", "soluna-vigilar-ocupacion", "cada hora, minuto 47 · mantenimiento(true)",
         "limpia solo si la base supera el 70 % de su cuota"),
        ("limpieza", "soluna-limpieza-diaria", "todos los días, 03:17 · mantenimiento()",
         "retención de bitácora, chat, imágenes y avisos"),
        ("sim", "soluna-simulacion", "cada hora, minuto 20 · registrar_salidas()",
         "salidas y limpieza de los huéspedes simulados"),
        ("reponer", "soluna-reponer-simulacion", "todos los días, 14:20 · simulacion.reponer()",
         "nuevo lote si quedan 4 huéspedes simulados o menos"),
    ]
    for i, (clave, nombre, cuando, que) in enumerate(tareas):
        y = 134 + i * 92
        verde = clave in ("liberar", "vencer", "avisos")
        d.caja(clave, 330, y, 380, 72, nombre, [cuando, que], "supabase" if verde else "externo")
        d.flecha("cron", clave, "der", "izq", codos=[] if i == 0 else [(295, 170), (295, y + 36)])
    d.caja("tabla", 770, 215, 220, 100, "avisos_correo", ["un aviso por reserva y tipo;", "la API marca el resultado"],
           "dato", forma="base")
    d.caja("net", 770, 330, 220, 64, "pg_net", ["POST asíncrono"], "supabase")
    s = ACTOR["sistema"]
    d.flecha("liberar", "tabla", "der", "izq", "dejan el aviso", codos=[(740, 170), (740, 253)], db=-12, color=s,
             en=(740, 205))
    d.flecha("vencer", "tabla", "der", "izq", da=15, db=12, color=s)
    d.flecha("avisos", "net", "der", "izq", db=-8, color=s)

    d.zona(1060, 80, 560, 480, "Vercel y proveedores")
    d.caja("api", 1080, 130, 520, 100, "API · POST /api/avisos/enviar", [
        "toma hasta 15 avisos (FOR UPDATE SKIP LOCKED),", "redacta cada correo y lo envía;",
        "si falla, reintenta en la siguiente pasada (hasta 5 veces)"], "vercel")
    d.caja("brevo", 1080, 300, 220, 70, "Brevo", ["SMTP con TLS"], "externo")
    d.caja("huesped", 1380, 300, 220, 70, "Huésped", ["reserva liberada", "o sin pagar cancelada"], "persona")
    d.caja("boton", 1080, 450, 520, 80, "Botones de recepción", ["Liberar no presentados · Vencer sin pagar:",
                                                                 "ejecutan la misma función y envían de inmediato"], "persona")
    d.flecha("net", "api", "der", "izq", "pide el envío", codos=[(1035, 362), (1035, 200)], db=20, en=(1035, 290))
    d.flecha("api", "tabla", "izq", "arriba", "lee y marca el resultado", codos=[(880, 150)], da=-30,
             punteada=True, en=(955, 150))
    d.flecha("api", "brevo", "abajo", "arriba", da=-150)
    d.flecha("brevo", "huesped", "der", "izq")
    d.flecha("boton", "api", "arriba", "abajo", da=0, db=0)

    d.caja("nota", 1060, 600, 560, 200, "Por qué así", [
        "La base no conoce el servidor de correo ni sus claves: deja el aviso",
        "en la misma transacción que cancela la reserva, y la API lo envía.",
        "La ruta no exige sesión: solo puede enviar, una vez, lo que la base",
        "ya decidió, y responde cuántos avisos procesó, sin datos personales.",
        "Las tareas son idempotentes: si una corrida falla, la siguiente",
        "hace el trabajo pendiente sin repetir lo ya hecho.",
        "En Docker no hay pg_cron: se usan los botones de recepción."], "nota")
    d.texto(20, 860, "Verde: tareas que cambian reservas y avisan al huésped. Gris: mantenimiento de la base y simulación "
                     "del historial.", 12)
    d.guardar(SALIDA)


if __name__ == "__main__":
    SALIDA = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/diagramas")
    SALIDA.mkdir(parents=True, exist_ok=True)
    for generar in (arquitectura_nube, despliegue_docker, ciclo_reserva, flujo_pago, tareas_automaticas):
        generar()
    print("listo")
