"""Paquete de iconos animados del Hotel Soluna (SVG de 64 x 64 con animaciones SMIL).

Cada icono es un SVG independiente: se incrusta en draw.io como imagen (data URI) y en el SVG del diagrama
como <image>. Las animaciones usan SMIL (<animate>, <animateTransform>), que los navegadores reproducen
incluso dentro de una etiqueta <img>, así que se mueven en draw.io, en el navegador y en GitHub. No llevan
scripts ni recursos externos.

Uso: ICONOS["router"] devuelve el texto SVG; svg_base64("router") lo devuelve codificado para draw.io.
"""
import base64

AZUL, AZUL_OSC, CELESTE = "#1F6FB2", "#1E3A5F", "#8ECAE6"
VERDE, VERDE_LED, TEAL = "#1E7F5C", "#3DDC84", "#0E7C86"
NARANJA, MORADO, ROJO, GRIS, AMARILLO = "#D9730D", "#5C4D7D", "#C0392B", "#5F6B76", "#FFD166"


def parpadeo(retraso=0.0, duracion=1.2, minimo=0.25):
    """Animación de opacidad que hace parpadear un LED; el retraso desfasa varios LED entre sí."""
    return (f'<animate attributeName="opacity" values="1;{minimo};1" dur="{duracion}s" begin="{retraso}s" '
            f'repeatCount="indefinite"/>')


def leds(xs, y, color=VERDE_LED, r=2.2, paso=0.25):
    """Fila de LED que parpadean en secuencia."""
    return "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}">{parpadeo(i * paso)}</circle>'
                   for i, x in enumerate(xs))


def svg(contenido):
    """Envuelve el contenido en un SVG de 64 x 64."""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">{contenido}</svg>'


ICONOS = {
    # --- personas y equipos finales
    "telefono": svg(
        f'<rect x="19" y="5" width="26" height="54" rx="6" fill="{AZUL_OSC}"/>'
        f'<rect x="22" y="11" width="20" height="38" rx="2" fill="{CELESTE}">'
        f'<animate attributeName="fill" values="{CELESTE};#BDE0F0;{CELESTE}" dur="2.4s" repeatCount="indefinite"/></rect>'
        f'<rect x="25" y="16" width="14" height="3" rx="1.5" fill="white"/>'
        f'<rect x="25" y="22" width="10" height="3" rx="1.5" fill="white" opacity=".8"/>'
        f'<circle cx="32" cy="54" r="2" fill="white"/>'
        f'<circle cx="39" cy="15" r="3" fill="{NARANJA}">{parpadeo(0, 1.4, 0.1)}</circle>'),
    "laptop": svg(
        f'<rect x="11" y="12" width="42" height="29" rx="3" fill="{AZUL_OSC}"/>'
        f'<rect x="14" y="15" width="36" height="23" rx="1" fill="{CELESTE}"/>'
        + "".join(f'<rect x="17" y="{19 + i * 5}" width="{w}" height="2.5" rx="1" fill="white">{parpadeo(i * .3, 1.8, .3)}'
                  f'</rect>' for i, w in enumerate((22, 28, 16)))
        + f'<path d="M5 43 H59 L55 50 H9 Z" fill="{GRIS}"/><rect x="27" y="44" width="10" height="2" rx="1" fill="#C9D1D9"/>'),
    "pc": svg(
        f'<rect x="8" y="9" width="48" height="33" rx="3" fill="{AZUL_OSC}"/>'
        f'<rect x="11" y="12" width="42" height="27" rx="1" fill="{CELESTE}"/>'
        + "".join(f'<rect x="15" y="{16 + i * 6}" width="{w}" height="3" rx="1.5" fill="white">'
                  f'{parpadeo(i * .4, 2, .35)}</rect>' for i, w in enumerate((26, 32, 18)))
        + f'<rect x="28" y="42" width="8" height="8" fill="{GRIS}"/><rect x="18" y="50" width="28" height="4" rx="2" fill="{GRIS}"/>'),
    "tablet": svg(
        f'<rect x="12" y="8" width="40" height="50" rx="5" fill="{AZUL_OSC}"/>'
        f'<rect x="16" y="13" width="32" height="38" rx="2" fill="{CELESTE}"/>'
        f'<rect x="20" y="18" width="24" height="4" rx="2" fill="white"/>'
        f'<rect x="20" y="26" width="8" height="8" rx="1.5" fill="{VERDE}">{parpadeo(0, 1.6, .4)}</rect>'
        f'<rect x="31" y="26" width="13" height="3" rx="1.5" fill="white"/>'
        f'<rect x="31" y="31" width="9" height="3" rx="1.5" fill="white" opacity=".8"/>'
        f'<circle cx="32" cy="55" r="1.6" fill="white"/>'),
    "edificio": svg(
        f'<rect x="14" y="10" width="36" height="48" rx="2" fill="{MORADO}"/>'
        f'<rect x="10" y="56" width="44" height="4" rx="1" fill="{GRIS}"/>'
        + "".join(f'<rect x="{19 + c * 10}" y="{15 + f * 9}" width="6" height="5" rx="1" fill="{AMARILLO}">'
                  f'{parpadeo((c * 4 + f) * .37 % 2.2, 2.6, .35)}</rect>' for f in range(4) for c in range(3))
        + '<rect x="28" y="49" width="8" height="9" fill="#3B2F55"/>'),
    # --- Internet y nube
    "internet": svg(
        '<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -2;0 0" dur="3s" '
        'repeatCount="indefinite"/>'
        '<path d="M18 46 a11 11 0 0 1 1-22 a14 14 0 0 1 26-3 a10 10 0 0 1 3 20 z" fill="#5DADE2"/>'
        '<circle cx="32" cy="34" r="9" fill="none" stroke="white" stroke-width="2"/>'
        '<ellipse cx="32" cy="34" rx="4" ry="9" fill="none" stroke="white" stroke-width="1.6">'
        '<animate attributeName="rx" values="4;8;4" dur="2.4s" repeatCount="indefinite"/></ellipse>'
        '<line x1="23" y1="34" x2="41" y2="34" stroke="white" stroke-width="1.6"/></g>'),
    "cdn": svg(
        f'<circle cx="32" cy="32" r="22" fill="{TEAL}"/>'
        '<ellipse cx="32" cy="32" rx="9" ry="22" fill="none" stroke="white" stroke-width="2">'
        '<animate attributeName="rx" values="9;20;2;9" dur="4s" repeatCount="indefinite"/></ellipse>'
        '<line x1="10" y1="32" x2="54" y2="32" stroke="white" stroke-width="2"/>'
        '<path d="M14 21 H50 M14 43 H50" stroke="white" stroke-width="1.5" opacity=".7"/>'
        + "".join(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{AMARILLO}">{parpadeo(i * .4, 1.6, .3)}</circle>'
                  for i, (x, y) in enumerate(((16, 16), (50, 18), (48, 50), (14, 46))))),
    "funcion": svg(
        f'<circle cx="32" cy="32" r="24" fill="none" stroke="{TEAL}" stroke-width="2">'
        '<animate attributeName="r" values="20;30" dur="1.8s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values=".9;0" dur="1.8s" repeatCount="indefinite"/></circle>'
        f'<path d="M32 7 L54 19.5 V44.5 L32 57 L10 44.5 V19.5 Z" fill="{AZUL_OSC}"/>'
        '<text x="32" y="42" font-family="DejaVu Sans, Arial, sans-serif" font-size="28" font-weight="bold" '
        'fill="white" text-anchor="middle">λ</text>'),
    "pooler": svg(
        f'<path d="M10 12 H54 L38 32 V50 L26 56 V32 Z" fill="{VERDE}"/>'
        + "".join(f'<circle cx="{x}" cy="6" r="2.6" fill="{VERDE_LED}">'
                  f'<animate attributeName="cy" values="4;20" dur="1.2s" begin="{i * .4}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values="1;0" dur="1.2s" begin="{i * .4}s" repeatCount="indefinite"/>'
                  f'</circle>' for i, x in enumerate((22, 32, 42)))),
    "base": svg(
        f'<path d="M12 14 V50 A20 7 0 0 0 52 50 V14" fill="{VERDE}"/>'
        f'<ellipse cx="32" cy="14" rx="20" ry="7" fill="#2FA37A"/>'
        + "".join(f'<path d="M12 {y} A20 7 0 0 0 52 {y}" fill="none" stroke="white" stroke-width="1.6" opacity=".7">'
                  f'{parpadeo(i * .5, 1.5, .2)}</path>' for i, y in enumerate((26, 38)))
        + "".join(f'<circle cx="44" cy="{y}" r="2" fill="{VERDE_LED}">{parpadeo(i * .3, 1, .2)}</circle>'
                  for i, y in enumerate((31, 43, 54)))),
    "reloj": svg(
        f'<circle cx="32" cy="32" r="23" fill="white" stroke="{MORADO}" stroke-width="5"/>'
        + "".join(f'<line x1="32" y1="12" x2="32" y2="16" stroke="{MORADO}" stroke-width="2.5" '
                  f'transform="rotate({a} 32 32)"/>' for a in range(0, 360, 30))
        + f'<line x1="32" y1="32" x2="32" y2="19" stroke="{AZUL_OSC}" stroke-width="3" stroke-linecap="round">'
        '<animateTransform attributeName="transform" type="rotate" from="0 32 32" to="360 32 32" dur="4s" '
        'repeatCount="indefinite"/></line>'
        f'<line x1="32" y1="32" x2="41" y2="32" stroke="{NARANJA}" stroke-width="3" stroke-linecap="round">'
        '<animateTransform attributeName="transform" type="rotate" from="0 32 32" to="360 32 32" dur="48s" '
        'repeatCount="indefinite"/></line><circle cx="32" cy="32" r="3" fill="#222"/>'),
    "envio": svg(
        '<g><animateTransform attributeName="transform" type="translate" values="0 0;4 -4;0 0" dur="1.6s" '
        'repeatCount="indefinite"/>'
        f'<path d="M8 32 L56 10 L44 54 L32 38 Z" fill="{NARANJA}"/><path d="M32 38 L56 10 L28 50 Z" fill="#B35C08"/></g>'
        + "".join(f'<line x1="{4 + i * 3}" y1="{44 + i * 5}" x2="{14 + i * 3}" y2="{40 + i * 5}" stroke="{NARANJA}" '
                  f'stroke-width="2" stroke-linecap="round">{parpadeo(i * .25, 1, .1)}</line>' for i in range(3))),
    "correo": svg(
        f'<rect x="7" y="16" width="50" height="34" rx="4" fill="{NARANJA}"/>'
        '<rect x="15" y="20" width="34" height="22" rx="2" fill="white">'
        '<animate attributeName="y" values="20;8;20" dur="2.4s" repeatCount="indefinite"/></rect>'
        f'<path d="M7 20 L32 38 L57 20 V50 H7 Z" fill="{NARANJA}"/>'
        '<path d="M7 50 L26 34 M57 50 L38 34" stroke="#B35C08" stroke-width="2"/>'),
    "git": svg(
        f'<rect x="6" y="6" width="52" height="52" rx="12" fill="#24292F"/>'
        '<path d="M22 16 V48 M22 26 C22 34 42 30 42 40" fill="none" stroke="white" stroke-width="3"/>'
        '<circle cx="22" cy="16" r="5" fill="white"/><circle cx="22" cy="48" r="5" fill="white"/>'
        f'<circle cx="42" cy="44" r="5" fill="{VERDE_LED}">{parpadeo(0, 1.4, .3)}</circle>'),
    # --- red del hotel
    "router": svg(
        f'<line x1="18" y1="30" x2="14" y2="10" stroke="{GRIS}" stroke-width="3"/>'
        f'<line x1="46" y1="30" x2="50" y2="10" stroke="{GRIS}" stroke-width="3"/>'
        + "".join(f'<path d="M{50 - r} {10 - r} A{r} {r} 0 0 1 {50 + r} {10 - r}" fill="none" stroke="{AZUL}" '
                  f'stroke-width="2" opacity="0">'
                  f'<animate attributeName="opacity" values="0;1;0" dur="1.8s" begin="{i * .3}s" repeatCount="indefinite"/>'
                  f'</path>' for i, r in enumerate((3, 6)))
        + f'<rect x="5" y="28" width="54" height="22" rx="6" fill="{AZUL_OSC}"/>'
        + leds((14, 22, 30, 38), 39) + f'<rect x="45" y="36" width="9" height="6" rx="1" fill="{CELESTE}"/>'),
    "firewall": svg(
        f'<path d="M32 5 L54 13 V31 C54 45 44 54 32 59 C20 54 10 45 10 31 V13 Z" fill="{ROJO}"/>'
        + "".join(f'<line x1="14" y1="{y}" x2="50" y2="{y}" stroke="#E8A49C" stroke-width="1.5"/>' for y in (22, 32, 42))
        + "".join(f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y0 + 10}" stroke="#E8A49C" stroke-width="1.5"/>'
                  for x, y0 in ((24, 12), (40, 12), (32, 22), (22, 32), (42, 32), (32, 42)))
        + f'<path d="M32 5 L54 13 V31 C54 45 44 54 32 59 C20 54 10 45 10 31 V13 Z" fill="none" stroke="{AMARILLO}" '
        'stroke-width="2.5"><animate attributeName="opacity" values="0;.9;0" dur="2.2s" repeatCount="indefinite"/></path>'),
    "switch_l3": svg(
        f'<rect x="4" y="34" width="56" height="16" rx="3" fill="#0A5A61"/>'
        f'<rect x="4" y="16" width="56" height="18" rx="3" fill="{TEAL}"/>'
        '<path d="M14 25 H24 M20 21 L24 25 L20 29 M50 25 H40 M44 21 L40 25 L44 29" stroke="white" stroke-width="2" '
        'fill="none"/>' + leds((30, 35), 25, AMARILLO, 1.8, .3) + leds((10, 17, 24, 31, 38, 45, 52), 42, r=1.8, paso=.15)),
    "switch": svg(
        f'<rect x="3" y="22" width="58" height="22" rx="3" fill="{TEAL}"/>'
        + "".join(f'<rect x="{7 + i * 7}" y="33" width="5" height="6" rx="1" fill="#073B40"/>' for i in range(8))
        + leds([9.5 + i * 7 for i in range(8)], 28, r=1.6, paso=.14)),
    "central": svg(
        f'<rect x="8" y="12" width="48" height="40" rx="5" fill="{MORADO}"/>'
        '<path d="M20 26 C20 20 44 20 44 26 L40 30 L36 27 H28 L24 30 Z" fill="white"/>'
        '<rect x="22" y="33" width="20" height="10" rx="2" fill="white" opacity=".9"/>'
        + leds((15, 49), 18, AMARILLO, 2, .5) + leds((26, 32, 38), 47, r=1.6, paso=.2)),
    "servidor": svg(
        "".join(f'<rect x="12" y="{7 + i * 17}" width="40" height="14" rx="2" fill="{AZUL_OSC}"/>'
                f'<line x1="17" y1="{14 + i * 17}" x2="34" y2="{14 + i * 17}" stroke="{GRIS}" stroke-width="2"/>'
                f'<circle cx="42" cy="{14 + i * 17}" r="2" fill="{VERDE_LED}">{parpadeo(i * .3, .9, .2)}</circle>'
                f'<circle cx="47" cy="{14 + i * 17}" r="2" fill="{AMARILLO}">{parpadeo(.5 + i * .2, 1.3, .2)}</circle>'
                for i in range(3))),
    "contenedor": svg(
        "".join(f'<rect x="{x}" y="{y}" width="17" height="13" rx="1.5" fill="{c}"/>'
                f'<path d="M{x + 4} {y + 3} V{y + 10} M{x + 8.5} {y + 3} V{y + 10} M{x + 13} {y + 3} V{y + 10}" '
                f'stroke="white" stroke-width="1.2" opacity=".7"/>'
                for x, y, c in ((6, 34, AZUL), (24, 34, AZUL), (42, 34, AZUL), (15, 20, TEAL), (33, 20, TEAL)))
        + f'<rect x="24" y="6" width="17" height="13" rx="1.5" fill="{NARANJA}">'
        '<animate attributeName="y" values="2;6;6;2" dur="2.4s" repeatCount="indefinite"/></rect>'
        f'<rect x="4" y="48" width="56" height="8" rx="3" fill="{AZUL_OSC}"/>' + leds((50,), 52, r=1.8)),
    "caja": svg(
        f'<rect x="20" y="4" width="18" height="16" fill="white" stroke="#C9D1D9">'
        '<animate attributeName="y" values="14;4;4;14" dur="3s" repeatCount="indefinite"/></rect>'
        f'<rect x="10" y="16" width="44" height="22" rx="3" fill="{GRIS}"/>'
        '<rect x="14" y="20" width="22" height="10" rx="1" fill="#0B2B26"/>'
        f'<text x="25" y="28.5" font-family="DejaVu Sans, Arial" font-size="9" fill="{VERDE_LED}" text-anchor="middle">'
        '$<animate attributeName="opacity" values="1;.3;1" dur="1.2s" repeatCount="indefinite"/></text>'
        + "".join(f'<rect x="{40 + (i % 2) * 6}" y="{20 + (i // 2) * 5}" width="4" height="3" rx=".6" fill="white"/>'
                  for i in range(6))
        + f'<path d="M6 40 H58 V56 H6 Z" fill="#46505A"/><rect x="24" y="46" width="16" height="3" rx="1.5" fill="{GRIS}"/>'),
    "ap": svg(
        "".join(f'<path d="M{32 - r} {30 - r * .2} A{r} {r} 0 0 1 {32 + r} {30 - r * .2}" fill="none" stroke="{AZUL}" '
                f'stroke-width="3" stroke-linecap="round" opacity="0">'
                f'<animate attributeName="opacity" values="0;1;0" dur="1.8s" begin="{i * .3}s" repeatCount="indefinite"/>'
                f'</path>' for i, r in enumerate((7, 14, 21)))
        + '<ellipse cx="32" cy="46" rx="24" ry="9" fill="#E9EEF3" stroke="#9AA5B1" stroke-width="2"/>'
        f'<circle cx="32" cy="46" r="3" fill="{VERDE_LED}">{parpadeo(0, 1, .3)}</circle>'),
    "telefono_ip": svg(
        f'<path d="M8 30 L14 54 H50 L56 30 Z" fill="{AZUL_OSC}"/>'
        f'<path d="M6 22 C6 10 58 10 58 22 L52 28 L44 24 H20 L12 28 Z" fill="{GRIS}"/>'
        '<rect x="22" y="33" width="20" height="6" rx="1" fill="#BFE3F2"/>'
        + "".join(f'<circle cx="{25 + (i % 3) * 7}" cy="{44 + (i // 3) * 5}" r="1.6" fill="white"/>' for i in range(6))
        + f'<circle cx="48" cy="36" r="2.4" fill="{ROJO}">{parpadeo(0, .8, .1)}</circle>'),
    "camara": svg(
        f'<rect x="28" y="42" width="6" height="14" fill="{GRIS}"/><rect x="18" y="54" width="26" height="4" rx="2" fill="{GRIS}"/>'
        f'<g transform="rotate(-12 32 30)"><rect x="8" y="20" width="44" height="20" rx="4" fill="#E9EEF3" stroke="#9AA5B1" '
        f'stroke-width="2"/><rect x="48" y="23" width="10" height="14" rx="2" fill="{AZUL_OSC}"/>'
        f'<circle cx="53" cy="30" r="4" fill="#5DADE2"/></g>'
        f'<circle cx="16" cy="29" r="3" fill="{ROJO}">{parpadeo(0, 1, .05)}</circle>'),
}


def svg_base64(nombre):
    """Icono codificado en base64, como lo espera draw.io en image=data:image/svg+xml,..."""
    return base64.b64encode(ICONOS[nombre].encode("utf-8")).decode("ascii")
