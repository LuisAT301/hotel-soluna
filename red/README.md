# Red del Hotel Soluna en Cisco Packet Tracer (bloque 5)

El hotel operaba con una red plana: la computadora de la recepción, que además servía la base de datos,
compartía la misma red con las cajas, las cámaras y el Wi-Fi de los huéspedes. Un equipo comprometido en
cualquier punto alcanzaba a todos los demás. Esta red separa cada área en su propia VLAN y controla qué puede
comunicarse con qué. Incluye además Wi-Fi para huéspedes y personal, telefonía IP en recepción y habitaciones, y
enlaces dobles entre el núcleo y cada switch de acceso.

La red local sostiene la arquitectura híbrida del proyecto:

- **Servicios en la nube:** el sitio, la API y la base de datos (Vercel y Supabase) están en Internet. Packet
  Tracer los representa con el servidor `NUBE`.
- **Nodo de contingencia:** el nodo Docker del bloque 4 vive en el hotel, en la VLAN de servidores, y recepción
  y el personal lo usan si la nube no responde.

![Topología de la red del hotel](../docs/diagramas/red-hotel.png)

El diagrama editable está en [`docs/diagramas/red-hotel.drawio`](../docs/diagramas/red-hotel.drawio)
(se abre en https://app.diagrams.net).

Para armarla, la vista [`docs/diagramas/red-packet-tracer.png`](../docs/diagramas/red-packet-tracer.png) muestra
cómo debe quedar el espacio lógico de Packet Tracer: cada equipo en su área, con su modelo, el puerto en cada
extremo de cada cable, el tipo de cable y el orden de armado numerado.

## Contenido de esta carpeta

| Archivo | Para qué sirve |
|---|---|
| `configuraciones/*.txt` | La configuración completa de cada equipo, lista para pegar en su consola |
| `herramientas/generar_configuraciones.py` | Genera esas configuraciones desde una sola tabla de VLAN y direcciones |
| `herramientas/diagrama.py` | Genera el diagrama en SVG y draw.io |
| `herramientas/vista_packet_tracer.py` | Genera la vista de referencia para armar la red en Packet Tracer |
| `herramientas/guia_word.js` | Genera la guía en Word con los comandos de cada equipo y el resumen de direcciones |
| `Guia-configuracion-Packet-Tracer.docx` | Guía en Word: orden de configuración, comandos por equipo, verificaciones y direccionamiento IP |

**Formato del archivo de Packet Tracer:** el `.pkt` es un formato propietario, así que la topología se arma a
mano siguiendo esta guía (unos 45 equipos). Las configuraciones están escritas para Packet Tracer 9.0.1 y se
pegan en la consola de cada equipo. Si una línea responde `% Invalid input`, anote cuál y en qué equipo para
corregirla; las demás líneas se aplican igual.

## 1. Diseño

### VLAN y direccionamiento

| VLAN | Nombre | Red | Gateway (núcleo) | Direcciones | Quién la usa |
|---|---|---|---|---|---|
| 10 | RECEPCION | 192.168.10.0/24 | 192.168.10.1 | DHCP desde .31 | PC de recepción e impresora (fija .20) |
| 20 | ADMINISTRACION | 192.168.20.0/24 | 192.168.20.1 | DHCP desde .31 | Gerencia y TI (única VLAN que administra la red) |
| 30 | PUNTOS-VENTA | 192.168.30.0/24 | 192.168.30.1 | DHCP desde .31 | Cajas del restaurante y del bar |
| 40 | SERVIDORES | 192.168.40.0/24 | 192.168.40.1 | Fijas | Nodo de contingencia, respaldos y servicios internos |
| 50 | PERSONAL-WIFI | 192.168.50.0/24 | 192.168.50.1 | DHCP desde .31 | Tabletas de limpieza y mantenimiento |
| 60 | VOZ | 192.168.60.0/24 | 192.168.60.1 | DHCP de R-TELEFONIA desde .21 | Teléfonos IP y central telefónica (.2) |
| 70 | SEGURIDAD | 192.168.70.0/24 | 192.168.70.1 | Fijas (.21 a .24) | Cámaras |
| 80 | HUESPEDES | 172.16.0.0/22 | 172.16.0.1 | DHCP desde .31 (unas 990 direcciones) | Wi-Fi de huéspedes y tomas de red de las habitaciones |
| 99 | GESTION | 192.168.99.0/24 | 192.168.99.1 | Fijas | Administración de los switches |
| 666 | SIN-USO | | | | Puertos apagados |
| 999 | NATIVA | | | | VLAN nativa de los troncales (no lleva tráfico) |

La VLAN de huéspedes es una /22 porque cada huésped trae varios equipos: 46 habitaciones con dos o tres
equipos cada una superan las 254 direcciones de una /24.

Enlaces entre equipos de red:

| Enlace | Red | Direcciones |
|---|---|---|
| SW-NUCLEO a R-BORDE | 10.0.0.0/30 | Núcleo .2, borde .1 |
| R-BORDE a R-ISP | 203.0.113.0/30 (dirección pública simulada) | Borde .2, proveedor .1 |
| Internet simulada | 198.51.100.0/24 | R-ISP .1, NUBE .10, DNS-PUBLICO .53 |

### Qué puede comunicarse con qué

Los filtros (ACL) están en el núcleo y revisan lo que entra a cada gateway. La administración (VLAN 20) llega a
todo, porque desde ahí se administra la red; las demás VLAN solo le responden.

| Origen | Puede llegar a | No puede llegar a |
|---|---|---|
| Recepción (10) | Internet y la nube, servidores, teléfonos, tabletas del personal | Administración, cajas, cámaras, gestión, huéspedes |
| Administración (20) | Todo | |
| Cajas (30) | Solo DNS público y HTTPS (443) hacia la nube | Todo lo demás, incluido el resto de Internet (PCI DSS) |
| Personal Wi-Fi (50) | Internet y la nube, nodo de contingencia (web) y DNS interno | El resto de la red interna |
| Voz (60) | Entre teléfonos y la central (misma VLAN), NTP y Syslog | Internet y el resto de la red |
| Cámaras (70) | Servidor de respaldos (grabador) | Internet y el resto de la red |
| Huéspedes (80) | Internet y la nube | Cualquier equipo del hotel |
| Gestión (99) | NTP y Syslog | Todo lo demás |
| Internet | Nada (solo vuelven las respuestas a conexiones iniciadas en el hotel) | Toda la red interna |

### Equipos

| Equipo | Modelo en Packet Tracer | Función |
|---|---|---|
| R-ISP | ISR4331 | Proveedor de Internet (simulado) |
| SW-INTERNET | 2960-24TT | Une al proveedor con la nube y el DNS público |
| NUBE | Server-PT | Representa Vercel y Supabase (sitio y API del hotel) |
| DNS-PUBLICO | Server-PT | DNS de Internet |
| R-BORDE | ISR4331 | NAT, rutas y filtro de entrada desde Internet |
| SW-NUCLEO | 3650-24PS | Núcleo de capa 3: gateways, DHCP, ACL y EtherChannel |
| R-TELEFONIA | 2811 | Central telefónica (Cisco CME) |
| NODO-CONTINGENCIA | Server-PT | Nodo Docker del bloque 4 (web en 192.168.40.10) |
| SERVIDOR-RESPALDOS | Server-PT | Respaldos y grabación de las cámaras |
| SERVIDOR-SERVICIOS | Server-PT | DNS interno, NTP y Syslog |
| SW-RECEPCION, SW-PISO1 a SW-PISO3 | 3560-24PS | Acceso; dan energía PoE a los teléfonos |
| AP-PERSONAL, AP-LOBBY, AP-PISO1 a AP-PISO3 | AccessPoint-PT | Wi-Fi |
| TEL-RECEPCION y TEL-101 a TEL-302 | IP Phone 7960 | Teléfonos |
| PC-RECEPCION-1 y 2, PC-GERENCIA, PC-TI, CAJA-RESTAURANTE, CAJA-BAR | PC-PT | Equipos de trabajo |
| IMPRESORA-RECEPCION | Printer-PT | Impresora |
| CAM-LOBBY y CAM-PISO1 a CAM-PISO3 | Webcam (dispositivo IoT) o PC-PT | Cámaras |
| TABLET-LIMPIEZA, LAPTOP-HUESPED, HUESPED-1 a HUESPED-3 | Tablet PC, Laptop-PT, Smartphone-PT | Clientes inalámbricos |

Los pisos tienen 20, 18 y 8 habitaciones; la topología muestra dos por piso (con su teléfono), que bastan para
probar el diseño. Agregar más habitaciones consiste en repetir los puertos `Fa0/2` y `Fa0/3` de cada switch de
piso.

## 2. Conexiones

Use **cable directo** (Copper Straight-Through) entre equipos de distinto tipo y **cable cruzado** (Copper
Cross-Over) entre switches y entre routers.

| Desde | Puerto | Hasta | Puerto | Cable |
|---|---|---|---|---|
| R-ISP | G0/0/0 | R-BORDE | G0/0/1 | Cruzado |
| R-ISP | G0/0/1 | SW-INTERNET | G0/1 | Directo |
| SW-INTERNET | Fa0/1 | NUBE | Fa0 | Directo |
| SW-INTERNET | Fa0/2 | DNS-PUBLICO | Fa0 | Directo |
| R-BORDE | G0/0/0 | SW-NUCLEO | G1/0/24 | Directo |
| SW-NUCLEO | G1/0/1 y G1/0/2 | SW-RECEPCION | G0/1 y G0/2 | Cruzado (dos cables) |
| SW-NUCLEO | G1/0/3 y G1/0/4 | SW-PISO1 | G0/1 y G0/2 | Cruzado (dos cables) |
| SW-NUCLEO | G1/0/5 y G1/0/6 | SW-PISO2 | G0/1 y G0/2 | Cruzado (dos cables) |
| SW-NUCLEO | G1/0/7 y G1/0/8 | SW-PISO3 | G0/1 y G0/2 | Cruzado (dos cables) |
| SW-NUCLEO | G1/0/10 | NODO-CONTINGENCIA | Fa0 | Directo |
| SW-NUCLEO | G1/0/11 | SERVIDOR-RESPALDOS | Fa0 | Directo |
| SW-NUCLEO | G1/0/12 | SERVIDOR-SERVICIOS | Fa0 | Directo |
| SW-NUCLEO | G1/0/20 | R-TELEFONIA | Fa0/0 | Directo |
| SW-RECEPCION | Fa0/1 | TEL-RECEPCION | Switch | Directo |
| TEL-RECEPCION | PC | PC-RECEPCION-1 | Fa0 | Directo |
| SW-RECEPCION | Fa0/2 | PC-RECEPCION-2 | Fa0 | Directo |
| SW-RECEPCION | Fa0/3 | IMPRESORA-RECEPCION | Fa0 | Directo |
| SW-RECEPCION | Fa0/5 | PC-GERENCIA | Fa0 | Directo |
| SW-RECEPCION | Fa0/6 | PC-TI | Fa0 | Directo |
| SW-RECEPCION | Fa0/8 | CAJA-RESTAURANTE | Fa0 | Directo |
| SW-RECEPCION | Fa0/9 | CAJA-BAR | Fa0 | Directo |
| SW-RECEPCION | Fa0/11 | AP-PERSONAL | Port 0 | Directo |
| SW-RECEPCION | Fa0/12 | AP-LOBBY | Port 0 | Directo |
| SW-RECEPCION | Fa0/14 | CAM-LOBBY | Fa0 | Directo |
| SW-PISOn | Fa0/1 | AP-PISOn | Port 0 | Directo |
| SW-PISOn | Fa0/2 | TEL-n01 | Switch | Directo |
| SW-PISOn | Fa0/3 | TEL-n02 | Switch | Directo |
| SW-PISOn | Fa0/5 | CAM-PISOn | Fa0 | Directo |

## 3. Armado paso a paso

Tenga a mano la vista de armado; sus números naranjas siguen el mismo orden que esta sección.

![Vista de armado en Packet Tracer](../docs/diagramas/red-packet-tracer.png)

### 3.1 Colocar los equipos

1. Agregue los equipos de la tabla de la sección 1 y cámbieles el nombre visible (pestaña Config, campo
   Display Name) para que coincida con el diagrama.
2. **SW-NUCLEO (3650-24PS):** viene sin fuente de poder. En la pestaña Physical, arrastre el módulo
   `AC-POWER-SUPPLY` a su ranura; el switch enciende solo.
3. **Laptop y tableta:** en la pestaña Physical, apague el equipo, quite el módulo de red cableada, instale el
   inalámbrico (`WPC300N` en la laptop) y vuelva a encenderlo. El Smartphone-PT y el Tablet PC ya traen Wi-Fi.
4. Cablee según la sección 2. Los enlaces dobles aparecen en naranja hasta que se configura el EtherChannel.

### 3.2 Configurar los equipos de red

En cada uno, abra la pestaña CLI, responda `no` si pregunta por el diálogo de configuración inicial, escriba
`enable` y `configure terminal`, y pegue el archivo completo de `configuraciones/`. Hágalo en este orden, que es
el del camino desde Internet hacia adentro:

1. `R-ISP.txt`
2. `R-BORDE.txt`
3. `SW-NUCLEO.txt`
4. `SW-RECEPCION.txt`, `SW-PISO1.txt`, `SW-PISO2.txt` y `SW-PISO3.txt`
5. `R-TELEFONIA.txt`

Cada archivo termina con `write memory`, que guarda la configuración. La generación de la llave RSA para SSH
tarda unos segundos; es normal que la consola se detenga ahí un momento.

**Claves de laboratorio:** el modo privilegiado usa `Soluna.Enable26`, y el usuario `admin`, la clave
`Soluna.Admin26`. Son solo para Packet Tracer.

### 3.3 Configurar los servidores

En la pestaña Desktop, IP Configuration, asigne las direcciones fijas; después active los servicios en la
pestaña Services.

| Servidor | IP / máscara | Gateway | DNS | Servicios |
|---|---|---|---|---|
| NUBE | 198.51.100.10 / 255.255.255.0 | 198.51.100.1 | 198.51.100.53 | HTTP y HTTPS encendidos |
| DNS-PUBLICO | 198.51.100.53 / 255.255.255.0 | 198.51.100.1 | 198.51.100.53 | DNS encendido |
| NODO-CONTINGENCIA | 192.168.40.10 / 255.255.255.0 | 192.168.40.1 | 192.168.40.12 | HTTP y HTTPS encendidos |
| SERVIDOR-RESPALDOS | 192.168.40.11 / 255.255.255.0 | 192.168.40.1 | 192.168.40.12 | FTP encendido |
| SERVIDOR-SERVICIOS | 192.168.40.12 / 255.255.255.0 | 192.168.40.1 | 192.168.40.12 | DNS, NTP y Syslog encendidos |

Registros DNS (servicio DNS, tipo A Record):

| Servidor | Nombre | Dirección |
|---|---|---|
| DNS-PUBLICO | `hotel-soluna-web.vercel.app` | 198.51.100.10 |
| DNS-PUBLICO | `hotel-soluna.vercel.app` | 198.51.100.10 |
| SERVIDOR-SERVICIOS | `hotel-soluna-web.vercel.app` | 198.51.100.10 |
| SERVIDOR-SERVICIOS | `hotel-soluna.vercel.app` | 198.51.100.10 |
| SERVIDOR-SERVICIOS | `contingencia.soluna.local` | 192.168.40.10 |
| SERVIDOR-SERVICIOS | `respaldos.soluna.local` | 192.168.40.11 |

Páginas web (servicio HTTP, editar `index.html`): en NUBE, por ejemplo, "Hotel Soluna: sitio en la nube
(Vercel y Supabase)"; en NODO-CONTINGENCIA, "Hotel Soluna: nodo de contingencia (modo local)". Así se distingue
en las pruebas cuál de los dos respondió.

### 3.4 Configurar los equipos finales

- **PC, cajas y tabletas:** IP Configuration en DHCP. Reciben dirección, gateway y DNS del núcleo.
- **IMPRESORA-RECEPCION:** 192.168.10.20 / 255.255.255.0, gateway 192.168.10.1, DNS 192.168.40.12.
- **Cámaras:** dirección fija 192.168.70.21 (lobby), .22, .23 y .24 (pisos 1 a 3), máscara 255.255.255.0 y
  gateway 192.168.70.1.

### 3.5 Wi-Fi

En cada AccessPoint-PT, pestaña Config, Port 1:

| Punto de acceso | SSID | Seguridad | Clave | Canal |
|---|---|---|---|---|
| AP-PERSONAL | `Soluna-Personal` | WPA2-PSK, AES | `Personal.Soluna26` | 11 |
| AP-LOBBY | `Soluna-Huespedes` | WPA2-PSK, AES | `Bienvenido.Soluna26` | 1 |
| AP-PISO1 | `Soluna-Huespedes` | WPA2-PSK, AES | `Bienvenido.Soluna26` | 6 |
| AP-PISO2 | `Soluna-Huespedes` | WPA2-PSK, AES | `Bienvenido.Soluna26` | 11 |
| AP-PISO3 | `Soluna-Huespedes` | WPA2-PSK, AES | `Bienvenido.Soluna26` | 1 |

Los canales alternan entre 1, 6 y 11, que no se solapan, para que los puntos de acceso vecinos no se
interfieran. En cada cliente inalámbrico, en Config, Wireless0, escriba el mismo SSID, WPA2-PSK y la clave, y
deje la IP en DHCP. La tableta usa `Soluna-Personal`; la laptop y los teléfonos de los huéspedes, `Soluna-Huespedes`.

### 3.6 Teléfonos

Los teléfonos toman energía del switch (PoE) y dirección de R-TELEFONIA, y se registran solos. La central asigna
las extensiones en el orden en que se registran los teléfonos. Para que coincidan con las habitaciones, conecte
el cable de cada teléfono en este orden: TEL-RECEPCION (100), TEL-101, TEL-102, TEL-201, TEL-202, TEL-301 y
TEL-302.

Si el orden quedó distinto, se corrige en R-TELEFONIA: `show ephone` muestra qué teléfono (por su MAC) tiene
cada extensión, y la asignación se cambia así (ejemplo: que el teléfono 2 tenga la extensión 101, `ephone-dn 2`):

```
configure terminal
ephone 2
 button 1:2
end
```

## 4. Pruebas

Con todo configurado, use Desktop, Command Prompt en cada equipo (`ipconfig`, `ping`) y Desktop, Web Browser.
Los primeros `ping` pueden perder un paquete mientras se resuelven las direcciones MAC; repítalos.

### 4.1 Red y enlaces

| Prueba | Dónde | Resultado esperado |
|---|---|---|
| `show etherchannel summary` | SW-NUCLEO | Po1 a Po4 con `(SU)` y sus dos puertos con `(P)` |
| `show interfaces trunk` | SW-NUCLEO | Po1 a Po4 en troncal, VLAN nativa 999 |
| `show spanning-tree root` | Cualquier switch | La raíz de todas las VLAN es SW-NUCLEO |
| `show ip dhcp binding` | SW-NUCLEO | Las PC, cajas y clientes inalámbricos con dirección |
| `ipconfig` | PC-RECEPCION-1 | 192.168.10.31 en adelante, gateway .1, DNS 192.168.40.12 |
| `ipconfig` | HUESPED-1 | 172.16.0.31 en adelante, gateway 172.16.0.1 |
| `show ip nat translations` | R-BORDE | Después de navegar, traducciones hacia 203.0.113.2 |

### 4.2 Accesos permitidos y bloqueados

| Desde | Prueba | Esperado |
|---|---|---|
| PC-RECEPCION-1 | Navegador: `https://hotel-soluna-web.vercel.app` | Abre la página de la nube |
| PC-RECEPCION-1 | Navegador: `http://contingencia.soluna.local` | Abre el nodo de contingencia |
| PC-RECEPCION-1 | `ping 192.168.20.31` (PC-GERENCIA) | Falla: recepción no llega a administración |
| PC-RECEPCION-1 | `ping 192.168.30.31` (una caja) | Falla |
| PC-GERENCIA | `ping` a recepción, cajas, cámaras y servidores | Responden: administración llega a todo |
| CAJA-RESTAURANTE | Navegador: `https://hotel-soluna-web.vercel.app` | Abre (DNS público y HTTPS permitidos) |
| CAJA-RESTAURANTE | Navegador: `http://hotel-soluna-web.vercel.app` | No abre: solo HTTPS (PCI DSS) |
| CAJA-RESTAURANTE | `ping 192.168.10.31` | Falla |
| TABLET-LIMPIEZA | Navegador: `http://contingencia.soluna.local` | Abre |
| TABLET-LIMPIEZA | `ping 192.168.20.31` | Falla |
| HUESPED-1 | Navegador: `https://hotel-soluna-web.vercel.app` | Abre |
| HUESPED-1 | `ping 192.168.40.10` y `ping 192.168.10.31` | Fallan: los huéspedes no ven la red del hotel |
| CAM-PISO1 | `ping 192.168.40.11` | Responde (grabador) |
| CAM-PISO1 | `ping 198.51.100.10` | Falla: las cámaras no salen a Internet |
| NUBE | `ping 203.0.113.2` | Falla: desde Internet no entra nada que el hotel no haya pedido |

### 4.3 Administración segura

| Desde | Prueba | Esperado |
|---|---|---|
| PC-TI | `ssh -l admin 192.168.99.12` y clave `Soluna.Admin26` | Entra a SW-PISO1 |
| PC-TI | `ssh -l admin 10.0.0.1` | Entra a R-BORDE |
| PC-RECEPCION-1 | `ssh -l admin 192.168.99.12` | Falla: solo la VLAN 20 administra la red |
| Cualquier equipo | `telnet 192.168.99.12` | Rechazado: solo se permite SSH |
| SERVIDOR-SERVICIOS | Services, Syslog | Aparecen mensajes de los equipos de red |

### 4.4 Telefonía

| Prueba | Esperado |
|---|---|
| `show ephone registered` en R-TELEFONIA | Los 7 teléfonos registrados |
| Desde TEL-101, marcar `100` | Suena TEL-RECEPCION; al contestar, la llamada se conecta |
| Desde TEL-RECEPCION, marcar `302` | Suena el teléfono de la habitación 302 |

### 4.5 Redundancia

1. En PC-GERENCIA, deje corriendo `ping -t 192.168.99.13` (SW-PISO2).
2. Borre uno de los dos cables entre SW-NUCLEO y SW-PISO2.
3. El `ping` sigue respondiendo y `show etherchannel summary` muestra Po3 con un solo puerto activo.
4. Vuelva a conectar el cable: el puerto regresa al grupo sin cortar el tráfico.

## 5. Solución de problemas

| Síntoma | Causa probable |
|---|---|
| Los enlaces dobles quedan en naranja o rojo | Falta configurar uno de los dos extremos, o un cable va a otro puerto. Revise `show etherchannel summary` en ambos switches |
| Una PC recibe 169.254.x.x | No llega al DHCP: revise que el puerto esté en su VLAN (`show vlan brief`) y que la VLAN esté permitida en el troncal |
| Un puerto se apagó solo (`err-disabled`) | Se conectó un switch o un equipo distinto al registrado (BPDU guard o seguridad de puerto). En el puerto: `shutdown` y luego `no shutdown` |
| El navegador no abre un nombre | Revise el DNS que recibió el equipo (`ipconfig /all`) y los registros del servidor DNS |
| Un teléfono no se registra | Revise que el puerto tenga `switchport voice vlan 60` y que R-TELEFONIA tenga la ruta y el pool `VOZ` |

## 6. Límites de la simulación

- **Portal cautivo:** en un hotel real, el Wi-Fi de huéspedes usaría un portal con el número de habitación.
  Packet Tracer no lo simula; aquí se usa una clave WPA2 que se entrega en recepción.
- **Aislamiento entre huéspedes:** los teléfonos y laptops de distintos huéspedes comparten la VLAN 80. Un
  equipo real activaría el aislamiento de clientes en los puntos de acceso, que AccessPoint-PT no ofrece.
- **Cámaras:** se representan como dispositivos con dirección fija; la grabación real queda fuera del alcance.
- **Central telefónica:** CME se simula en un 2811, el modelo de Packet Tracer que la soporta de forma estable.
- **Nube:** el servidor `NUBE` reemplaza a Vercel y Supabase. Lo que importa en esta red es el camino: DNS, NAT,
  filtros y la separación entre los servicios en la nube y el nodo de contingencia local.
