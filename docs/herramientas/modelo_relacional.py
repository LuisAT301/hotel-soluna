"""Modelo relacional del Hotel Soluna (tablas, columnas y claves) en SVG y draw.io, con las mismas posiciones.

Uso: python3 docs/herramientas/modelo_relacional.py docs/diagramas
Escribe modelo-relacional.svg y modelo-relacional.drawio; el PNG se obtiene del SVG con un navegador.

Las columnas de TABLAS_COLUMNAS se copiaron del catálogo de PostgreSQL (pg_attribute y pg_constraint) de una
base creada con db/init/, así que tipos, nulos y claves son los reales. Si cambia el esquema, actualícelas:
cada tupla es (columna, tipo, marcas, admite nulos, tabla a la que apunta si es clave foránea).

Las claves foráneas hacia usuarios que solo registran quién hizo algo (creada_por, revisado_por...) no se
dibujan como línea, para no cruzar todo el diagrama: la columna muestra "→ usuarios".
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

FUENTE = "DejaVu Sans, Arial, Helvetica, sans-serif"
AZUL, NARANJA, GRIS = "#2B4C7E", "#A35A00", "#555555"


class Drawio:
    """Celdas de un archivo de draw.io (formas y conexiones)."""

    def __init__(self, nombre, ancho, alto):
        """Diagrama vacío con su nombre y tamaño de página."""
        self.nombre, self.ancho, self.alto = nombre, ancho, alto
        self.celdas = []
        self.n = 0

    def _id(self, prefijo):
        """Identificador correlativo para cada celda."""
        self.n += 1
        return f"{prefijo}{self.n}"

    def vertice(self, valor, estilo, x, y, w, h, padre="1"):
        """Agrega una forma (con ``padre``, dentro de otra, como las filas dentro de su tabla)."""
        id_ = self._id("v")
        self.celdas.append(
            f'<mxCell id="{id_}" value="{escape(valor, {chr(34): "&quot;"})}" style="{estilo}" vertex="1" '
            f'parent="{padre}"><mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'as="geometry"/></mxCell>')
        return id_

    def arista(self, origen, destino, estilo, puntos=()):
        """Agrega una conexión entre dos formas, con sus codos."""
        pts = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in puntos)
        geo = f'<Array as="points">{pts}</Array>' if pts else ""
        # Las conexiones van al principio para que queden debajo de las tablas
        self.celdas.insert(0, f'<mxCell id="{self._id("e")}" style="{estilo}" edge="1" parent="1" source="{origen}" '
                              f'target="{destino}"><mxGeometry relative="1" as="geometry">{geo}</mxGeometry></mxCell>')

    def xml(self):
        """El archivo .drawio completo."""
        return (f'<mxfile host="app.diagrams.net"><diagram name="{escape(self.nombre)}" id="relacional">'
                f'<mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
                f'arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.ancho}" pageHeight="{self.alto}" '
                f'math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.celdas) + "</root></mxGraphModel></diagram></mxfile>\n")


# Columnas de cada tabla: (columna, tipo, marcas, admite nulos, tabla destino de la clave foránea)
TABLAS_COLUMNAS = {
    "avisos_correo": [
        ('id', 'bigint', 'PK', False, ''),
        ('tipo', 'text', 'UQ*', False, ''),
        ('reserva_id', 'bigint', 'FK, UQ*', False, 'reservas'),
        ('creado_en', 'timestamptz', '', False, ''),
        ('enviado_en', 'timestamptz', '', True, ''),
        ('intentos', 'smallint', '', False, ''),
        ('ultimo_error', 'text', '', True, ''),
    ],
    "bitacora": [
        ('id', 'bigint', 'PK', False, ''),
        ('fecha', 'timestamptz', '', False, ''),
        ('usuario_id', 'bigint', 'FK', True, 'usuarios'),
        ('accion', 'text', '', False, ''),
        ('entidad', 'text', '', False, ''),
        ('entidad_id', 'text', '', True, ''),
        ('detalle', 'jsonb', '', False, ''),
    ],
    "cargos": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK', False, 'reservas'),
        ('servicio_id', 'smallint', 'FK', True, 'servicios'),
        ('categoria', 'text', '', False, ''),
        ('descripcion', 'text', '', False, ''),
        ('cantidad', 'smallint', '', False, ''),
        ('precio_unitario', 'numeric(10,2)', '', False, ''),
        ('total', 'numeric(10,2) generada', '', True, ''),
        ('creado_en', 'timestamptz', '', False, ''),
        ('creado_por', 'bigint', 'FK', False, 'usuarios'),
        ('anulado_en', 'timestamptz', '', True, ''),
        ('anulado_por', 'bigint', 'FK', True, 'usuarios'),
        ('motivo_anulacion', 'text', '', True, ''),
    ],
    "comprobantes": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK', False, 'reservas'),
        ('metodo', 'text', '', False, ''),
        ('numero', 'text', '', False, ''),
        ('monto', 'numeric(10,2)', '', False, ''),
        ('archivo', 'bytea', '', True, ''),
        ('tipo_archivo', 'text', '', True, ''),
        ('estado', 'text', '', False, ''),
        ('motivo', 'text', '', True, ''),
        ('enviado_por', 'bigint', 'FK', False, 'usuarios'),
        ('enviado_en', 'timestamptz', '', False, ''),
        ('revisado_por', 'bigint', 'FK', True, 'usuarios'),
        ('revisado_en', 'timestamptz', '', True, ''),
    ],
    "facturas": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK, UQ*', False, 'reservas'),
        ('clave', 'char(50)', 'UQ', False, ''),
        ('consecutivo', 'char(20)', 'UQ', False, ''),
        ('subtotal', 'numeric(10,2)', '', False, ''),
        ('impuesto', 'numeric(10,2)', '', False, ''),
        ('total', 'numeric(10,2)', '', False, ''),
        ('estado', 'text', '', False, ''),
        ('mensaje', 'text', '', True, ''),
        ('emitida_en', 'timestamptz', '', False, ''),
        ('respondida_en', 'timestamptz', '', True, ''),
        ('concepto', 'text', 'UQ*', False, ''),
        ('lineas', 'jsonb', '', True, ''),
        ('referencia_id', 'bigint', 'FK', True, 'facturas'),
    ],
    "habitaciones": [
        ('id', 'bigint', 'PK', False, ''),
        ('numero', 'text', 'UQ', False, ''),
        ('tipo_id', 'smallint', 'FK', False, 'tipos_habitacion'),
        ('piso', 'smallint', '', False, ''),
        ('estado_limpieza', 'text', '', False, ''),
        ('fuera_de_servicio', 'boolean', '', False, ''),
    ],
    "mensajes": [
        ('id', 'bigint', 'PK', False, ''),
        ('solicitud_id', 'bigint', 'FK', False, 'solicitudes'),
        ('autor', 'text', '', False, ''),
        ('usuario_id', 'bigint', 'FK', True, 'usuarios'),
        ('texto', 'text', '', False, ''),
        ('creado_en', 'timestamptz', '', False, ''),
    ],
    "pagos": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK', False, 'reservas'),
        ('tipo', 'text', '', False, ''),
        ('estado', 'text', '', False, ''),
        ('transaccion', 'text', 'UQ', False, ''),
        ('monto', 'numeric(10,2)', '', False, ''),
        ('marca', 'text', '', True, ''),
        ('ultimos4', 'char(4)', '', True, ''),
        ('motivo', 'text', '', True, ''),
        ('creado_en', 'timestamptz', '', False, ''),
    ],
    "pagos_caja": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK', False, 'reservas'),
        ('metodo', 'text', '', False, ''),
        ('monto', 'numeric(10,2)', '', False, ''),
        ('referencia', 'text', '', True, ''),
        ('recibido_por', 'bigint', 'FK', False, 'usuarios'),
        ('creado_en', 'timestamptz', '', False, ''),
    ],
    "resenas": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK, UQ', False, 'reservas'),
        ('usuario_id', 'bigint', 'FK', False, 'usuarios'),
        ('calificacion', 'smallint', '', False, ''),
        ('comentario', 'text', '', False, ''),
        ('creada_en', 'timestamptz', '', False, ''),
    ],
    "reservas": [
        ('id', 'bigint', 'PK', False, ''),
        ('codigo', 'text', 'UQ', False, ''),
        ('habitacion_id', 'bigint', 'FK', False, 'habitaciones'),
        ('cliente_id', 'bigint', 'FK', True, 'usuarios'),
        ('nombre_huesped', 'text', '', False, ''),
        ('correo_huesped', 'text', '', False, ''),
        ('personas', 'smallint', '', False, ''),
        ('fecha_entrada', 'date', '', False, ''),
        ('fecha_salida', 'date', '', False, ''),
        ('canal', 'text', '', False, ''),
        ('estado', 'text', '', False, ''),
        ('total', 'numeric(10,2)', '', False, ''),
        ('creada_por', 'bigint', 'FK', True, 'usuarios'),
        ('creada_en', 'timestamptz', '', False, ''),
        ('actualizada_en', 'timestamptz', '', False, ''),
        ('referencia_externa', 'text', 'UQ', True, ''),
        ('telefono_huesped', 'text', '', True, ''),
    ],
    "servicios": [
        ('id', 'smallint', 'PK', False, ''),
        ('nombre', 'text', 'UQ', False, ''),
        ('categoria', 'text', '', False, ''),
        ('precio', 'numeric(10,2)', '', False, ''),
        ('activo', 'boolean', '', False, ''),
    ],
    "solicitudes": [
        ('id', 'bigint', 'PK', False, ''),
        ('reserva_id', 'bigint', 'FK', False, 'reservas'),
        ('categoria', 'text', '', False, ''),
        ('estado', 'text', '', False, ''),
        ('asignada_a', 'bigint', 'FK', True, 'usuarios'),
        ('simulada', 'boolean', '', False, ''),
        ('creada_en', 'timestamptz', '', False, ''),
        ('actualizada_en', 'timestamptz', '', False, ''),
        ('pendiente_desde', 'timestamptz', '', True, ''),
        ('resuelta_en', 'timestamptz', '', True, ''),
    ],
    "suscriptores": [
        ('id', 'bigint', 'PK', False, ''),
        ('correo', 'text', 'UQ', False, ''),
        ('origen', 'text', '', False, ''),
        ('activo', 'boolean', '', False, ''),
        ('creado_en', 'timestamptz', '', False, ''),
    ],
    "tarifas": [
        ('tipo_id', 'smallint', 'PK, FK', False, 'tipos_habitacion'),
        ('temporada', 'text', 'PK', False, ''),
        ('precio_noche', 'numeric(10,2)', '', False, ''),
    ],
    "tipos_habitacion": [
        ('id', 'smallint', 'PK', False, ''),
        ('nombre', 'text', 'UQ', False, ''),
        ('capacidad', 'smallint', '', False, ''),
        ('descripcion', 'text', '', True, ''),
    ],
    "usuarios": [
        ('id', 'bigint', 'PK', False, ''),
        ('correo', 'text', 'UQ', False, ''),
        ('nombre', 'text', '', False, ''),
        ('hash_contrasena', 'text', '', False, ''),
        ('rol', 'text', '', False, ''),
        ('activo', 'boolean', '', False, ''),
        ('intentos_fallidos', 'smallint', '', False, ''),
        ('bloqueado_hasta', 'timestamptz', '', True, ''),
        ('creado_en', 'timestamptz', '', False, ''),
    ],
}

# Posición (x, y) de cada tabla, en cinco columnas: usuarios y registros | hijas de la reserva (izquierda) |
# reserva y habitaciones | hijas de la reserva (derecha) | catálogo de servicios
POSICIONES = {
    "usuarios": (40, 140), "bitacora": (40, 430), "mensajes": (40, 680), "suscriptores": (40, 910),
    "resenas": (480, 140), "solicitudes": (480, 360), "comprobantes": (480, 670), "avisos_correo": (480, 1050),
    "reservas": (920, 140), "habitaciones": (920, 610), "tipos_habitacion": (920, 840), "tarifas": (920, 1020),
    "pagos": (1360, 140), "facturas": (1360, 450), "cargos": (1360, 850), "pagos_caja": (1360, 1230),
    "servicios": (1800, 850),
}
ANCHO_T, CAB, FILA = 330, 30, 22
CORREDOR = 112          # y del pasillo superior que usa la línea de reservas.cliente_id

# Relaciones dibujadas: (tabla hija, columna FK, tabla padre, columna PK, sale por la derecha, entra por la
# derecha, recorrido). El recorrido es la lista de x (tramos verticales) e y (tramos horizontales) intermedios;
# con un solo valor es el carril vertical que une la fila de la FK con la de la PK. Cada carril tiene su propia x
# para que las líneas no se encimen. Las hijas de más arriba usan el carril más cercano a su propia columna:
# así ninguna línea cruza a otra.
RELACIONES = [
    ("bitacora", "usuario_id", "usuarios", "id", True, True, [395]),
    ("resenas", "usuario_id", "usuarios", "id", False, True, [420]),
    ("mensajes", "solicitud_id", "solicitudes", "id", True, False, [445]),
    ("resenas", "reserva_id", "reservas", "id", True, False, [835]),
    ("solicitudes", "reserva_id", "reservas", "id", True, False, [850]),
    ("comprobantes", "reserva_id", "reservas", "id", True, False, [865]),
    ("avisos_correo", "reserva_id", "reservas", "id", True, False, [880]),
    ("reservas", "cliente_id", "usuarios", "id", False, True, ["x905", f"y{CORREDOR}", "x383"]),
    ("reservas", "habitacion_id", "habitaciones", "id", True, True, [1265]),
    ("habitaciones", "tipo_id", "tipos_habitacion", "id", True, True, [1280]),
    ("tarifas", "tipo_id", "tipos_habitacion", "id", True, True, [1295]),
    ("pagos", "reserva_id", "reservas", "id", False, True, [1350]),
    ("facturas", "reserva_id", "reservas", "id", False, True, [1335]),
    ("cargos", "reserva_id", "reservas", "id", False, True, [1320]),
    ("pagos_caja", "reserva_id", "reservas", "id", False, True, [1305]),
    ("facturas", "referencia_id", "facturas", "id", True, True, [1720]),
    ("cargos", "servicio_id", "servicios", "id", True, False, [1745]),
]
# Cardinalidad en cada extremo: (marca junto a la hija, marca junto al padre)
CARDINALIDAD = {
    ("resenas", "reserva_id"): ("ceroUno", "unoObligatorio"),
    ("facturas", "referencia_id"): ("ceroUno", "ceroUno"),
    ("reservas", "cliente_id"): ("ceroMuchos", "ceroUno"),
    ("bitacora", "usuario_id"): ("ceroMuchos", "ceroUno"),
    ("cargos", "servicio_id"): ("ceroMuchos", "ceroUno"),
}
DRAWIO_MARCA = {"ceroMuchos": "ERzeroToMany", "unoObligatorio": "ERmandOne", "ceroUno": "ERzeroToOne"}
DIBUJADAS = {(h, c) for h, c, *_r in RELACIONES}


def fila_y(tabla, columna):
    """y del centro de la fila de esa columna."""
    x, y = POSICIONES[tabla]
    i = [c[0] for c in TABLAS_COLUMNAS[tabla]].index(columna)
    return y + CAB + i * FILA + FILA / 2


def ruta(hija, fk, padre, pk, sale_der, entra_der, recorrido):
    """Puntos de la línea ortogonal entre la fila de la FK y la de la PK."""
    xh, _ = POSICIONES[hija]
    xp, _ = POSICIONES[padre]
    x1, y1 = xh + (ANCHO_T if sale_der else 0), fila_y(hija, fk)
    x2, y2 = xp + (ANCHO_T if entra_der else 0), fila_y(padre, pk)
    puntos = [(x1, y1)]
    if len(recorrido) == 1:
        puntos += [(recorrido[0], y1), (recorrido[0], y2)]
    else:
        x, y = x1, y1
        for paso in recorrido:
            if paso[0] == "x":
                x = float(paso[1:])
            else:
                y = float(paso[1:])
            puntos.append((x, y))
        puntos.append((x, y2))
    puntos.append((x2, y2))
    return puntos


def marca_svg(tipo, px, py, dx):
    """Símbolo de pata de gallo en (px, py); dx = +1 si la línea sale hacia la derecha."""
    s = []

    def linea(x1, y1, x2, y2):
        """Trazo del símbolo (las patas de gallo y las barras de \"uno\")."""
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{GRIS}" stroke-width="1.4"/>')

    def circulo(cx):
        """Círculo de \"cero\" (participación opcional) a la altura de la línea."""
        s.append(f'<circle cx="{cx}" cy="{py}" r="4.5" fill="white" stroke="{GRIS}" stroke-width="1.4"/>')
    if tipo == "ceroMuchos":
        linea(px, py - 7, px + 13 * dx, py)
        linea(px, py + 7, px + 13 * dx, py)
        linea(px, py, px + 13 * dx, py)
        circulo(px + 21 * dx)
    elif tipo == "unoObligatorio":
        linea(px + 7 * dx, py - 7, px + 7 * dx, py + 7)
        linea(px + 13 * dx, py - 7, px + 13 * dx, py + 7)
    elif tipo == "ceroUno":
        linea(px + 7 * dx, py - 7, px + 7 * dx, py + 7)
        circulo(px + 17 * dx)
    return "".join(s)


def generar(salida):
    """Dibuja las tablas, sus columnas y las relaciones, y escribe el SVG y el draw.io."""
    alto_total = max(y + CAB + len(TABLAS_COLUMNAS[t]) * FILA for t, (x, y) in POSICIONES.items())
    ny = alto_total + 50                                  # inicio de las notas
    W, H = 2180, ny + 260
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'font-family="{FUENTE}">', f'<rect width="{W}" height="{H}" fill="white"/>',
           f'<text x="40" y="44" font-size="22" font-weight="bold" fill="{AZUL}">Hotel Soluna: modelo '
           f'relacional</text>',
           f'<text x="40" y="70" font-size="13" fill="{GRIS}">Las 17 tablas de PostgreSQL 17 (en Supabase, esquema '
           f'"hotel"; en Docker, "public"), con todas sus columnas. Notación de pata de gallo.</text>']
    d = Drawio("Modelo relacional", W, H)
    d.vertice("Hotel Soluna: modelo relacional", f"text;html=1;fontSize=22;fontStyle=1;fontColor={AZUL};"
              "align=left;verticalAlign=middle;", 40, 25, 600, 30)
    d.vertice('Las 17 tablas de PostgreSQL 17 (en Supabase, esquema "hotel"; en Docker, "public"), con todas sus '
              "columnas. Notación de pata de gallo.", "text;html=1;fontSize=13;fontColor=#555555;align=left;",
              40, 56, 1100, 24)

    # Relaciones primero, para que las tablas queden encima
    for hija, fk, padre, pk, sale_der, entra_der, recorrido in RELACIONES:
        puntos = ruta(hija, fk, padre, pk, sale_der, entra_der, recorrido)
        svg.append('<polyline points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in puntos)
                   + f'" fill="none" stroke="{GRIS}" stroke-width="1.4"/>')
        m_hija, m_padre = CARDINALIDAD.get((hija, fk), ("ceroMuchos", "unoObligatorio"))
        (x1, y1), (x2, y2) = puntos[0], puntos[-1]
        svg.append(marca_svg(m_hija, x1, y1, 1 if sale_der else -1))
        svg.append(marca_svg(m_padre, x2, y2, 1 if entra_der else -1))

    ids_fila = {}
    for nombre, (x, y) in POSICIONES.items():
        cols = TABLAS_COLUMNAS[nombre]
        alto = CAB + len(cols) * FILA
        svg.append(f'<rect x="{x}" y="{y}" width="{ANCHO_T}" height="{alto}" fill="white" stroke="{AZUL}" '
                   f'stroke-width="1.5" rx="3"/>')
        svg.append(f'<rect x="{x}" y="{y}" width="{ANCHO_T}" height="{CAB}" fill="{AZUL}" rx="3"/>')
        svg.append(f'<text x="{x + ANCHO_T / 2}" y="{y + 20}" font-size="14" font-weight="bold" fill="white" '
                   f'text-anchor="middle">{nombre}</text>')
        cont = d.vertice(nombre, f"swimlane;html=1;fontStyle=1;fontSize=14;startSize={CAB};horizontal=1;"
                         f"fillColor={AZUL};fontColor=#FFFFFF;strokeColor={AZUL};swimlaneFillColor=#FFFFFF;"
                         "collapsible=0;childLayout=;rounded=0;", x, y, ANCHO_T, alto)
        for i, (col, tipo, marcas, nulo, destino) in enumerate(cols):
            fy = y + CAB + i * FILA
            es_pk = "PK" in marcas
            if es_pk:
                svg.append(f'<rect x="{x + 1}" y="{fy}" width="{ANCHO_T - 2}" height="{FILA}" fill="#FFF7D6"/>')
            if i:
                svg.append(f'<line x1="{x}" y1="{fy}" x2="{x + ANCHO_T}" y2="{fy}" stroke="#E3E7EE"/>')
            color = AZUL if "FK" in marcas else "#222"
            svg.append(f'<text x="{x + 8}" y="{fy + 15}" font-size="10" font-weight="bold" fill="{NARANJA}">'
                       f'{marcas}</text>')
            # Las FK hacia usuarios que no se dibujan (auditoría) llevan el nombre de la tabla destino
            referencia = destino if destino and (nombre, col) not in DIBUJADAS else ""
            svg.append(f'<text x="{x + 62}" y="{fy + 15}" font-size="12.5" font-weight='
                       f'"{"bold" if es_pk else "normal"}" fill="{color}">{col}'
                       + (f'<tspan fill="#8A94A3" font-size="11"> → {referencia}</tspan>' if referencia else "")
                       + "</text>")
            svg.append(f'<text x="{x + ANCHO_T - 8}" y="{fy + 15}" font-size="11.5" fill="{GRIS}" '
                       f'text-anchor="end">{tipo}'
                       + (' <tspan fill="#9AA3B0" font-style="italic">NULL</tspan>' if nulo else "") + "</text>")
            etiqueta = (f'<font color="#A35A00" style="font-size:10px"><b>{marcas}</b></font>'
                        f'{"&nbsp;" * (2 if marcas else 0)}'
                        + (f"<b>{col}</b>" if es_pk else (f'<font color="#2B4C7E">{col}</font>' if "FK" in marcas
                                                          else col))
                        + (f' <font color="#8A94A3">→ {referencia}</font>' if referencia else ""))
            fondo = "#FFF7D6" if es_pk else "none"
            fid = d.vertice(etiqueta, f"text;html=1;align=left;verticalAlign=middle;spacingLeft=8;fontSize=12;"
                            f"fillColor={fondo};strokeColor=none;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;"
                            f"rotatable=0;", 0, CAB + i * FILA, ANCHO_T, FILA, padre=cont)
            d.vertice(tipo + (" NULL" if nulo else ""), "text;html=1;align=right;verticalAlign=middle;"
                      "spacingRight=8;fontSize=11;fontColor=#555555;fillColor=none;strokeColor=none;connectable=0;"
                      "rotatable=0;", ANCHO_T - 160, CAB + i * FILA, 160, FILA, padre=cont)
            ids_fila[(nombre, col)] = fid

    for hija, fk, padre, pk, sale_der, entra_der, recorrido in RELACIONES:
        puntos = ruta(hija, fk, padre, pk, sale_der, entra_der, recorrido)
        m_hija, m_padre = CARDINALIDAD.get((hija, fk), ("ceroMuchos", "unoObligatorio"))
        d.arista(ids_fila[(hija, fk)], ids_fila[(padre, pk)],
                 f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeColor=#555555;"
                 f"startArrow={DRAWIO_MARCA[m_hija]};endArrow={DRAWIO_MARCA[m_padre]};startFill=0;endFill=0;"
                 f"startSize=12;endSize=12;exitX={int(sale_der)};exitY=0.5;exitDx=0;exitDy=0;"
                 f"entryX={int(entra_der)};entryY=0.5;entryDx=0;entryDy=0;", puntos=puntos[1:-1])

    # Notas y leyenda
    notas = [
        ("Restricciones destacadas", True),
        ("reservas.sin_traslape: EXCLUDE USING gist (habitacion_id WITH =, daterange(fecha_entrada, fecha_salida)", False),
        ("  WITH &&) WHERE estado <> 'cancelada'. Impide la sobreventa aunque dos réplicas reserven a la vez.", False),
        ("Una sola solicitud abierta y un solo comprobante pendiente por reserva (índices únicos parciales).", False),
        ("Facturas: una de cada concepto por reserva (hospedaje, cuenta_final, nota_credito); referencia_id solo en", False),
        ("  las notas de crédito, y una factura se anula una sola vez. consecutivo sale de su propia secuencia.", False),
        ("Nada se borra: la API no tiene permiso DELETE; un cargo se anula con motivo y una reserva se cancela.", False),
        ("cargos.total es una columna generada (cantidad × precio_unitario); bitacora.entidad + entidad_id es una", False),
        ("  referencia genérica, sin clave foránea.", False),
    ]
    svg.append(f'<rect x="40" y="{ny}" width="1080" height="{len(notas) * 19 + 18}" fill="#F7F9FC" '
               f'stroke="#C9D3E3" rx="4"/>')
    for i, (t, neg) in enumerate(notas):
        svg.append(f'<text x="56" y="{ny + 24 + i * 19}" font-size="12.5" font-weight="{"bold" if neg else "normal"}"'
                   f' fill="#222" xml:space="preserve">{escape(t)}</text>')
    d.vertice("<br>".join(("<b>" + escape(t) + "</b>") if neg else escape(t).replace("  ", "&nbsp;&nbsp;")
                          for t, neg in notas),
              "rounded=1;arcSize=3;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=10;"
              "spacingTop=6;fontSize=12;fillColor=#F7F9FC;strokeColor=#C9D3E3;", 40, ny, 1080, len(notas) * 19 + 18)

    lx, ly = 1180, ny + 20
    svg.append(f'<text x="{lx}" y="{ly}" font-size="12.5" font-weight="bold" fill="#222">Leyenda</text>')
    leyenda = [("ceroMuchos", "cero o muchos"), ("ceroUno", "cero o uno"), ("unoObligatorio", "exactamente uno")]
    for i, (m, t) in enumerate(leyenda):
        x = lx + i * 150
        svg.append(f'<line x1="{x}" y1="{ly + 22}" x2="{x + 34}" y2="{ly + 22}" stroke="{GRIS}" stroke-width="1.4"/>'
                   + marca_svg(m, x, ly + 22, 1)
                   + f'<text x="{x + 42}" y="{ly + 26}" font-size="11.5" fill="#222">{t}</text>')
    textos = [
        f'<tspan fill="{NARANJA}" font-weight="bold">PK</tspan> clave primaria   '
        f'<tspan fill="{NARANJA}" font-weight="bold">FK</tspan> clave foránea   '
        f'<tspan fill="{NARANJA}" font-weight="bold">UQ</tspan> única   '
        f'<tspan fill="{NARANJA}" font-weight="bold">UQ*</tspan> única en combinación con otra columna',
        '<tspan fill="#9AA3B0" font-style="italic">NULL</tspan> admite nulos.   Fila amarilla: clave primaria.',
        '<tspan fill="#8A94A3">→ usuarios</tspan>: clave foránea de auditoría (quién creó, revisó o anuló); '
        'no se dibuja su línea',
        "para no cruzar el diagrama.",
    ]
    for i, t in enumerate(textos):
        svg.append(f'<text x="{lx}" y="{ly + 56 + i * 19}" font-size="11.5" fill="#222">{t}</text>')
    d.vertice("<b>Leyenda</b><br>Pata de gallo: cero o muchos; círculo y barra: cero o uno; dos barras: exactamente "
              "uno.<br><b>PK</b> clave primaria, <b>FK</b> clave foránea, <b>UQ</b> única, <b>UQ*</b> única en "
              "combinación, <i>NULL</i> admite nulos.<br>→ usuarios: clave foránea de auditoría, sin línea.",
              "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=11;", lx, ly - 14, 900, 120)

    svg.append("</svg>\n")
    (salida / "modelo-relacional.svg").write_text("".join(svg), encoding="utf-8")
    (salida / "modelo-relacional.drawio").write_text(d.xml(), encoding="utf-8")


if __name__ == "__main__":
    carpeta = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/diagramas")
    carpeta.mkdir(parents=True, exist_ok=True)
    generar(carpeta)
