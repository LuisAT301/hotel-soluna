// Genera el informe técnico final del Hotel Soluna en Word, con formato APA 7 (trabajo de estudiante).
// Uso (requiere el paquete npm docx): node docs/herramientas/informe_word.js docs/diagramas docs/Informe-tecnico-final.docx
//
// El texto vive en este archivo para que el informe se pueda regenerar cuando cambie el proyecto. Las cifras
// salen de README.md, docs/arquitectura-nube.md y red/README.md; si cambian allí, hay que cambiarlas aquí.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, AlignmentType,
  HeadingLevel, WidthType, BorderStyle, LevelFormat, PageNumber, PageBreak, TableLayoutType,
} = require("docx");

const [, , carpetaDiagramas, salida] = process.argv;
const FUENTE = "Times New Roman";
const TAM = 24; // 12 puntos (docx mide en medios puntos)
const DOBLE = 480; // interlineado doble

// ---------- Párrafos con formato APA ----------
// Convierte *texto* en cursiva y `texto` en fuente monoespaciada dentro de un párrafo.
function runs(texto, base = {}) {
  return texto.split(/(\*[^*]+\*|`[^`]+`)/).filter(Boolean).map((t) => {
    if (t.startsWith("*")) return new TextRun({ text: t.slice(1, -1), italics: true, ...base });
    if (t.startsWith("`")) return new TextRun({ text: t.slice(1, -1), font: "Consolas", size: (base.size || TAM) - 2 });
    return new TextRun({ text: t, ...base });
  });
}
// Párrafo del cuerpo: doble espacio y sangría de 0,5 pulgadas en la primera línea.
const p = (t) => new Paragraph({ children: runs(t), indent: { firstLine: 720 }, spacing: { line: DOBLE, before: 0, after: 0 } });
// Párrafo sin sangría (resumen, notas).
const pSin = (t) => new Paragraph({ children: runs(t), spacing: { line: DOBLE, before: 0, after: 0 } });
// Títulos APA: nivel 1 centrado en negrita, nivel 2 a la izquierda en negrita, nivel 3 en negrita cursiva.
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const centrado = (t, opciones = {}, nuevaPagina = false) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { line: DOBLE }, pageBreakBefore: nuevaPagina, children: [new TextRun({ text: t, ...opciones })] });
const salto = () => new Paragraph({ children: [new PageBreak()] });
// Viñeta con el mismo interlineado doble del cuerpo.
const vineta = (t) => new Paragraph({ children: runs(t), numbering: { reference: "vinetas", level: 0 }, spacing: { line: DOBLE, before: 0, after: 0 } });

// ---------- Tablas y figuras APA 7 ----------
let numTabla = 0;
let numFigura = 0;
const LINEA = { style: BorderStyle.SINGLE, size: 6, color: "000000" };
const NADA = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

// Tabla APA: "Tabla N" en negrita, título en cursiva, solo líneas horizontales y nota opcional.
// El cuerpo de la tabla va a espacio sencillo, como permite APA 7.
function tabla(titulo, encabezados, filas, anchos, nota) {
  numTabla += 1;
  // keepNext en todas las filas menos la última mantiene la tabla completa en una misma página
  const celda = (texto, j, encabezado, ultima) => new TableCell({
    width: { size: anchos[j], type: WidthType.DXA },
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    borders: { top: encabezado ? LINEA : NADA, bottom: encabezado || ultima ? LINEA : NADA, left: NADA, right: NADA },
    children: [new Paragraph({ children: runs(String(texto), { size: 20, bold: encabezado }), spacing: { line: 240 }, keepNext: !ultima, keepLines: true })],
  });
  return [
    new Paragraph({ children: [new TextRun({ text: `Tabla ${numTabla}`, bold: true })], spacing: { line: DOBLE, before: 240 }, keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: titulo, italics: true })], spacing: { line: DOBLE }, keepNext: true }),
    new Table({
      width: { size: anchos.reduce((a, b) => a + b, 0), type: WidthType.DXA },
      columnWidths: anchos,
      layout: TableLayoutType.FIXED,
      rows: [
        new TableRow({ tableHeader: true, cantSplit: true, children: encabezados.map((e, j) => celda(e, j, true, false)) }),
        ...filas.map((f, i) => new TableRow({ cantSplit: true, children: f.map((c, j) => celda(c, j, false, i === filas.length - 1)) })),
      ],
    }),
    nota
      ? new Paragraph({ children: [new TextRun({ text: "Nota. ", italics: true }), ...runs(nota)], spacing: { line: DOBLE, before: 120, after: 240 } })
      : new Paragraph({ children: [], spacing: { after: 240 } }),
  ];
}

// Figura APA: "Figura N", título en cursiva, imagen al ancho de la página y nota debajo.
function figura(titulo, archivo, nota) {
  numFigura += 1;
  const datos = fs.readFileSync(path.join(carpetaDiagramas, archivo));
  const ancho = datos.readUInt32BE(16);
  const alto = datos.readUInt32BE(20);
  const w = 624; // 6,5 pulgadas
  return [
    new Paragraph({ children: [new TextRun({ text: `Figura ${numFigura}`, bold: true })], spacing: { line: DOBLE, before: 240 }, keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: titulo, italics: true })], spacing: { line: DOBLE }, keepNext: true }),
    new Paragraph({ children: [new ImageRun({ type: "png", data: datos, transformation: { width: w, height: Math.round((w * alto) / ancho) } })], keepNext: true }),
    new Paragraph({ children: [new TextRun({ text: "Nota. ", italics: true }), ...runs(nota)], spacing: { line: DOBLE, before: 120, after: 240 } }),
  ];
}

// Referencia con sangría francesa de 0,5 pulgadas y doble espacio.
const referencia = (t) => new Paragraph({ children: runs(t), indent: { left: 720, hanging: 720 }, spacing: { line: DOBLE } });

// ---------- Contenido ----------
const TITULO = "Hotel Soluna: arquitectura híbrida en la nube para la operación de un hotel";
const c = [];

// Portada de estudiante (APA 7)
c.push(
  ...[1, 2, 3].map(() => new Paragraph({ children: [], spacing: { line: DOBLE } })),
  centrado(TITULO, { bold: true }),
  centrado("Informe técnico final", { bold: true }),
  new Paragraph({ children: [], spacing: { line: DOBLE } }),
  centrado("Luis Arce Tencio, Nicole Benavides Soto, Cristopher Porras Monge y Yaret Rodriguez Oviedo"),
  centrado("Universidad Latinoamericana de Ciencia y Tecnología (ULACIT)"),
  centrado("Arquitectura de computación en la nube"),
  centrado("12 de diciembre de 2026"),
  salto(),
);

// Resumen
c.push(
  centrado("Resumen", { bold: true }),
  pSin("Este informe documenta el diseño, la implementación y la verificación de la plataforma tecnológica del Hotel Soluna, una organización ficticia ubicada en Playa Sámara, Guanacaste, cuyo sistema dependía de una sola computadora de recepción que operaba a la vez como estación de trabajo y como servidor de la base de datos. La solución adopta una arquitectura híbrida: el sitio web, la API y la base de datos se trasladan a servicios administrados de nube pública (Vercel, Supabase y Brevo), mientras que una computadora del hotel conserva respaldos verificados y puede asumir la operación como nodo de contingencia. El mismo código se ejecuta en un prototipo de contenedores con Docker Compose, Nginx y tres réplicas de la API, que permite demostrar el balanceo de carga, la tolerancia a fallas y el aislamiento de redes. El sistema cubre el ciclo completo de una estadía: reservas en línea, por teléfono y por agencia de viajes, pagos tokenizados, facturación electrónica con notas de crédito, recepción, tablero de habitaciones, cuenta de consumos y comunicación con los huéspedes. Se complementa con el diseño de la red local del hotel en Cisco Packet Tracer, segmentada en nueve VLAN funcionales. La verificación comprendió 238 pruebas automatizadas, una prueba integral del despliegue en la nube y pruebas de carga sobre ambas plataformas. Los resultados indican que la arquitectura elimina el punto único de falla original, aunque conserva dependencias de una sola región y de los límites de los planes gratuitos."),
  new Paragraph({ indent: { firstLine: 720 }, spacing: { line: DOBLE }, children: [new TextRun({ text: "Palabras clave: ", italics: true }), new TextRun("computación en la nube, arquitectura híbrida, funciones sin servidor, continuidad del negocio, segmentación de redes")] }),
  salto(),
);

// Introducción (APA: el título del trabajo encabeza la primera página del texto, sin el rótulo "Introducción")
c.push(
  centrado(TITULO, { bold: true }),
  p("El Hotel Soluna es una organización ficticia, ubicada en Playa Sámara, Guanacaste, que sirve como caso de estudio para el curso. Su operación descansaba en un programa de escritorio instalado en la computadora de la recepción, que funcionaba a la vez como estación de trabajo y como servidor de la base de datos. Esa concentración convertía a un solo equipo en el punto del que dependían las reservas, los cobros y la información de los huéspedes. A ello se sumaban una red sin segmentar, procesos manuales y respaldos que nunca se habían probado, de modo que una falla de hardware, un error humano o un incidente de seguridad podían detener el hotel por completo y comprometer datos personales y de pago."),
  p("El proyecto propuso trasladar el sistema a una arquitectura híbrida. Los servicios que atienden a los huéspedes pasan a proveedores de nube pública, que asumen la infraestructura, la disponibilidad y la capacidad, mientras que el hotel conserva un nodo local capaz de operar si la nube o el enlace a Internet fallan. La propuesta no se limitó al diseño: el sistema se construyó, se desplegó en producción y se sometió a pruebas automatizadas, de integración y de carga."),
  p("Este informe presenta el resultado final. Primero se plantean los objetivos y la metodología de trabajo; luego se describen la arquitectura, el modelo de datos, las funciones del sistema, los controles de seguridad, la estrategia de continuidad y el diseño de la red del hotel. Por último, se exponen los resultados de la verificación, las limitaciones que persisten y las conclusiones."),
);

// Objetivos
c.push(
  h1("Objetivos"),
  h2("Objetivo general"),
  p("Diseñar, implementar y verificar una arquitectura híbrida en la nube para el sistema del Hotel Soluna que elimine la dependencia de una sola computadora, proteja la información de huéspedes y pagos, y permita al hotel seguir operando ante una falla de la nube o del enlace a Internet."),
  h2("Objetivos específicos"),
  vineta("Construir una API con control de acceso por roles y una base de datos que impida la sobreventa de habitaciones aun con solicitudes simultáneas."),
  vineta("Desplegar el sistema en servicios administrados de nube y, en paralelo, en un prototipo de contenedores que demuestre réplicas, balanceo y aislamiento de redes."),
  vineta("Integrar los servicios externos de un hotel (pasarela de pago, facturación electrónica y agencia de viajes en línea) con controles que reduzcan el riesgo sobre los datos de tarjetas."),
  vineta("Establecer respaldos verificados y un procedimiento de contingencia con objetivos medibles de recuperación."),
  vineta("Diseñar una red local segmentada por funciones, con telefonía IP, Wi-Fi para huéspedes y personal, y administración segura."),
  vineta("Verificar el sistema mediante pruebas automatizadas, pruebas del despliegue en producción y pruebas de carga."),
);

// Metodología
c.push(
  h1("Metodología"),
  p("El trabajo se organizó en bloques incrementales, cada uno con un entregable funcional que el bloque siguiente ampliaba sin rehacer lo anterior (ver Tabla 1). Este enfoque permitió que el sistema estuviera en funcionamiento desde las primeras semanas y que cada decisión de diseño se validara con código en ejecución antes de construir sobre ella."),
  ...tabla("Bloques de trabajo del proyecto", ["Bloque", "Alcance", "Entregable principal"], [
    ["1", "Base de datos y API con roles", "Esquema en PostgreSQL 17, API en FastAPI, autenticación y regla contra la sobreventa"],
    ["2", "Infraestructura en contenedores", "Nginx con HTTPS, tres réplicas de la API, límites de solicitudes e interfaz web"],
    ["3", "Servicios externos", "Simulador de pasarela de pago, Hacienda y agencia de viajes en línea (OTA), y correo"],
    ["Nube", "Despliegue en servicios administrados", "Supabase, Vercel y Brevo, en cinco fases con una prueba integral al final"],
    ["4", "Continuidad y capacidad", "Respaldos verificados, nodo de contingencia, simulacro y prueba de carga"],
    ["5", "Red del hotel", "Diseño en Cisco Packet Tracer 9.0.1 con configuraciones, guía de armado y pruebas"],
    ["6", "Documentación de arquitectura", "Diagramas de arquitectura, despliegue, flujos, modelo de datos y red"],
  ], [1100, 3000, 5260], "Además de los bloques, se desarrollaron las funciones de operación diaria del hotel (recepción, tablero de habitaciones, comunicación con huéspedes, cuenta de consumos, pagos con comprobante y tareas automáticas), que se describen en la sección Funciones del sistema."),
  p("El código se mantuvo en un repositorio de GitHub. Cada cambio se integró mediante una solicitud de integración (*pull request*), de las cuales se fusionaron 25 a lo largo del proyecto, y cada una generó en Vercel un despliegue de vista previa aislado antes de llegar a producción. Las pruebas automatizadas se ejecutan contra una instancia real de PostgreSQL creada con los mismos scripts del esquema, y no contra simulaciones de la base, de modo que verifican también las restricciones, los privilegios y la concurrencia que impone el motor."),
);

// Arquitectura
c.push(
  h1("Arquitectura de la solución"),
  h2("Modelo de servicio"),
  p("Cada componente se ubicó en el modelo de servicio que corresponde a lo que administra el proveedor y a lo que queda bajo la responsabilidad del hotel, según la definición del Instituto Nacional de Estándares y Tecnología de los Estados Unidos (Mell y Grance, 2011). La Tabla 2 resume esa asignación para las dos formas en que existe el sistema."),
  ...tabla("Componentes del sistema y modelo de servicio", ["Componente", "En contenedores", "En la nube", "Modelo"], [
    ["Sitio web", "Nginx sirve los archivos", "Red de distribución de Vercel", "PaaS"],
    ["API", "Tres contenedores detrás de Nginx", "Funciones de Vercel en Python", "FaaS"],
    ["Base de datos", "PostgreSQL 17 en un contenedor", "PostgreSQL 17 administrado en Supabase", "DBaaS"],
    ["Pasarela, Hacienda y OTA", "Contenedor con estado en memoria", "Funciones de Vercel con estado en Supabase", "FaaS"],
    ["Correo", "Mailpit (no sale de la máquina)", "Brevo por SMTP con TLS", "SaaS"],
    ["Código y despliegue", "Construcción local", "GitHub con la integración de Vercel", "PaaS"],
  ], [2000, 2550, 3260, 1550], "PaaS = plataforma como servicio; FaaS = funciones como servicio; DBaaS = base de datos como servicio; SaaS = software como servicio."),
  p("La consecuencia práctica es un cambio en la responsabilidad compartida. El sistema operativo, los parches, los certificados, el balanceo y la capacidad pasan al proveedor; el hotel conserva la configuración, los datos, las identidades y los secretos. La Figura 1 integra en una sola vista a los clientes, los servicios de nube, los proveedores y la red local del hotel."),
  ...figura("Arquitectura final del sistema", "arquitectura-final.png", "Los usuarios llegan por Internet al sitio y a la API en Vercel, que usan la base de datos en Supabase y envían correo por Brevo. La red del hotel, segmentada por VLAN, aloja el nodo de contingencia. Las líneas de datos indican el sentido de cada flujo."),
  h2("Prototipo en contenedores"),
  p("El prototipo reproduce en una sola máquina la infraestructura que el equipo tendría que administrar. Nginx recibe todo el tráfico por HTTPS con TLS 1.2 o 1.3, redirige HTTP a HTTPS, reparte las solicitudes entre tres réplicas de la API y, si una falla, reintenta en otra. También limita los intentos de inicio de sesión y de pago por dirección IP y agrega cabeceras de seguridad. La base de datos vive en una red interna sin puertos publicados, y los secretos llegan a los contenedores como archivos, nunca como variables visibles. Este prototipo existe porque, en la nube, conceptos como las réplicas y el balanceo quedan ocultos detrás del proveedor; en contenedores pueden demostrarse: al detener una réplica el servicio sigue respondiendo, y la API puede escalar a cinco réplicas sin reiniciar Nginx."),
  h2("Despliegue en la nube"),
  p("El traslado a funciones sin servidor exigió varias decisiones de diseño. Como cada solicitud puede atenderla una instancia distinta, nada que deba sobrevivir a una solicitud se guarda en memoria: el simulador de servicios externos, que en contenedores conserva los tokens de pago en memoria, en la nube los guarda en la base y los consume con una sola sentencia atómica, de modo que dos cobros simultáneos no pueden usar el mismo token. Para no agotar las conexiones de PostgreSQL con cientos de instancias, la API y el simulador se conectan a través del *pooler* de Supabase en modo transacción."),
  p("El sitio reenvía las rutas de la API y de la pasarela a sus respectivos servicios, de manera que el navegador solo se comunica con un dominio. Así, la política de seguridad de contenido admite únicamente conexiones al propio sitio y no es necesario habilitar el intercambio de recursos entre orígenes. La API y el simulador se ejecutan en Washington, D. C., en la misma región de la base de datos, lo que mantiene corta la distancia de cada consulta."),
  p("Las tareas automáticas de la base cancelan reservas sin que intervenga la API, pero la base no conoce el servidor de correo ni debe guardar sus claves. Por eso cada tarea deja un aviso en una tabla, dentro de la misma transacción que cancela la reserva, y la base solicita a la API que lo redacte y lo envíe. Se trata de una variante del patrón de bandeja de salida (*outbox*): el aviso no se pierde aunque el correo falle, solo una instancia lo toma aunque haya varias en ejecución, y se reintenta hasta cinco veces."),
);

// Datos
c.push(
  h1("Diseño de los datos"),
  p("La base de datos tiene 17 tablas en PostgreSQL 17 (ver Figura 2). La tabla de reservas ocupa el centro del modelo: de ella dependen los pagos, las facturas, los comprobantes, los consumos, las solicitudes de los huéspedes y los avisos por correo. En Supabase, los datos del hotel viven en un esquema propio, distinto del esquema público que la plataforma expone como API, y el simulador de servicios externos usa otro esquema con su propio usuario, sin acceso a los datos del hotel."),
  ...figura("Modelo relacional de la base de datos", "modelo-relacional.png", "Cada tabla muestra sus columnas, tipos, llaves primarias y llaves foráneas tal como están definidas en PostgreSQL."),
  p("Las reglas que no deben depender de quién escribe en la base se implementaron en la propia base y no solo en la API. La más importante es una restricción de exclusión que impide que dos reservas activas de la misma habitación se traslapen en el tiempo; como la verifica el motor, se cumple incluso cuando dos personas intentan reservar a la vez. Otras restricciones garantizan, por ejemplo, que haya una sola solicitud abierta por reserva, un solo comprobante en revisión por reserva y una sola nota de crédito por factura."),
  p("El acceso sigue el principio de privilegio mínimo. La API se conecta con un usuario que puede leer y escribir lo necesario, pero no puede borrar reservas, alterar la bitácora, modificar pagos ni cambiar los montos de una factura; los respaldos usan un usuario de solo lectura. Los cargos, pagos y facturas no se borran ni se editan: un error se corrige con una anulación que deja constancia de quién, cuándo y por qué. Finalmente, todas las llaves foráneas tienen un índice, porque sin él buscar por esa columna o borrar la fila referenciada obliga a recorrer la tabla completa (PostgreSQL Global Development Group, s. f.); una prueba automatizada revisa el catálogo para que ninguna tabla nueva omita ese índice."),
);

// Funciones
c.push(
  h1("Funciones del sistema"),
  p("El sistema cubre el ciclo completo de una estadía, desde la reserva hasta la factura final. La Tabla 3 resume sus módulos y la regla de negocio más relevante de cada uno."),
  ...tabla("Módulos funcionales del sistema", ["Módulo", "Qué resuelve", "Regla destacada"], [
    ["Reservas", "Reservas en línea, por teléfono, en el mostrador y desde la OTA", "Sin sobreventa; precio por temporada; aviso de la OTA firmado"],
    ["Pagos y facturación", "Cobro con tarjeta, SINPE Móvil o transferencia; factura electrónica", "La tarjeta nunca llega al hotel; cobro idempotente"],
    ["Notas de crédito", "Anulación de una factura al cancelar una reserva pagada", "Consecutivo propio (tipo 03) y referencia a la factura"],
    ["Recepción", "Ingreso, salida, cambios de habitación y de fechas", "Bloqueo de filas para evitar dos huéspedes en una habitación"],
    ["Tablero de habitaciones", "Estado de ocupación y limpieza en tiempo real", "Número fijo de consultas, sin importar el volumen"],
    ["Cuenta de la habitación", "Consumos durante la estadía y factura final", "Cargos inmutables; anulación con motivo"],
    ["Solicitudes de huéspedes", "Comunicación entre huéspedes y personal", "Solo escribe el titular durante su estadía"],
    ["Tareas automáticas", "Liberación de no presentados, vencimiento de reservas sin pagar, avisos y mantenimiento", "Ejecución en la base con `pg_cron`; misma función que el botón manual"],
  ], [2100, 3700, 3560]),
  p("El flujo de pago concentra buena parte de las decisiones de seguridad (ver Figura 3). El número de la tarjeta viaja del navegador a la pasarela, que devuelve un token de un solo uso; la API solo recibe ese token y la base guarda únicamente la marca y los últimos cuatro dígitos. Esta separación reduce el alcance de los controles exigidos para los datos de tarjetas, porque el sistema del hotel nunca procesa ni almacena el número completo (PCI Security Standards Council, 2022). Cada cobro lleva una llave de idempotencia, de modo que un reintento tras un corte de conexión no cobra dos veces."),
  ...figura("Flujos de pago con tarjeta, con comprobante y de cancelación", "flujo-pago.png", "La cancelación de una reserva pagada reembolsa el dinero y emite una nota de crédito electrónica que anula la factura, en lugar de borrarla."),
  p("Las reglas que dependen del paso del tiempo no pueden vivir en funciones que solo se ejecutan cuando llega una solicitud. Por eso, en la nube, `pg_cron` ejecuta en la base siete tareas programadas: libera cada hora las reservas cuya garantía venció sin que el huésped llegara, cancela las reservas en línea que no se pagaron en 24 horas, envía los avisos pendientes cada 15 minutos, vigila el tamaño de la base, aplica la retención de datos y mantiene el historial simulado de huéspedes que da vida a la demostración. Los botones de recepción llaman a las mismas funciones, de modo que el proceso automático y el manual no pueden divergir."),
);

// Seguridad
c.push(
  h1("Seguridad"),
  p("Los controles se diseñaron por capas, de manera que la falla de uno no deje expuesto al sistema. La Tabla 4 relaciona las principales amenazas con los controles implementados."),
  ...tabla("Amenazas y controles implementados", ["Amenaza", "Control"], [
    ["Robo de datos de tarjeta", "Tokenización en la pasarela; la base guarda solo la marca y los últimos cuatro dígitos"],
    ["Cobro duplicado", "Llave de idempotencia, token de un solo uso y bloqueo de la reserva durante el pago"],
    ["Robo o adivinación de contraseñas", "Argon2id, mensajes de error genéricos y bloqueo de la cuenta tras cinco intentos fallidos"],
    ["Acceso indebido a funciones", "Sesiones JWT de 30 minutos y permisos por rol en cada ruta"],
    ["Aviso falso de la agencia de viajes", "Firma HMAC-SHA256 del cuerpo y de la fecha, con tolerancia de cinco minutos (Krawczyk et al., 1997)"],
    ["Acceso a datos ajenos", "Usuarios de base de datos con privilegios mínimos por esquema"],
    ["Intercepción de datos", "TLS en todos los tramos, con verificación de certificado"],
    ["Exposición de secretos", "Variables sensibles del proveedor y archivos de secretos; nada en el repositorio"],
    ["Ataques desde el navegador", "Política de seguridad de contenido, HSTS, prohibición de marcos y datos insertados siempre como texto"],
    ["Rebotes que dañan al remitente", "No se envía correo a dominios reservados para pruebas (Eastlake y Panitz, 1999)"],
  ], [3300, 6060]),
  p("La protección de datos personales también orientó la retención de la información. La bitácora se conserva 365 días, el mínimo de doce meses que exige la norma PCI DSS para los registros de auditoría (PCI Security Standards Council, 2022); las conversaciones resueltas con los huéspedes se eliminan a los 90 días, porque contienen datos personales que solo se justifican mientras pueda existir un reclamo sobre la estadía, en concordancia con la Ley N.º 8968 (Asamblea Legislativa de la República de Costa Rica, 2011)."),
);

// Continuidad
c.push(
  h1("Continuidad del negocio"),
  p("La base de datos en la nube reside en una sola región y el plan gratuito de Supabase no ofrece restauración a un punto en el tiempo. Para cubrir ese riesgo, la computadora del hotel cumple dos funciones. La primera es guardar copias: cada seis horas, un contenedor respalda el esquema del hotel con un usuario de solo lectura, valida cada copia antes de aceptarla, la registra con su huella SHA-256 y conserva las de los últimos siete días. La segunda es servir de nodo de contingencia: si la nube o Internet fallan, restaura la copia más reciente en la base local y el hotel sigue operando dentro de su propia red, sin necesidad de Internet."),
  p("El procedimiento incluye un simulacro que respalda, restaura en una base aparte, compara los conteos con la nube y elimina la copia de prueba, sin interrumpir la operación; así, los respaldos se prueban de forma periódica y no solo el día de la falla. Al regresar a la nube, el nodo genera un reporte de las reservas creadas o modificadas durante la contingencia para conciliarlas. La Tabla 5 presenta los objetivos de recuperación."),
  ...tabla("Objetivos de recuperación ante una falla de la nube", ["Indicador", "Objetivo", "Resultado en las pruebas"], [
    ["RPO (datos que pueden perderse)", "Hasta 6 horas, el intervalo entre respaldos", "Cada restauración informa la antigüedad de la copia"],
    ["RTO (tiempo para volver a operar)", "Menos de 5 minutos", "Unos 20 segundos con los datos de demostración"],
    ["Duración del simulacro", "Sin interrumpir la operación", "Menos de 10 segundos"],
  ], [3000, 3100, 3260], "RPO = objetivo de punto de recuperación; RTO = objetivo de tiempo de recuperación. Reducir el intervalo de respaldo baja el RPO, pero aumenta las conexiones contra un plan gratuito con pocas disponibles."),
);

// Red
c.push(
  h1("Red del hotel"),
  p("La red local se diseñó en Cisco Packet Tracer 9.0.1 con unos 45 equipos, distribuidos entre la recepción, el cuarto de comunicaciones y los tres pisos de habitaciones (ver Figura 4). Un switch de núcleo de capa 3 actúa como gateway de cada VLAN, entrega direcciones por DHCP y aplica las listas de control de acceso que separan el tráfico; un router de borde traduce las direcciones privadas a la dirección pública y filtra lo que entra desde Internet. Cada switch de acceso se conecta al núcleo con dos cables agregados mediante EtherChannel, de modo que la pérdida de un cable no interrumpe el servicio."),
  ...figura("Topología de la red del hotel", "red-hotel.png", "El nodo de contingencia se ubica en la VLAN de servidores, accesible para recepción y el personal si la nube no responde."),
  p("La segmentación responde a la función de cada grupo de equipos (ver Tabla 6). Las cajas del restaurante y del bar solo pueden consultar el DNS público y conectarse por HTTPS a la nube, lo que limita el alcance de una eventual intrusión sobre los puntos de venta. Los huéspedes llegan a Internet pero a ningún equipo del hotel, y la red se administra únicamente por SSH desde la VLAN de administración. La VLAN de huéspedes usa una red /22 porque 46 habitaciones con dos o tres equipos cada una superan las 254 direcciones de una red /24."),
  ...tabla("VLAN de la red del hotel", ["VLAN", "Nombre", "Red", "Uso y restricción principal"], [
    ["10", "Recepción", "192.168.10.0/24", "Equipos de recepción e impresora; sin acceso a administración ni cajas"],
    ["20", "Administración", "192.168.20.0/24", "Gerencia y TI; única VLAN que administra la red"],
    ["30", "Puntos de venta", "192.168.30.0/24", "Cajas; solo DNS público y HTTPS hacia la nube"],
    ["40", "Servidores", "192.168.40.0/24", "Nodo de contingencia, respaldos y servicios internos"],
    ["50", "Personal Wi-Fi", "192.168.50.0/24", "Tabletas de limpieza y mantenimiento"],
    ["60", "Voz", "192.168.60.0/24", "Teléfonos IP y central telefónica"],
    ["70", "Seguridad", "192.168.70.0/24", "Cámaras; solo hacia el servidor de respaldos"],
    ["80", "Huéspedes", "172.16.0.0/22", "Wi-Fi y tomas de las habitaciones; solo Internet"],
    ["99", "Gestión", "192.168.99.0/24", "Administración de los switches"],
  ], [900, 1800, 2100, 4560]),
);

// Verificación
c.push(
  h1("Verificación y resultados"),
  h2("Pruebas automatizadas"),
  p("El sistema cuenta con 238 pruebas automatizadas que se ejecutan contra una instancia real de PostgreSQL y contra el simulador de servicios externos en ejecución. En la base de contenedores se aprueban 237 y se omite una, que revisa una función exclusiva de Supabase. Las pruebas verifican comportamientos y no detalles internos: qué responde la API, qué queda en la base y qué correo recibiría el huésped. Cuando una regla depende de la concurrencia, la prueba la provoca de verdad; por ejemplo, diez solicitudes simultáneas contra dos procesos de la API intentan reservar la misma habitación, y solo una lo consigue."),
  h2("Prueba del despliegue en producción"),
  p("Una prueba integral recorre el sistema desplegado como lo haría un huésped: sitio y cabeceras, salud de la API y de la base, catálogo, reserva, pago aprobado y rechazado, factura aceptada, pago repetido, cancelación con reembolso y protección del panel del simulador. En su ejecución del 18 de noviembre de 2026 aprobó las 19 comprobaciones, con una mediana de 227 ms y un máximo de 605 ms por paso. Adicionalmente, entre el 30 de noviembre y el 6 de diciembre de 2026 las tareas programadas en la base se ejecutaron cerca de 1100 veces sin una sola falla, y el asesor de seguridad de Supabase no reportó hallazgos."),
  h2("Prueba de carga"),
  p("La prueba de carga combinó visitantes anónimos, clientes que reservan y cancelan, y un monitor que registra qué instancia atendió cada solicitud. Sus resultados se presentan en la Tabla 7."),
  ...tabla("Resultados de la prueba de carga del 18 de noviembre de 2026", ["Destino", "Usuarios y duración", "Solicitudes", "Fallas", "Mediana", "Máximo", "Instancias"], [
    ["Vercel (producción)", "10 por 40 s", "180", "0", "120 ms", "640 ms", "3, creadas por la plataforma"],
    ["Docker, 3 réplicas", "20 por 30 s", "245", "0", "9 ms", "59 ms", "3, con 40 %, 30 % y 30 %"],
    ["Docker, 5 réplicas", "30 por 30 s", "No registrado", "0", "No registrado", "No registrado", "5, entre 13 % y 26 % cada una"],
  ], [1700, 1300, 1150, 800, 1100, 1100, 2210], "Las cifras no comparan la velocidad de las plataformas: en Docker, el generador de carga y el sistema comparten la máquina, mientras que en Vercel cada solicitud cruza Internet. Lo que muestran es el modelo de escalado de cada una."),
  p("Los resultados confirman los dos modelos de escalado. En contenedores, la capacidad se agrega a mano con más réplicas y Nginx las reparte de forma equilibrada; en Vercel, la plataforma decide cuántas instancias ejecutar según la demanda, sin intervención del hotel. En ninguno de los casos se registraron fallas."),
);

// Limitaciones
c.push(
  h1("Limitaciones"),
  p("La solución conserva limitaciones que conviene declarar. La base de datos reside en una sola región y la API se ejecuta en una sola región de cómputo; una caída regional afectaría al servicio, mitigada solo en parte por el nodo de contingencia. Los planes gratuitos imponen restricciones: Vercel Hobby es de uso no comercial, Supabase pausa los proyectos sin actividad y pasa la base a solo lectura al superar los 500 MB (Supabase, s. f.), y Brevo limita el envío a 300 correos diarios. Los límites de solicitudes por dirección IP que Nginx aplica en contenedores no se replicaron en Vercel, donde requerirían su servicio de *firewall*; la API conserva, en cambio, el bloqueo de cuentas por intentos fallidos."),
  p("Por otra parte, la pasarela de pago, Hacienda y la agencia de viajes se representan con un simulador, aunque con las mismas garantías de autenticación, idempotencia y firma que exigiría un proveedor real. La conciliación tras una contingencia es manual, porque sincronizar dos bases que aceptaron escrituras a la vez exigiría resolver conflictos fuera del alcance del prototipo. En la red, Packet Tracer no simula el portal cautivo ni el aislamiento de clientes que usaría un Wi-Fi de huéspedes real."),
);

// Conclusiones
c.push(
  h1("Conclusiones"),
  p("El proyecto cumplió su objetivo general. La arquitectura híbrida elimina el punto único de falla que representaba la computadora de recepción: el sitio, la API y la base de datos operan en servicios administrados que el proveedor replica y mantiene, y el hotel conserva un nodo local capaz de retomar la operación en unos 20 segundos a partir de respaldos verificados. El mismo código funciona en la nube y en contenedores, lo que evita la dependencia de un proveedor y permitió demostrar de forma tangible conceptos que la nube oculta."),
  p("Las decisiones de mayor impacto fueron ubicar las reglas críticas en la base de datos, donde se cumplen aun ante solicitudes simultáneas; separar los datos de tarjetas del sistema del hotel mediante tokenización; y ejecutar en la base las tareas que dependen del tiempo, para que no requieran una solicitud que las active. La verificación automatizada, ejecutada contra componentes reales y no contra simulaciones de la base, dio confianza para evolucionar el sistema durante todo el proyecto sin degradar lo ya construido."),
  p("Como trabajo futuro se recomienda adoptar planes de pago con réplicas en otra región y restauración a un punto en el tiempo, activar el *firewall* de Vercel para limitar solicitudes por dirección IP, integrar proveedores reales de pago y de facturación electrónica, automatizar la conciliación posterior a una contingencia e implementar físicamente la red diseñada."),
);

// Referencias (APA 7, orden alfabético, sangría francesa)
c.push(
  centrado("Referencias", { bold: true }, true),
  referencia("Asamblea Legislativa de la República de Costa Rica. (2011). *Ley de protección de la persona frente al tratamiento de sus datos personales* (Ley N.º 8968)."),
  referencia("Eastlake, D., III, y Panitz, A. (1999). *Reserved top level DNS names* (RFC 2606). Internet Engineering Task Force. https://doi.org/10.17487/RFC2606"),
  referencia("Krawczyk, H., Bellare, M., y Canetti, R. (1997). *HMAC: Keyed-hashing for message authentication* (RFC 2104). Internet Engineering Task Force. https://doi.org/10.17487/RFC2104"),
  referencia("Mell, P., y Grance, T. (2011). *The NIST definition of cloud computing* (NIST Special Publication 800-145). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-145"),
  referencia("PCI Security Standards Council. (2022). *Payment Card Industry Data Security Standard: Requirements and testing procedures* (Version 4.0). https://www.pcisecuritystandards.org"),
  referencia("PostgreSQL Global Development Group. (s. f.). Constraints. En *PostgreSQL 17 documentation* (sección 5.5). Recuperado el 12 de diciembre de 2026, de https://www.postgresql.org/docs/17/ddl-constraints.html"),
  referencia("Supabase. (s. f.). *Understanding database and disk size*. Recuperado el 21 de noviembre de 2026, de https://supabase.com/docs/guides/platform/database-size"),
);

// ---------- Documento ----------
const titulo = (size, extra) => ({ run: { font: FUENTE, size, bold: true, ...extra.run }, paragraph: { spacing: { before: 0, after: 0, line: DOBLE }, keepNext: true, ...extra.paragraph } });
const doc = new Document({
  creator: "Equipo Hotel Soluna",
  title: TITULO,
  styles: {
    default: { document: { run: { font: FUENTE, size: TAM } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...titulo(TAM, { paragraph: { alignment: AlignmentType.CENTER, outlineLevel: 0 } }) },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...titulo(TAM, { paragraph: { outlineLevel: 1 } }) },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, ...titulo(TAM, { run: { italics: true }, paragraph: { outlineLevel: 2 } }) },
    ],
  },
  numbering: {
    config: [{ reference: "vinetas", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] }],
  },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT] })] })] }) },
    children: c,
  }],
});

Packer.toBuffer(doc).then((b) => { fs.writeFileSync(salida, b); console.log("ok", salida, `${numTabla} tablas, ${numFigura} figuras`); });
