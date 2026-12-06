// Genera la guía de configuración de la red del Hotel Soluna en Packet Tracer (Word, formato APA 7).
// Uso (requiere el paquete npm docx): node red/herramientas/guia_word.js red docs/diagramas/red-packet-tracer.png \
//   red/Guia-configuracion-Packet-Tracer.docx
// Toma los comandos de red/configuraciones/*.txt, así que la guía se regenera si cambian las configuraciones.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, AlignmentType,
  HeadingLevel, WidthType, ShadingType, BorderStyle, LevelFormat, PageNumber, PageBreak, TableLayoutType,
} = require("docx");

const [, , carpetaRed, imagen, salida] = process.argv;
const FUENTE = "Calibri";
const MONO = "Consolas";
const ANCHO = 9360; // 6,5 pulgadas útiles en carta con márgenes de 1 pulgada

// ---------- Utilidades de texto ----------
// Convierte texto con `código` en runs (el código va en fuente monoespaciada).
function runs(texto, opciones = {}) {
  return texto.split(/(`[^`]+`)/).filter(Boolean).map((parte) =>
    parte.startsWith("`")
      ? new TextRun({ text: parte.slice(1, -1), font: MONO, size: opciones.size ? opciones.size - 2 : 20, ...opciones.run })
      : new TextRun({ text: parte, bold: opciones.bold, italics: opciones.italics, size: opciones.size }));
}

// Párrafo de texto APA: doble espacio y sangría de primera línea.
const p = (texto) => new Paragraph({ children: runs(texto), indent: { firstLine: 720 }, spacing: { line: 480, before: 0, after: 0 } });
// Viñeta y paso numerado (ref indica la lista, para que cada una empiece en 1).
const vineta = (texto, nivel = 0) => new Paragraph({ children: runs(texto), numbering: { reference: "vinetas", level: nivel }, spacing: { line: 360, before: 0, after: 60 } });
const numero = (texto, ref) => new Paragraph({ children: runs(texto), numbering: { reference: ref, level: 0 }, spacing: { line: 360, before: 0, after: 60 } });
// Títulos APA 7: nivel 1 centrado en negrita, nivel 2 a la izquierda en negrita y nivel 3 en negrita cursiva.
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
// Salto de página (solo tras la portada y antes del resumen de direcciones).
const salto = () => new Paragraph({ children: [new PageBreak()] });

// Bloque de comandos: una línea por párrafo, fondo gris y borde izquierdo, interlineado sencillo.
function comandos(lineas) {
  return lineas.map((linea, i) => new Paragraph({
    children: [new TextRun({ text: linea === "" ? " " : linea, font: MONO, size: 17, color: linea.startsWith("!") ? "5F6B76" : "1F2933" })],
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "F2F4F7" },
    border: { left: { style: BorderStyle.SINGLE, size: 18, color: "2E7CC4", space: 6 } },
    spacing: { line: 240, before: i === 0 ? 120 : 0, after: i === lineas.length - 1 ? 160 : 0 },
    indent: { left: 160, right: 160 },
    keepLines: true,
  }));
}

// ---------- Tablas y figuras con formato APA 7 ----------
let numTabla = 0;
let numFigura = 0;
// Las tablas APA solo llevan líneas horizontales: arriba y abajo del encabezado y al final.
const BORDE = { style: BorderStyle.SINGLE, size: 6, color: "000000" };
const NADA = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

// Tabla APA numerada: "Tabla N" en negrita, título en cursiva, encabezado que se repite si la tabla
// cambia de página, filas que no se parten y una nota opcional debajo.
function tabla(titulo, encabezados, filas, anchos, nota) {
  numTabla += 1;
  const total = anchos.reduce((a, b) => a + b, 0);
  // Celda con el ancho de su columna; los bordes dependen de si es encabezado o última fila.
  const celda = (texto, j, esEncabezado, ultimaFila) => new TableCell({
    width: { size: anchos[j], type: WidthType.DXA },
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    borders: {
      top: esEncabezado ? BORDE : NADA,
      bottom: esEncabezado || ultimaFila ? BORDE : NADA,
      left: NADA, right: NADA,
    },
    children: [new Paragraph({ children: runs(String(texto), { bold: esEncabezado, size: 19 }), spacing: { line: 240, before: 0, after: 0 } })],
  });
  const t = new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: anchos,
    layout: TableLayoutType.FIXED,
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: encabezados.map((e, j) => celda(e, j, true, false)) }),
      ...filas.map((f, i) => new TableRow({ cantSplit: true, children: f.map((c, j) => celda(c, j, false, i === filas.length - 1)) })),
    ],
  });
  const salidaT = [
    new Paragraph({ children: [new TextRun({ text: `Tabla ${numTabla}`, bold: true })], spacing: { before: 240, after: 0, line: 480 }, keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: titulo, italics: true })], spacing: { before: 0, after: 60, line: 480 }, keepNext: true }),
    t,
  ];
  if (nota) salidaT.push(new Paragraph({ children: [new TextRun({ text: "Nota. ", italics: true }), ...runs(nota)], spacing: { before: 80, after: 240, line: 360 } }));
  else salidaT.push(new Paragraph({ children: [], spacing: { before: 0, after: 200 } }));
  return salidaT;
}

// Figura APA numerada: "Figura N", título en cursiva, la imagen y su nota, unidos en la misma página.
function figura(titulo, archivo, anchoPx, altoPx, nota) {
  numFigura += 1;
  return [
    new Paragraph({ children: [new TextRun({ text: `Figura ${numFigura}`, bold: true })], spacing: { before: 240, after: 0, line: 480 }, keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: titulo, italics: true })], spacing: { before: 0, after: 60, line: 480 }, keepNext: true }),
    new Paragraph({ children: [new ImageRun({ type: "png", data: fs.readFileSync(archivo), transformation: { width: anchoPx, height: altoPx } })], keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: "Nota. ", italics: true }), ...runs(nota)], spacing: { before: 80, after: 240, line: 360 } }),
  ];
}

// ---------- Configuraciones ----------
// Quita el encabezado de cada archivo (el documento ya explica cómo usarlo) y conserva los comentarios internos.
function leerConfiguracion(nombre) {
  const lineas = fs.readFileSync(path.join(carpetaRed, "configuraciones", nombre), "utf8").replace(/\s+$/, "").split("\n");
  const inicio = lineas.findIndex((l) => l.startsWith("hostname"));
  return lineas.slice(inicio);
}

// Verificación de cada equipo: [comando, resultado esperado]
const EQUIPOS = [
  {
    archivo: "R-ISP.txt", nombre: "R-ISP", modelo: "ISR4331",
    funcion: "Simula al proveedor de Internet. Une el hotel con la red 198.51.100.0/24, donde están NUBE y DNS-PUBLICO.",
    verificacion: [
      ["`show ip interface brief`", "G0/0/0 con 203.0.113.1 y G0/0/1 con 198.51.100.1. G0/0/0 queda en down hasta configurar R-BORDE (paso 2)."],
    ],
  },
  {
    archivo: "R-BORDE.txt", nombre: "R-BORDE", modelo: "ISR4331",
    funcion: "Router de borde: traduce las direcciones del hotel a la pública con NAT, enruta hacia la red interna y filtra lo que entra desde Internet. También deja la administración por SSH solo a la VLAN 20.",
    verificacion: [
      ["`show ip interface brief`", "G0/0/0 con 10.0.0.1 y G0/0/1 con 203.0.113.2, ambas en up/up."],
      ["`ping 203.0.113.1`", "Responde R-ISP (!!!!!)."],
      ["`show ip route`", "Ruta por defecto S* 0.0.0.0/0 por 203.0.113.1 y rutas estáticas a 192.168.0.0/16 y 172.16.0.0/22 por 10.0.0.2."],
    ],
    aviso: "La línea `crypto key generate rsa` tarda unos segundos; espere a que la consola continúe antes de seguir.",
  },
  {
    archivo: "SW-NUCLEO.txt", nombre: "SW-NUCLEO", modelo: "3650-24PS",
    funcion: "Núcleo de capa 3: crea las VLAN, es el gateway de cada una, entrega direcciones por DHCP, aplica los filtros entre redes y forma los cuatro EtherChannel hacia los switches de acceso.",
    verificacion: [
      ["`show vlan brief`", "VLAN 10, 20, 30, 40, 50, 60, 70, 80, 99, 666 y 999 creadas con sus nombres."],
      ["`show ip interface brief`", "G1/0/24 con 10.0.0.2 en up/up. Las interfaces Vlan pasan a up cuando los switches de acceso están configurados."],
      ["`ping 10.0.0.1`", "Responde R-BORDE."],
      ["`show ip route`", "Ruta por defecto S* por 10.0.0.1 y una red conectada (C) por cada VLAN activa."],
    ],
    aviso: "Antes de pegar, confirme que el switch tenga instalado el módulo `AC-POWER-SUPPLY` (pestaña Physical); sin él no enciende.",
  },
  {
    archivo: "SW-RECEPCION.txt", nombre: "SW-RECEPCION", modelo: "3560-24PS",
    funcion: "Switch de acceso de la planta baja: recepción, administración, cajas, puntos de acceso del lobby y del personal, y la cámara del lobby.",
    verificacion: [
      ["`show etherchannel summary`", "Po1 con (SU) y los puertos Gi0/1 y Gi0/2 con (P)."],
      ["`show interfaces trunk`", "Po1 en modo troncal con VLAN nativa 999."],
      ["`show vlan brief`", "Cada puerto Fa0/x en la VLAN de su equipo."],
      ["`ping 192.168.99.1`", "Responde el núcleo por la VLAN de gestión."],
    ],
  },
  ...[1, 2, 3].map((n) => ({
    archivo: `SW-PISO${n}.txt`, nombre: `SW-PISO${n}`, modelo: "3560-24PS",
    funcion: `Switch de acceso del piso ${n}: punto de acceso de huéspedes, teléfonos de las habitaciones ${n}01 y ${n}02, y la cámara del pasillo.`,
    verificacion: [
      ["`show etherchannel summary`", "Po1 con (SU) y los puertos Gi0/1 y Gi0/2 con (P)."],
      ["`show interfaces trunk`", "Po1 en modo troncal con VLAN nativa 999."],
      [`\`ping 192.168.99.1\``, "Responde el núcleo por la VLAN de gestión."],
      ...(n === 3 ? [["`show etherchannel summary` (en SW-NUCLEO)", "Po1 a Po4 con (SU): los cuatro enlaces dobles ya están en verde."]] : []),
    ],
  })),
  {
    archivo: "R-TELEFONIA.txt", nombre: "R-TELEFONIA", modelo: "2811",
    funcion: "Central telefónica (Cisco CME): entrega direcciones a los teléfonos de la VLAN 60 y les asigna las extensiones 100, 101, 102, 201, 202, 301 y 302.",
    verificacion: [
      ["`show ip interface brief`", "Fa0/0 con 192.168.60.2 en up/up."],
      ["`ping 192.168.60.1`", "Responde el gateway de la VLAN de voz en el núcleo."],
      ["`show ephone registered`", "Los siete teléfonos registrados, una vez conectados en el orden indicado en el apartado Teléfonos IP."],
    ],
  },
];

// ---------- Contenido ----------
const cuerpo = [];

// Portada (APA 7, trabajo de estudiante)
cuerpo.push(
  new Paragraph({ children: [], spacing: { before: 2400 } }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 480 }, children: [new TextRun({ text: "Guía de configuración de la red del Hotel Soluna en Cisco Packet Tracer 9.0.1", bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 480 }, children: [new TextRun({ text: "Comandos por equipo, orden de aplicación y plan de direccionamiento IP" })] }),
  new Paragraph({ children: [], spacing: { line: 480 } }),
  ...["Proyecto Hotel Soluna, bloque 5: red del hotel", "Universidad Latinoamericana de Ciencia y Tecnología (ULACIT)", "Arquitectura en la nube", "30 de noviembre de 2026"]
    .map((t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: 480 }, children: [new TextRun(t)] })),
  salto(),
);

// 1. Introducción
cuerpo.push(
  h1("Propósito y uso de la guía"),
  p("Esta guía reúne, en el orden en que deben aplicarse, los comandos que configuran cada equipo de red del Hotel Soluna en Cisco Packet Tracer 9.0.1. El diseño separa el tráfico en nueve VLAN según su función (recepción, administración, puntos de venta, servidores, personal, voz, seguridad, huéspedes y gestión), concentra el enrutamiento y los filtros en un switch de núcleo de capa 3 y sale a Internet por un router de borde con NAT. La topología completa, las razones de cada decisión y las pruebas detalladas están en `red/README.md` del repositorio; este documento se limita a lo necesario para construir la red paso a paso."),
  p("Cada sección de equipo indica su modelo, su función en la red, el bloque de comandos que debe pegarse en su consola y las comprobaciones que confirman que quedó bien configurado. Conviene no avanzar al siguiente equipo hasta que las comprobaciones del anterior den el resultado esperado, porque varios equipos dependen de los enlaces que levanta el paso previo. Al final se resume todo el direccionamiento IP empleado."),
  h2("Convenciones"),
  vineta("Los recuadros grises contienen comandos para pegar en la pestaña CLI del equipo indicado. Las líneas que empiezan con `!` son comentarios: IOS las ignora y se pueden pegar tal cual."),
  vineta("Los comandos no llevan tildes a propósito, porque IOS solo acepta caracteres ASCII."),
  vineta("Las claves son de laboratorio y solo sirven para Packet Tracer: modo privilegiado `Soluna.Enable26`; usuario `admin` con clave `Soluna.Admin26`."),
  h2("Procedimiento general en la CLI"),
  numero("Haga clic en el equipo y abra la pestaña CLI.", "pasosCli"),
  numero("Si aparece la pregunta `Would you like to enter the initial configuration dialog? [yes/no]`, escriba `no` y presione Enter.", "pasosCli"),
  numero("Entre al modo de configuración con los dos comandos siguientes.", "pasosCli"),
  ...comandos(["enable", "configure terminal"]),
  numero("Pegue el bloque completo de comandos del equipo (clic derecho, Paste, o Ctrl+V). Cada bloque termina con `end` y `write memory`, que guarda la configuración.", "pasosCli"),
  numero("Ejecute las comprobaciones de la tabla de verificación del equipo.", "pasosCli"),
  
);

// 2. Preparación
const filasCableado = [
  ["R-ISP", "G0/0/0", "R-BORDE", "G0/0/1", "Cruzado"],
  ["R-ISP", "G0/0/1", "SW-INTERNET", "G0/1", "Directo"],
  ["SW-INTERNET", "Fa0/1", "NUBE", "Fa0", "Directo"],
  ["SW-INTERNET", "Fa0/2", "DNS-PUBLICO", "Fa0", "Directo"],
  ["R-BORDE", "G0/0/0", "SW-NUCLEO", "G1/0/24", "Directo"],
  ["SW-NUCLEO", "G1/0/1 y G1/0/2", "SW-RECEPCION", "G0/1 y G0/2", "Cruzado (dos cables)"],
  ["SW-NUCLEO", "G1/0/3 y G1/0/4", "SW-PISO1", "G0/1 y G0/2", "Cruzado (dos cables)"],
  ["SW-NUCLEO", "G1/0/5 y G1/0/6", "SW-PISO2", "G0/1 y G0/2", "Cruzado (dos cables)"],
  ["SW-NUCLEO", "G1/0/7 y G1/0/8", "SW-PISO3", "G0/1 y G0/2", "Cruzado (dos cables)"],
  ["SW-NUCLEO", "G1/0/10", "NODO-CONTINGENCIA", "Fa0", "Directo"],
  ["SW-NUCLEO", "G1/0/11", "SERVIDOR-RESPALDOS", "Fa0", "Directo"],
  ["SW-NUCLEO", "G1/0/12", "SERVIDOR-SERVICIOS", "Fa0", "Directo"],
  ["SW-NUCLEO", "G1/0/20", "R-TELEFONIA", "Fa0/0", "Directo"],
  ["SW-RECEPCION", "Fa0/1", "TEL-RECEPCION", "Switch", "Directo"],
  ["TEL-RECEPCION", "PC", "PC-RECEPCION-1", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/2", "PC-RECEPCION-2", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/3", "IMPRESORA-RECEPCION", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/5", "PC-GERENCIA", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/6", "PC-TI", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/8", "CAJA-RESTAURANTE", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/9", "CAJA-BAR", "Fa0", "Directo"],
  ["SW-RECEPCION", "Fa0/11", "AP-PERSONAL", "Port 0", "Directo"],
  ["SW-RECEPCION", "Fa0/12", "AP-LOBBY", "Port 0", "Directo"],
  ["SW-RECEPCION", "Fa0/14", "CAM-LOBBY", "Fa0", "Directo"],
  ["SW-PISOn (n = 1, 2, 3)", "Fa0/1", "AP-PISOn", "Port 0", "Directo"],
  ["SW-PISOn", "Fa0/2", "TEL-n01", "Switch", "Directo"],
  ["SW-PISOn", "Fa0/3", "TEL-n02", "Switch", "Directo"],
  ["SW-PISOn", "Fa0/5", "CAM-PISOn", "Fa0", "Directo"],
];
cuerpo.push(
  h1("Preparación del espacio de trabajo"),
  p("Antes de configurar, coloque los equipos en el espacio lógico agrupados por área y cambie el nombre visible de cada uno (pestaña Config, campo Display Name) para que coincida con la Figura 1. Dos equipos requieren un ajuste físico previo: el SW-NUCLEO (3650-24PS) viene sin fuente de poder, por lo que en la pestaña Physical se le arrastra el módulo `AC-POWER-SUPPLY`; la laptop del huésped necesita que se apague, se le retire el módulo cableado, se le instale el inalámbrico `WPC300N` y se vuelva a encender. El Smartphone-PT y el Tablet PC ya traen Wi-Fi."),
  ...figura("Acomodo de los equipos en el espacio lógico de Packet Tracer", imagen, 624, 451,
    "Cada cable muestra el puerto de sus dos extremos. La línea continua es cable directo, la punteada es cable cruzado, la doble es un enlace EtherChannel de dos cables y la de puntos es una conexión inalámbrica. Los números naranjas siguen el orden de esta guía."),
  p("La Tabla 1 detalla el cableado. Use cable directo (Copper Straight-Through) entre equipos de distinto tipo y cable cruzado (Copper Cross-Over) entre routers y entre switches. Los enlaces dobles se verán en naranja hasta que se configuren ambos extremos del EtherChannel."),
  ...tabla("Conexiones entre equipos", ["Desde", "Puerto", "Hasta", "Puerto", "Cable"],
    filasCableado, [1900, 1650, 2210, 1500, 2100],
    "Active Options, Preferences, Always Show Port Labels para ver en pantalla los puertos de cada cable y compararlos con esta tabla."),
  
);

// 3. Equipos de red
cuerpo.push(
  h1("Configuración de los equipos de red"),
  p("Los equipos se configuran desde Internet hacia adentro: primero el proveedor y el borde, luego el núcleo, después los switches de acceso y, al final, la central telefónica. El switch SW-INTERNET (2960-24TT) no requiere configuración, porque con los valores de fábrica ya une a R-ISP con NUBE y DNS-PUBLICO."),
);
EQUIPOS.forEach((eq, i) => {
  cuerpo.push(
    h2(`Paso ${i + 1}. ${eq.nombre} (${eq.modelo})`),
  );
  cuerpo.push(new Paragraph({ children: [new TextRun({ text: "Función. ", bold: true }), ...runs(eq.funcion)], spacing: { line: 360, before: 60, after: 60 } }));
  cuerpo.push(new Paragraph({ children: [new TextRun({ text: "Dónde aplicarla. ", bold: true }), ...runs(`Equipo ${eq.nombre}, pestaña CLI, después de \`enable\` y \`configure terminal\`.`)], spacing: { line: 360, before: 0, after: 60 } }));
  if (eq.aviso) cuerpo.push(new Paragraph({ children: [new TextRun({ text: "Atención. ", bold: true }), ...runs(eq.aviso)], spacing: { line: 360, before: 0, after: 60 } }));
  cuerpo.push(h3("Comandos"), ...comandos(leerConfiguracion(eq.archivo)));
  cuerpo.push(h3("Verificación"), ...tabla(`Comprobaciones de ${eq.nombre}`, ["Comando", "Resultado esperado"], eq.verificacion, [3400, 5960]));
});


// 4. Servidores
cuerpo.push(
  h1("Configuración de los servidores"),
  p(`Los servidores se configuran desde la interfaz gráfica. En cada uno, abra Desktop, IP Configuration, elija Static y escriba la dirección, la máscara, el gateway y el DNS de la Tabla ${numTabla + 1}. Luego, en la pestaña Services, encienda los servicios indicados y apague los demás.`),
  ...tabla("Direcciones y servicios de los servidores", ["Servidor", "IP / máscara", "Gateway", "DNS", "Servicios"], [
    ["NUBE", "198.51.100.10 / 255.255.255.0", "198.51.100.1", "198.51.100.53", "HTTP y HTTPS"],
    ["DNS-PUBLICO", "198.51.100.53 / 255.255.255.0", "198.51.100.1", "198.51.100.53", "DNS"],
    ["NODO-CONTINGENCIA", "192.168.40.10 / 255.255.255.0", "192.168.40.1", "192.168.40.12", "HTTP y HTTPS"],
    ["SERVIDOR-RESPALDOS", "192.168.40.11 / 255.255.255.0", "192.168.40.1", "192.168.40.12", "FTP"],
    ["SERVIDOR-SERVICIOS", "192.168.40.12 / 255.255.255.0", "192.168.40.1", "192.168.40.12", "DNS, NTP y Syslog"],
  ], [2050, 2550, 1450, 1450, 1860]),
  p(`En el servicio DNS de DNS-PUBLICO y de SERVIDOR-SERVICIOS agregue los registros de tipo A de la Tabla ${numTabla + 1}. En el servicio HTTP de NUBE y de NODO-CONTINGENCIA, edite \`index.html\` con un texto que los distinga, por ejemplo «Hotel Soluna: sitio en la nube» y «Hotel Soluna: nodo de contingencia», para saber en las pruebas cuál de los dos respondió.`),
  ...tabla("Registros DNS", ["Servidor DNS", "Nombre", "Dirección"], [
    ["DNS-PUBLICO", "`hotel-soluna-web.vercel.app`", "198.51.100.10"],
    ["DNS-PUBLICO", "`hotel-soluna.vercel.app`", "198.51.100.10"],
    ["SERVIDOR-SERVICIOS", "`hotel-soluna-web.vercel.app`", "198.51.100.10"],
    ["SERVIDOR-SERVICIOS", "`hotel-soluna.vercel.app`", "198.51.100.10"],
    ["SERVIDOR-SERVICIOS", "`contingencia.soluna.local`", "192.168.40.10"],
    ["SERVIDOR-SERVICIOS", "`respaldos.soluna.local`", "192.168.40.11"],
  ], [2600, 4160, 2600]),
);

// 5. Equipos finales y Wi-Fi
cuerpo.push(
  h1("Configuración de los equipos finales"),
  h2("Equipos con DHCP"),
  p("Las PC de recepción, gerencia y TI, las cajas y los clientes inalámbricos se dejan en DHCP (Desktop, IP Configuration, DHCP). Reciben dirección, gateway y DNS del núcleo; los teléfonos los reciben de R-TELEFONIA. Si un equipo obtiene una dirección 169.254.x.x, no está llegando al servidor DHCP y conviene revisar la VLAN de su puerto con `show vlan brief`."),
  h2("Equipos con dirección fija"),
  ...tabla("Equipos finales con dirección fija", ["Equipo", "IP / máscara", "Gateway", "DNS"], [
    ["IMPRESORA-RECEPCION", "192.168.10.20 / 255.255.255.0", "192.168.10.1", "192.168.40.12"],
    ["CAM-LOBBY", "192.168.70.21 / 255.255.255.0", "192.168.70.1", "No aplica"],
    ["CAM-PISO1", "192.168.70.22 / 255.255.255.0", "192.168.70.1", "No aplica"],
    ["CAM-PISO2", "192.168.70.23 / 255.255.255.0", "192.168.70.1", "No aplica"],
    ["CAM-PISO3", "192.168.70.24 / 255.255.255.0", "192.168.70.1", "No aplica"],
  ], [2600, 2860, 1950, 1950]),
  h2("Puntos de acceso y clientes inalámbricos"),
  p(`En cada AccessPoint-PT, abra Config, Port 1, y escriba el SSID, la seguridad, la clave y el canal de la Tabla ${numTabla + 1}. Los canales alternan entre 1, 6 y 11, que no se solapan, para que los puntos de acceso vecinos no se interfieran. En cada cliente inalámbrico, abra Config, Wireless0, escriba el mismo SSID, elija WPA2-PSK con la misma clave y deje la IP en DHCP. La tableta usa la red del personal; la laptop y los teléfonos de los huéspedes, la de huéspedes.`),
  ...tabla("Configuración de los puntos de acceso", ["Punto de acceso", "SSID", "Seguridad", "Clave", "Canal"], [
    ["AP-PERSONAL", "`Soluna-Personal`", "WPA2-PSK, AES", "`Personal.Soluna26`", "11"],
    ["AP-LOBBY", "`Soluna-Huespedes`", "WPA2-PSK, AES", "`Bienvenido.Soluna26`", "1"],
    ["AP-PISO1", "`Soluna-Huespedes`", "WPA2-PSK, AES", "`Bienvenido.Soluna26`", "6"],
    ["AP-PISO2", "`Soluna-Huespedes`", "WPA2-PSK, AES", "`Bienvenido.Soluna26`", "11"],
    ["AP-PISO3", "`Soluna-Huespedes`", "WPA2-PSK, AES", "`Bienvenido.Soluna26`", "1"],
  ], [1800, 2100, 1700, 2560, 1200]),
  h2("Teléfonos IP"),
  p("Los teléfonos toman energía del switch por PoE, reciben dirección de R-TELEFONIA y se registran solos. La central asigna las extensiones en el orden en que se registran, de modo que, para que coincidan con las habitaciones, cada teléfono debe conectarse en este orden: TEL-RECEPCION (100), TEL-101, TEL-102, TEL-201, TEL-202, TEL-301 y TEL-302. Si el orden quedó distinto, en R-TELEFONIA el comando `show ephone` muestra qué teléfono tiene cada extensión, y la asignación se corrige así (ejemplo: dar la extensión 101, que es `ephone-dn 2`, al teléfono 2):"),
  ...comandos(["configure terminal", "ephone 2", " button 1:2", "end"]),
);

// 6. Pruebas
cuerpo.push(
  h1("Pruebas de funcionamiento"),
  p(`Con todos los equipos configurados, las pruebas de la Tabla ${numTabla + 1} confirman la conectividad y, sobre todo, la segmentación: tan importante como que lleguen los accesos permitidos es que fallen los que el diseño bloquea. Se ejecutan desde Desktop, Command Prompt o Web Browser del equipo indicado; los primeros \`ping\` pueden perder un paquete mientras se resuelven las direcciones MAC.`),
  ...tabla("Pruebas principales", ["Desde", "Prueba", "Resultado esperado"], [
    ["PC-RECEPCION-1", "`ipconfig`", "Dirección 192.168.10.31 o siguiente, gateway 192.168.10.1, DNS 192.168.40.12"],
    ["PC-RECEPCION-1", "Navegador: `https://hotel-soluna-web.vercel.app`", "Abre la página de NUBE"],
    ["PC-RECEPCION-1", "Navegador: `http://contingencia.soluna.local`", "Abre el nodo de contingencia"],
    ["PC-RECEPCION-1", "`ping 192.168.20.31` (PC-GERENCIA)", "Falla: recepción no llega a administración"],
    ["PC-GERENCIA", "`ping` a recepción, cajas, cámaras y servidores", "Responden: administración llega a todo"],
    ["CAJA-RESTAURANTE", "Navegador: `https://hotel-soluna-web.vercel.app`", "Abre (solo DNS y HTTPS permitidos)"],
    ["CAJA-RESTAURANTE", "Navegador: `http://hotel-soluna-web.vercel.app`", "No abre: las cajas solo usan HTTPS"],
    ["HUESPED-1", "`ping 192.168.40.10`", "Falla: los huéspedes no ven la red del hotel"],
    ["CAM-PISO1", "`ping 192.168.40.11`", "Responde el grabador de respaldos"],
    ["CAM-PISO1", "`ping 198.51.100.10`", "Falla: las cámaras no salen a Internet"],
    ["PC-TI", "`ssh -l admin 192.168.99.12`", "Entra a SW-PISO1 con la clave `Soluna.Admin26`"],
    ["PC-RECEPCION-1", "`ssh -l admin 192.168.99.12`", "Falla: solo la VLAN 20 administra la red"],
    ["TEL-101", "Marcar `100`", "Suena TEL-RECEPCION y la llamada se conecta"],
    ["R-BORDE", "`show ip nat translations`", "Traducciones hacia 203.0.113.2 después de navegar"],
  ], [1900, 3700, 3760], "La lista completa de pruebas, incluida la de redundancia del EtherChannel, está en la sección 4 de `red/README.md`."),
  salto(),
);

// 7. Resumen de direccionamiento
cuerpo.push(
  h1("Resumen del direccionamiento IP"),
  p(`Las tablas siguientes reúnen todas las direcciones del diseño. La Tabla ${numTabla + 1} presenta las redes por VLAN y los enlaces entre equipos de red; la Tabla ${numTabla + 2}, la dirección de cada interfaz y equipo con dirección fija; y la Tabla ${numTabla + 3}, los rangos que se asignan por DHCP. Las redes internas usan direcciones privadas (RFC 1918), y las de Internet usan los bloques reservados para documentación (RFC 5737), que no se enrutan en Internet real.`),
  ...tabla("Redes del hotel por VLAN y enlaces", ["VLAN", "Nombre", "Red", "Máscara", "Gateway", "Asignación"], [
    ["10", "RECEPCION", "192.168.10.0/24", "255.255.255.0", "192.168.10.1", "DHCP desde .31; impresora .20"],
    ["20", "ADMINISTRACION", "192.168.20.0/24", "255.255.255.0", "192.168.20.1", "DHCP desde .31"],
    ["30", "PUNTOS-VENTA", "192.168.30.0/24", "255.255.255.0", "192.168.30.1", "DHCP desde .31"],
    ["40", "SERVIDORES", "192.168.40.0/24", "255.255.255.0", "192.168.40.1", "Fijas .10 a .12"],
    ["50", "PERSONAL-WIFI", "192.168.50.0/24", "255.255.255.0", "192.168.50.1", "DHCP desde .31"],
    ["60", "VOZ", "192.168.60.0/24", "255.255.255.0", "192.168.60.1", "Central .2; DHCP desde .21"],
    ["70", "SEGURIDAD", "192.168.70.0/24", "255.255.255.0", "192.168.70.1", "Fijas .21 a .24"],
    ["80", "HUESPEDES", "172.16.0.0/22", "255.255.252.0", "172.16.0.1", "DHCP desde .31 (unas 990)"],
    ["99", "GESTION", "192.168.99.0/24", "255.255.255.0", "192.168.99.1", "Fijas .11 a .14"],
    ["666", "SIN-USO", "No aplica", "No aplica", "No aplica", "Puertos apagados"],
    ["999", "NATIVA", "No aplica", "No aplica", "No aplica", "Nativa de los troncales"],
    ["Enlace", "Núcleo y borde", "10.0.0.0/30", "255.255.255.252", "No aplica", "Borde .1; núcleo .2"],
    ["Enlace", "Borde y proveedor", "203.0.113.0/30", "255.255.255.252", "No aplica", "Proveedor .1; borde .2"],
    ["Internet", "Internet simulada", "198.51.100.0/24", "255.255.255.0", "198.51.100.1", "Fijas"],
  ], [850, 1700, 1650, 1550, 1450, 2160]),
  ...tabla("Direcciones por equipo e interfaz", ["Equipo", "Interfaz", "Dirección IP", "Máscara", "Gateway", "Observación"], [
    ["R-ISP", "G0/0/0", "203.0.113.1", "255.255.255.252", "No aplica", "Hacia R-BORDE"],
    ["R-ISP", "G0/0/1", "198.51.100.1", "255.255.255.0", "No aplica", "Gateway de Internet simulada"],
    ["R-BORDE", "G0/0/0", "10.0.0.1", "255.255.255.252", "No aplica", "Hacia el núcleo; NAT inside"],
    ["R-BORDE", "G0/0/1", "203.0.113.2", "255.255.255.252", "203.0.113.1", "IP pública; NAT outside"],
    ["SW-NUCLEO", "G1/0/24", "10.0.0.2", "255.255.255.252", "10.0.0.1", "Puerto enrutado"],
    ["SW-NUCLEO", "Vlan10", "192.168.10.1", "255.255.255.0", "No aplica", "Gateway de recepción"],
    ["SW-NUCLEO", "Vlan20", "192.168.20.1", "255.255.255.0", "No aplica", "Gateway de administración"],
    ["SW-NUCLEO", "Vlan30", "192.168.30.1", "255.255.255.0", "No aplica", "Gateway de puntos de venta"],
    ["SW-NUCLEO", "Vlan40", "192.168.40.1", "255.255.255.0", "No aplica", "Gateway de servidores"],
    ["SW-NUCLEO", "Vlan50", "192.168.50.1", "255.255.255.0", "No aplica", "Gateway del personal"],
    ["SW-NUCLEO", "Vlan60", "192.168.60.1", "255.255.255.0", "No aplica", "Gateway de voz"],
    ["SW-NUCLEO", "Vlan70", "192.168.70.1", "255.255.255.0", "No aplica", "Gateway de seguridad"],
    ["SW-NUCLEO", "Vlan80", "172.16.0.1", "255.255.252.0", "No aplica", "Gateway de huéspedes"],
    ["SW-NUCLEO", "Vlan99", "192.168.99.1", "255.255.255.0", "No aplica", "Gateway de gestión"],
    ["R-TELEFONIA", "Fa0/0", "192.168.60.2", "255.255.255.0", "192.168.60.1", "Central y DHCP de voz"],
    ["SW-RECEPCION", "Vlan99", "192.168.99.11", "255.255.255.0", "192.168.99.1", "Gestión por SSH"],
    ["SW-PISO1", "Vlan99", "192.168.99.12", "255.255.255.0", "192.168.99.1", "Gestión por SSH"],
    ["SW-PISO2", "Vlan99", "192.168.99.13", "255.255.255.0", "192.168.99.1", "Gestión por SSH"],
    ["SW-PISO3", "Vlan99", "192.168.99.14", "255.255.255.0", "192.168.99.1", "Gestión por SSH"],
    ["SW-INTERNET", "No aplica", "Sin dirección", "No aplica", "No aplica", "Switch sin configurar"],
    ["NUBE", "Fa0", "198.51.100.10", "255.255.255.0", "198.51.100.1", "Sitio y API (Vercel y Supabase)"],
    ["DNS-PUBLICO", "Fa0", "198.51.100.53", "255.255.255.0", "198.51.100.1", "DNS de Internet"],
    ["NODO-CONTINGENCIA", "Fa0", "192.168.40.10", "255.255.255.0", "192.168.40.1", "Web local de contingencia"],
    ["SERVIDOR-RESPALDOS", "Fa0", "192.168.40.11", "255.255.255.0", "192.168.40.1", "FTP y grabación"],
    ["SERVIDOR-SERVICIOS", "Fa0", "192.168.40.12", "255.255.255.0", "192.168.40.1", "DNS interno, NTP y Syslog"],
    ["IMPRESORA-RECEPCION", "Fa0", "192.168.10.20", "255.255.255.0", "192.168.10.1", "DNS 192.168.40.12"],
    ["CAM-LOBBY", "Fa0", "192.168.70.21", "255.255.255.0", "192.168.70.1", "Cámara"],
    ["CAM-PISO1", "Fa0", "192.168.70.22", "255.255.255.0", "192.168.70.1", "Cámara"],
    ["CAM-PISO2", "Fa0", "192.168.70.23", "255.255.255.0", "192.168.70.1", "Cámara"],
    ["CAM-PISO3", "Fa0", "192.168.70.24", "255.255.255.0", "192.168.70.1", "Cámara"],
  ], [2050, 1000, 1500, 1600, 1400, 1810]),
  ...tabla("Rangos asignados por DHCP", ["Pool", "Servidor", "Rango", "Gateway", "DNS", "Equipos"], [
    ["RECEPCION", "SW-NUCLEO", "192.168.10.31 a .254", "192.168.10.1", "192.168.40.12", "PC-RECEPCION-1 y 2"],
    ["ADMINISTRACION", "SW-NUCLEO", "192.168.20.31 a .254", "192.168.20.1", "192.168.40.12", "PC-GERENCIA, PC-TI"],
    ["PUNTOS-VENTA", "SW-NUCLEO", "192.168.30.31 a .254", "192.168.30.1", "198.51.100.53", "CAJA-RESTAURANTE, CAJA-BAR"],
    ["PERSONAL-WIFI", "SW-NUCLEO", "192.168.50.31 a .254", "192.168.50.1", "192.168.40.12", "TABLET-LIMPIEZA"],
    ["HUESPEDES", "SW-NUCLEO", "172.16.0.31 a 172.16.3.254", "172.16.0.1", "198.51.100.53", "LAPTOP-HUESPED, HUESPED-1 a 3"],
    ["VOZ", "R-TELEFONIA", "192.168.60.21 a .254", "192.168.60.1", "No aplica (opción 150: 192.168.60.2)", "TEL-RECEPCION, TEL-101 a TEL-302"],
  ], [1750, 1250, 1850, 1300, 1450, 1760],
    "Las direcciones bajas de cada red se excluyen del DHCP (hasta .30, o hasta .20 en voz) para reservarlas a gateways, servidores, impresoras y cámaras. Las cajas y los huéspedes usan el DNS público, porque sus filtros no les permiten consultar el DNS interno."),
);

const doc = new Document({
  creator: "Hotel Soluna",
  title: "Guía de configuración de la red del Hotel Soluna en Cisco Packet Tracer",
  styles: {
    default: { document: { run: { font: FUENTE, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 24, bold: true }, paragraph: { alignment: AlignmentType.CENTER, spacing: { before: 240, after: 120, line: 480 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 22, bold: true }, paragraph: { spacing: { before: 240, after: 60, line: 480 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FUENTE, size: 22, bold: true, italics: true }, paragraph: { spacing: { before: 120, after: 0, line: 480 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "vinetas", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "pasosCli", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT] })] })] }) },
    children: cuerpo,
  }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(salida, buf); console.log("ok", salida, numTabla, "tablas"); });
