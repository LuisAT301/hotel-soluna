# Guía del código del Hotel Soluna

Esta guía explica cómo está organizado el programa por dentro: qué hace cada parte, cómo viaja una solicitud
desde el navegador hasta la base de datos y en qué lugar vive cada regla del negocio. Está pensada para quien
necesite leer, defender o modificar el código. El README explica cómo ejecutar el sistema;
[`arquitectura-nube.md`](arquitectura-nube.md) justifica las decisiones de despliegue, y los diagramas de
[`diagramas/`](diagramas/) muestran la arquitectura, el despliegue, el ciclo de la reserva, el flujo de pago y
las tareas automáticas.

Cada archivo empieza con un comentario que explica su propósito, y cada función tiene un texto de
documentación (*docstring* en Python, comentario `/** ... */` en JavaScript, comentario `--` en SQL) que
describe qué hace, qué recibe y qué casos considera. Esta guía no repite esos detalles: ofrece el mapa para
saber dónde buscarlos.

## 1. Las cuatro piezas del sistema

| Pieza | Carpeta | Tecnología | Qué hace |
|---|---|---|---|
| Sitio web | `web/` | HTML, CSS y JavaScript sin bibliotecas | Página pública, reservas de los clientes y panel del personal |
| API | `api/` | Python 3.13, FastAPI, SQLAlchemy 2 | Toda la lógica: permisos, reservas, pagos, facturas, correos |
| Base de datos | `db/init/` y `supabase/migrations/` | PostgreSQL 17 | Datos, reglas que no pueden fallar y tareas automáticas |
| Simulador | `simulador/` | Python, FastAPI | Imita a tres empresas externas: pasarela de pago, Hacienda y la agencia de viajes (OTA) |

Alrededor de esas piezas hay infraestructura: `nginx/` (HTTPS y balanceo en Docker), `respaldo/` y
`contingencia.sh` (copias de la nube y nodo local, bloque 4), `carga/` (prueba de carga), `pruebas-nube/`
(prueba de punta a punta contra Vercel), `red/` (red del hotel en Packet Tracer, bloque 5) y
`docs/herramientas/` (generador de los diagramas del bloque 6).

## 2. La API por capas

Una solicitud atraviesa siempre las mismas capas, cada una en su propio archivo de `api/app/`:

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Punto de entrada | `main.py` | Crea la aplicación, conecta los catorce grupos de rutas y agrega la cabecera `X-Replica` |
| Rutas | `routers/*.py` | Una función por ruta: valida el caso, aplica la regla de negocio y arma la respuesta |
| Permisos | `dependencias.py` | `usuario_actual` (lee el token), `requiere_rol` (exige un rol) y `registrar` (bitácora) |
| Formatos | `esquemas.py` | Clases de Pydantic: qué datos entran (validados, error 422 si no cumplen) y qué datos salen |
| Tablas | `modelos.py` | Clases de SQLAlchemy que representan las tablas, con sus relaciones y columnas calculadas |
| Conexión | `db.py` | Motor de la base y `obtener_sesion`, que da a cada solicitud su propia sesión y la cierra al final |
| Servicios | `facturacion.py`, `correo.py`, `servicios_externos.py`, `seguridad.py` | Factura y nota de crédito, envío de correos, llamadas al simulador, contraseñas y tokens |
| Configuración | `config.py` | Lee las variables de entorno y los secretos; si falta uno obligatorio, la API no arranca |

Las rutas están agrupadas por tema:

| Archivo | Tema |
|---|---|
| `auth.py` | Registro de clientes e inicio de sesión, con bloqueo temporal tras varios intentos fallidos |
| `usuarios.py` | Cuentas del personal (gerencia) |
| `habitaciones.py` | Catálogo y estado de limpieza |
| `reservas.py` | Disponibilidad, creación, consulta y cancelación (con reembolso y nota de crédito) |
| `pagos.py` | Pago con tarjeta y consulta de la factura |
| `comprobantes.py` | Pago por SINPE Móvil o transferencia que revisa recepción |
| `gestion.py` | Panel de recepción: tablero, búsqueda, ingreso, salida, cambios, liberar y vencer reservas |
| `cuentas.py` | Cuenta de la habitación: consumos, pagos en caja y catálogo de servicios |
| `solicitudes.py` | Chat entre huéspedes alojados y el personal |
| `resenas.py` | Reseñas verificadas |
| `ota.py` | Avisos firmados de la agencia de viajes |
| `publico.py` | Datos del sitio y suscripciones |
| `avisos.py` | Correos de las tareas automáticas de la base |
| `sistema.py` | Salud del servicio y bitácora |

## 3. Recorrido de una solicitud: pagar una reserva con tarjeta

El pago reúne casi todas las capas, por eso sirve de ejemplo. El diagrama `flujo-pago` muestra la misma
secuencia.

1. **Navegador** (`web/app.js`, `abrirPago` y `pagar`). El formulario envía la tarjeta directamente a la pasarela
   (`/pasarela/tokens`) y recibe un token de un solo uso. La API nunca ve el número de la tarjeta.
2. **Navegador a la API.** La función `api()` de `app.js` envía `POST /api/reservas/{codigo}/pago` con el token
   y la cabecera `Authorization`.
3. **Entrada.** FastAPI valida el cuerpo con `SolicitudPago` (`esquemas.py`): si el token no tiene el formato
   esperado, responde 422 sin ejecutar nada más. Antes de la función, `usuario_actual` (`dependencias.py`)
   verifica la sesión y `obtener_sesion` (`db.py`) abre la sesión de la base.
4. **Regla de negocio** (`routers/pagos.py`, `pagar`). `buscar_reserva` bloquea la fila de la reserva
   (`SELECT ... FOR UPDATE`): si llegan dos pagos a la vez, el segundo espera y luego ve la reserva ya pagada.
   Comprueba el estado, cobra con `servicios_externos.cobrar` y, si se aprueba, confirma la reserva, crea la
   factura (`facturacion.crear`) y deja constancia en la bitácora (`registrar`), todo en una sola transacción.
5. **Después de confirmar.** Envía la factura a Hacienda (`facturacion.enviar_a_hacienda`); si Hacienda no
   responde, la factura queda pendiente y se reenvía más tarde, sin perder el pago. Programa el correo de
   confirmación (`correo.programar`).
6. **Salida.** La respuesta se arma con `PagoSalida`, que define exactamente qué campos se devuelven.

Los errores siguen una convención: 401 sin sesión, 403 sin permiso, 404 si el recurso no existe o es ajeno
(se responde igual en ambos casos para no revelar qué existe), 409 si el estado no permite la acción, 422 si
los datos no son válidos y 503 si un servicio externo no responde.

## 4. Dónde vive cada regla

Una regla que no puede fallar nunca, ni siquiera con dos solicitudes simultáneas en réplicas distintas, vive
en la base de datos. Las demás viven en la API, que además las explica con mensajes legibles.

| Regla | Dónde se aplica |
|---|---|
| Una habitación no se reserva dos veces en las mismas fechas | Base: restricción `sin_traslape` (`db/init/01_esquema.sql`) |
| Cada rol solo hace lo suyo | API: `requiere_rol` en cada ruta. Base: permisos mínimos del usuario `app_hotel` (`GRANT` en cada archivo SQL) |
| Nada se borra: reservas, pagos, facturas, cargos y bitácora | Base: `app_hotel` no tiene permiso `DELETE`; los errores se corrigen con anulaciones |
| Precio por temporada | API: `calcular_total` (`reservas.py`) |
| Garantía de las reservas que se pagan al llegar | API: `garantia_hasta` (`reservas.py`). Base: `liberar_no_presentados()` (`db/init/14`) |
| Plazo de pago de las reservas en línea | API: `plazo_pago` (`reservas.py`). Base: `plazo_pago()` y `vencer_reservas_sin_pago()` (`db/init/14`) |
| Un comprobante en revisión por reserva y número único | Base: índices únicos parciales (`db/init/13_comprobantes.sql`) |
| Una nota de crédito por factura | Base: índice único y restricción de referencia (`db/init/15_notas_credito.sql`) |
| Una reseña por estadía, solo con el ingreso registrado | Base: `UNIQUE (reserva_id)`. API: reglas de `resenas.py` |
| Montos exactos | API: `Decimal` en todo cálculo de dinero, nunca `float`; IVA con redondeo comercial (`facturacion.impuesto_de`) |
| Fechas en hora de Costa Rica | API: `config.ZONA_HORARIA` y `hoy()`. Base: `AT TIME ZONE 'America/Costa_Rica'` |

Cuando una regla existe a la vez en la API y en la base (la garantía y el plazo de pago), el comentario de
cada lado nombra al otro: si cambia uno, debe cambiar el otro. Las pruebas comprueban que ambos coincidan.

## 5. La base de datos

**Dos versiones del mismo esquema.** `db/init/` crea la base local de Docker en el esquema `public`, en orden
numérico (`01` a `16`). `supabase/migrations/` aplica lo mismo en Supabase, en el esquema `hotel`. Cada archivo
de `db/init/` termina con la nota *Si cambia este archivo, actualice también supabase/migrations*. Una migración
ya aplicada en Supabase no se modifica: los cambios van en una migración nueva.

**Funciones que se reemplazan.** Algunas funciones se redefinen en archivos posteriores para agregarles algo.
`mantenimiento()` nace en `08` y la reemplazan `09`, `13` y `14`; `liberar_no_presentados()` nace en `12` y la
reemplaza `14`. La versión vigente es siempre la del archivo de número mayor, y cada archivo lo indica.

**Tablas principales.**

| Tabla | Contenido |
|---|---|
| `usuarios` | Clientes y personal, con el hash Argon2id de la contraseña y el bloqueo por intentos |
| `tipos_habitacion`, `tarifas`, `habitaciones` | Catálogo, precios por temporada y estado de limpieza |
| `reservas` | El centro del sistema: huésped, fechas, canal, estado y total |
| `pagos`, `facturas` | Cobros y reembolsos de la pasarela; facturas, cuentas finales y notas de crédito |
| `comprobantes` | Pagos por SINPE Móvil o transferencia, con la imagen y la revisión de recepción |
| `servicios`, `cargos`, `pagos_caja` | Catálogo de consumos, consumos de cada estadía y pagos en recepción |
| `solicitudes`, `mensajes` | Chat entre huéspedes y personal |
| `resenas`, `suscriptores` | Opiniones verificadas y correos para novedades |
| `avisos_correo` | Correos que dejan las tareas automáticas para que la API los envíe |
| `bitacora` | Quién hizo qué, sobre qué y cuándo; nunca se modifica |

**Índices.** PostgreSQL indexa sola cada llave primaria, pero no las columnas que la referencian. Cada llave
foránea tiene su índice, porque sin él buscar por esa columna o borrar la fila referenciada (un usuario, una
reserva) recorre la tabla hija completa. Los que faltaban están en `16_indices_llaves_foraneas.sql`, y
`api/tests/test_esquema.py` falla si una tabla nueva trae una llave foránea sin índice. Además hay índices para
las búsquedas frecuentes (la bitácora por código de reserva, las solicitudes por reserva y por última
actualización) e índices únicos parciales para reglas de negocio (un comprobante en revisión por reserva).

**Usuarios de la base.** La API usa `app_hotel`, con los permisos mínimos que necesita cada tabla; los
respaldos usan `respaldo`, de solo lectura; el administrador (`postgres`) solo lo usan las migraciones, las
tareas programadas y las pruebas para preparar los datos.

## 6. Tareas automáticas

En Supabase, `pg_cron` ejecuta funciones de la base a horas fijas (ver el diagrama `tareas-automaticas` y la
tabla de la sección *Mantenimiento automático de la base* del README):

- **Reglas de negocio:** liberar las reservas no presentadas y vencer las reservas en línea sin pagar.
- **Correos:** si hay avisos pendientes, la base llama a `POST /api/avisos/enviar` con `pg_net`. La API toma
  cada aviso una sola vez (`FOR UPDATE SKIP LOCKED`), lo redacta (`avisos.redactar`) y anota el resultado.
- **Mantenimiento:** `mantenimiento()` aplica la política de retención para no superar la cuota del plan.
- **Simulación:** el esquema `simulacion` mueve huéspedes ficticios para generar historial.

En Docker no hay `pg_cron`: los botones de recepción ejecutan las mismas funciones.

## 7. El sitio web

`web/index.html` es una sola página con todas las vistas; JavaScript muestra u oculta cada sección según la
sesión y el rol. Los seis archivos de JavaScript se reparten así (el encabezado de `app.js` lo detalla):
`app.js` (base común y vistas del cliente), `gestion.js` (recepción), `tablero.js` (habitaciones),
`solicitudes.js` (chat), `cuenta.js` (cuenta de la habitación) y `comprobantes.js` (pagos con comprobante).

Cuatro funciones de `app.js` se usan en todas partes:

| Función | Para qué |
|---|---|
| `api(ruta, opciones)` | Llama a la API con la sesión y devuelve el JSON, o lanza un error con un mensaje legible |
| `el(etiqueta, atributos, ...hijos)` | Crea un elemento HTML; el texto se inserta siempre como texto, nunca como HTML |
| `tabla(columnas, filas, textoVacio)` | Arma una tabla a partir de una lista de filas |
| `intentar(accion)` | Ejecuta una acción y, si falla, muestra el mensaje de error en lugar de interrumpir la página |

La regla de seguridad del sitio es que ningún dato que llega de la API se inserta con `innerHTML`: así, un
nombre de huésped con código malicioso se muestra como texto y no se ejecuta.

### Configuración de Vercel

Cada proyecto de Vercel tiene su `vercel.json`. JSON no admite comentarios, así que se explican aquí:

| Archivo | Qué configura |
|---|---|
| `api/vercel.json` | La API corre como una función de Python (`app/main.py`) con un máximo de 30 segundos por solicitud. Se excluyen del paquete las pruebas, el Dockerfile y las dependencias de desarrollo, que solo sirven en local |
| `simulador/vercel.json` | Lo mismo para el simulador (`main.py`), sin el Dockerfile ni la caché de Python |
| `web/vercel.json` | Reescrituras: `/api/...` se envía a la API y `/pasarela/tokens` al simulador, de modo que el navegador solo habla con el dominio del sitio y no hace falta CORS. Cabeceras de seguridad para todo el sitio (sin rastreo de tipos MIME, sin marcos, HSTS y sin cámara, micrófono ni ubicación), una política de contenido (CSP) que solo permite scripts y estilos propios, y `Cache-Control: no-store` en las rutas reescritas para que ninguna respuesta con datos personales quede en caché |

## 8. El simulador

`simulador/simulador.py` define las rutas de las tres empresas externas; `simulador/almacen.py` guarda su
estado. Hay dos almacenes con los mismos métodos: `Memoria` (Docker, una sola copia) y `BaseDatos` (Vercel,
esquema `simulador` de Supabase, porque cada solicitud puede llegar a una instancia distinta). La API no sabe
que habla con un simulador: lo trata como a proveedores reales, por HTTPS y con credenciales
(`servicios_externos.py`).

## 9. Las pruebas

`api/tests/conftest.py` prepara el entorno de cada prueba: vacía las tablas, crea las cuentas de demostración,
levanta el simulador real en otro proceso y reemplaza el envío de correos por una lista (`correos`), de modo que
cada prueba puede revisar qué correo se habría enviado. Hay un archivo de pruebas por tema (`test_avisos.py`,
`test_comprobantes.py`, `test_notas_credito.py`...), y cada uno explica al inicio qué comprueba. El README explica cómo ejecutarlas (sección *Pruebas*).

Las pruebas comprueban comportamientos, no detalles internos: qué responde la API, qué queda en la base y qué
correo recibe el huésped. Cuando una regla depende de la concurrencia (sobreventa, pagos simultáneos,
vencimiento con un pago en curso), la prueba la provoca de verdad con conexiones paralelas o filas bloqueadas.

Las fechas de las pruebas se calculan con `hoy()` de `app/routers/reservas.py`, que da la fecha de Costa Rica,
la misma que usa la API. `date.today()` da la fecha del servidor (UTC), que entre las 6 p. m. y la medianoche
de Costa Rica ya va en el día siguiente, y haría fallar las pruebas que dependen del día, aunque el código esté
bien.

## 10. Convenciones

- **Idioma:** código, comentarios, mensajes y documentación en español; los nombres siguen el vocabulario del
  hotel (`reserva`, `huesped`, `habitacion`), sin tildes en los identificadores.
- **Comentarios:** cada archivo explica su propósito al inicio y cada función tiene su documentación. Los
  comentarios explican el porqué; el código ya dice el qué.
- **Bitácora:** toda acción que cambia datos llama a `registrar` con la acción, la entidad y los detalles.
- **Nada se borra:** un error se corrige con una anulación o un registro nuevo que deja rastro.
- **Secretos:** nunca en el código ni en el repositorio; llegan como secretos de Docker o variables cifradas
  de Vercel (`config.py`).
- **Correos:** `correo.programar` los envía después de responder en Docker y antes de responder en Vercel;
  nunca se envían a dominios de prueba (`.test`) con un proveedor real.

## 11. Cómo agregar una función nueva

1. Si necesita datos nuevos, cree `db/init/NN_nombre.sql` con la tabla, sus restricciones y los permisos
   mínimos de `app_hotel`, y la migración equivalente en `supabase/migrations/`.
2. Agregue la clase en `modelos.py` y los formatos de entrada y salida en `esquemas.py`.
3. Escriba la ruta en el archivo de `routers/` que corresponda (o en uno nuevo, conectado en `main.py`), con su
   `requiere_rol` y su `registrar`.
4. Agregue la interfaz en el archivo de `web/` del área correspondiente.
5. Escriba las pruebas en `api/tests/`, incluidos los casos que deben fallar, y ejecútelas.
6. Documente la función en el README y, si cambia la arquitectura, en `arquitectura-nube.md` y los diagramas.
