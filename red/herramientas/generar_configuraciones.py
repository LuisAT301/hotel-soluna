"""Genera las configuraciones IOS de la red del Hotel Soluna (Packet Tracer 9.0.1).

Una sola tabla de VLAN y direcciones alimenta todos los equipos, para que no haya diferencias
entre lo que espera el nucleo y lo que configuran los switches de acceso. Solo ASCII: la consola
de IOS no acepta tildes.
"""
import sys
from pathlib import Path

SALIDA = Path(sys.argv[1])
SALIDA.mkdir(parents=True, exist_ok=True)

VLANS = [  # (id, nombre, red, mascara, gateway)
    (10, "RECEPCION", "192.168.10.0", "255.255.255.0", "192.168.10.1"),
    (20, "ADMINISTRACION", "192.168.20.0", "255.255.255.0", "192.168.20.1"),
    (30, "PUNTOS-VENTA", "192.168.30.0", "255.255.255.0", "192.168.30.1"),
    (40, "SERVIDORES", "192.168.40.0", "255.255.255.0", "192.168.40.1"),
    (50, "PERSONAL-WIFI", "192.168.50.0", "255.255.255.0", "192.168.50.1"),
    (60, "VOZ", "192.168.60.0", "255.255.255.0", "192.168.60.1"),
    (70, "SEGURIDAD", "192.168.70.0", "255.255.255.0", "192.168.70.1"),
    (80, "HUESPEDES", "172.16.0.0", "255.255.252.0", "172.16.0.1"),
    (99, "GESTION", "192.168.99.0", "255.255.255.0", "192.168.99.1"),
]
ESPECIALES = [(666, "SIN-USO"), (999, "NATIVA")]
DNS_INTERNO = "192.168.40.12"
DNS_PUBLICO = "198.51.100.53"
SERVICIOS = "192.168.40.12"   # DNS interno, NTP y Syslog

CABECERA = """! =====================================================================
! Hotel Soluna - {equipo} ({modelo})
! {proposito}
! Como usarla: en la consola del equipo, escriba "enable" y "configure
! terminal", y pegue este archivo completo. Las lineas que empiezan con "!"
! son comentarios. Sin tildes a proposito: IOS solo acepta ASCII.
! Claves de laboratorio (solo para Packet Tracer): enable Soluna.Enable26,
! usuario admin / Soluna.Admin26.
! =====================================================================
"""


def endurecimiento(nombre, bloqueo_login=True):
    """Acceso seguro comun a todos los equipos administrables."""
    lineas = f"""hostname {nombre}
no ip domain-lookup
ip domain-name soluna.local
service password-encryption
service timestamps log datetime msec
security passwords min-length 10
enable secret Soluna.Enable26
username admin privilege 15 secret Soluna.Admin26
banner motd ^Acceso restringido al personal autorizado del Hotel Soluna. Toda actividad queda registrada.^
clock timezone CST -6
!
! SSH version 2 en lugar de Telnet (la llave RSA requiere hostname y dominio)
crypto key generate rsa general-keys modulus 1024
ip ssh version 2
ip ssh time-out 60
ip ssh authentication-retries 3
"""
    if bloqueo_login:
        lineas += "! Tras 3 intentos fallidos en 60 s, bloquea los ingresos por 120 s\nlogin block-for 120 attempts 3 within 60\n"
    lineas += f"""!
! Solo los equipos de administracion (VLAN 20) administran la red
ip access-list standard ADMIN-SSH
 remark Administracion de la red solo desde la VLAN 20
 permit 192.168.20.0 0.0.0.255
!
line con 0
 login local
 exec-timeout 10 0
 logging synchronous
line vty 0 15
 login local
 transport input ssh
 access-class ADMIN-SSH in
 exec-timeout 10 0
!
! Hora y registro de eventos en el servidor de servicios ({SERVICIOS})
ntp server {SERVICIOS}
logging {SERVICIOS}
!
"""
    return lineas


def vlans_de_acceso(ids):
    """Crea las VLAN indicadas con su nombre, mas las especiales."""
    nombres = {v[0]: v[1] for v in VLANS} | dict(ESPECIALES)
    return "".join(f"vlan {i}\n name {nombres[i]}\n" for i in list(ids) + [666, 999])


def final():
    """Cierre de cada archivo: sale del modo de configuración y guarda la configuración en el equipo."""
    return "!\nend\nwrite memory\n"


archivos = {}

# ---------------------------------------------------------------------
# R-ISP: el proveedor de Internet (no es del hotel)
# ---------------------------------------------------------------------
archivos["R-ISP"] = CABECERA.format(
    equipo="R-ISP", modelo="ISR4331",
    proposito="Simula al proveedor de Internet: une el hotel con la nube y el DNS publico.") + """hostname R-ISP
no ip domain-lookup
!
interface GigabitEthernet0/0/0
 description Cliente: Hotel Soluna (R-BORDE G0/0/1)
 ip address 203.0.113.1 255.255.255.252
 no shutdown
!
interface GigabitEthernet0/0/1
 description Internet simulada: nube (Vercel y Supabase) y DNS publico
 ip address 198.51.100.1 255.255.255.0
 no shutdown
!
! No necesita rutas hacia las redes privadas del hotel: el hotel sale con NAT
""" + final()

# ---------------------------------------------------------------------
# R-BORDE: salida a Internet con NAT y proteccion del borde
# ---------------------------------------------------------------------
archivos["R-BORDE"] = CABECERA.format(
    equipo="R-BORDE", modelo="ISR4331",
    proposito="Router de borde: NAT hacia Internet, rutas a la red interna y filtro de entrada.") + \
    endurecimiento("R-BORDE") + """interface GigabitEthernet0/0/0
 description Red interna: enlace enrutado a SW-NUCLEO G1/0/24
 ip address 10.0.0.1 255.255.255.252
 ip nat inside
 no shutdown
!
interface GigabitEthernet0/0/1
 description Proveedor de Internet: R-ISP G0/0/0
 ip address 203.0.113.2 255.255.255.252
 ip nat outside
 no shutdown
!
! Rutas: Internet por el proveedor; las redes del hotel, por el nucleo
ip route 0.0.0.0 0.0.0.0 203.0.113.1
ip route 192.168.0.0 255.255.0.0 10.0.0.2
ip route 172.16.0.0 255.255.252.0 10.0.0.2
!
! NAT con sobrecarga (PAT): todas las redes del hotel salen con la IP publica
ip access-list standard NAT-INTERNAS
 remark Redes del hotel que salen a Internet
 permit 192.168.0.0 0.0.255.255
 permit 172.16.0.0 0.0.3.255
ip nat inside source list NAT-INTERNAS interface GigabitEthernet0/0/1 overload
!
! Desde Internet solo entran respuestas a conexiones iniciadas en el hotel
ip access-list extended DESDE-INTERNET
 remark Respuestas TCP, DNS e ICMP de control; todo lo demas se descarta
 permit tcp any any established
 permit udp any eq domain any
 permit icmp any any echo-reply
 permit icmp any any unreachable
 permit icmp any any time-exceeded
 deny ip any any
interface GigabitEthernet0/0/1
 ip access-group DESDE-INTERNET in
""" + final()

# ---------------------------------------------------------------------
# SW-NUCLEO: enrutamiento entre VLAN, DHCP, ACL y enlaces dobles
# ---------------------------------------------------------------------
ACCESO = {   # switch de acceso: (port-channel, puertos del nucleo, VLAN que lleva)
    "SW-RECEPCION": (1, "GigabitEthernet1/0/1 - 2", [10, 20, 30, 50, 60, 70, 80, 99]),
    "SW-PISO1": (2, "GigabitEthernet1/0/3 - 4", [60, 70, 80, 99]),
    "SW-PISO2": (3, "GigabitEthernet1/0/5 - 6", [60, 70, 80, 99]),
    "SW-PISO3": (4, "GigabitEthernet1/0/7 - 8", [60, 70, 80, 99]),
}
ACL_SVI = {10: "RECEPCION-ENTRADA", 30: "PUNTOS-VENTA-ENTRADA", 50: "PERSONAL-ENTRADA", 60: "VOZ-ENTRADA",
           70: "SEGURIDAD-ENTRADA", 80: "HUESPEDES-ENTRADA", 99: "GESTION-ENTRADA"}
POOLS = {  # VLAN: servidor DNS que reciben (la VLAN 60 la atiende la central telefonica)
    10: DNS_INTERNO, 20: DNS_INTERNO, 30: DNS_PUBLICO, 50: DNS_INTERNO, 80: DNS_PUBLICO}

nucleo = CABECERA.format(
    equipo="SW-NUCLEO", modelo="3650-24PS",
    proposito="Nucleo de capa 3: gateway de cada VLAN, DHCP, filtros entre redes y enlaces dobles.") + \
    endurecimiento("SW-NUCLEO", bloqueo_login=False) + """vtp mode transparent
spanning-tree mode rapid-pvst
!
! VLAN por area
""" + vlans_de_acceso([v[0] for v in VLANS]) + """!
! El nucleo es la raiz del arbol de expansion de todas las VLAN
spanning-tree vlan 10,20,30,40,50,60,70,80,99 root primary
!
"""
for sw, (po, puertos, vl) in ACCESO.items():
    lista = ",".join(map(str, vl))
    nucleo += f"""! Enlace doble (EtherChannel LACP) hacia {sw}
interface range {puertos}
 description Enlace doble a {sw}
 switchport trunk native vlan 999
 switchport trunk allowed vlan {lista}
 switchport mode trunk
 switchport nonegotiate
 channel-group {po} mode active
 no shutdown
interface Port-channel{po}
 description Enlace doble a {sw}
 switchport trunk native vlan 999
 switchport trunk allowed vlan {lista}
 switchport mode trunk
 switchport nonegotiate
!
"""
for puerto, desc, vlan in [
        ("GigabitEthernet1/0/10", "NODO-CONTINGENCIA (Docker: Nginx, API y PostgreSQL)", 40),
        ("GigabitEthernet1/0/11", "SERVIDOR-RESPALDOS (respaldos y grabacion de camaras)", 40),
        ("GigabitEthernet1/0/12", "SERVIDOR-SERVICIOS (DNS interno, NTP y Syslog)", 40),
        ("GigabitEthernet1/0/20", "R-TELEFONIA Fa0/0 (central telefonica)", 60)]:
    nucleo += f"""interface {puerto}
 description {desc}
 switchport mode access
 switchport access vlan {vlan}
 spanning-tree portfast
 spanning-tree bpduguard enable
 no shutdown
"""
nucleo += """!
! Enlace enrutado hacia el router de borde
interface GigabitEthernet1/0/24
 description Enlace enrutado a R-BORDE G0/0/0
 no switchport
 ip address 10.0.0.2 255.255.255.252
 no shutdown
!
! Puertos sin uso: apagados y en una VLAN que no lleva a ningun lado
interface range GigabitEthernet1/0/9, GigabitEthernet1/0/13 - 19, GigabitEthernet1/0/21 - 23
 description Puerto sin uso
 switchport mode access
 switchport access vlan 666
 shutdown
!
! Enrutamiento entre VLAN y salida por el router de borde
ip routing
ip route 0.0.0.0 0.0.0.0 10.0.0.1
!
! ---- Filtros entre redes (se aplican a lo que entra a cada gateway) ----
ip access-list extended RECEPCION-ENTRADA
 remark Recepcion: Internet, servidores, telefonos y personal; no administracion, cajas, camaras, gestion ni huespedes
 permit udp any any eq bootps
 permit tcp 192.168.10.0 0.0.0.255 192.168.20.0 0.0.0.255 established
 permit icmp 192.168.10.0 0.0.0.255 192.168.20.0 0.0.0.255 echo-reply
 deny ip any 192.168.20.0 0.0.0.255
 deny ip any 192.168.30.0 0.0.0.255
 deny ip any 192.168.70.0 0.0.0.255
 deny ip any 192.168.99.0 0.0.0.255
 deny ip any 172.16.0.0 0.0.3.255
 permit ip 192.168.10.0 0.0.0.255 any
!
ip access-list extended PUNTOS-VENTA-ENTRADA
 remark Cajas del restaurante y bar (PCI DSS): solo DNS publico y HTTPS hacia la nube
 permit udp any any eq bootps
 permit icmp 192.168.30.0 0.0.0.255 host 192.168.30.1 echo
 permit tcp 192.168.30.0 0.0.0.255 192.168.20.0 0.0.0.255 established
 permit icmp 192.168.30.0 0.0.0.255 192.168.20.0 0.0.0.255 echo-reply
 permit udp 192.168.30.0 0.0.0.255 host 198.51.100.53 eq domain
 permit tcp 192.168.30.0 0.0.0.255 host 198.51.100.10 eq 443
 deny ip any any
!
ip access-list extended PERSONAL-ENTRADA
 remark Tabletas de limpieza y mantenimiento: Internet y nodo de contingencia; nada mas de la red interna
 permit udp any any eq bootps
 permit icmp 192.168.50.0 0.0.0.255 host 192.168.50.1 echo
 permit udp 192.168.50.0 0.0.0.255 host 192.168.40.12 eq domain
 permit tcp 192.168.50.0 0.0.0.255 host 192.168.40.10 eq www
 permit tcp 192.168.50.0 0.0.0.255 host 192.168.40.10 eq 443
 deny ip any 10.0.0.0 0.255.255.255
 deny ip any 172.16.0.0 0.15.255.255
 deny ip any 192.168.0.0 0.0.255.255
 permit ip 192.168.50.0 0.0.0.255 any
!
ip access-list extended VOZ-ENTRADA
 remark Telefonos y central: entre ellos (misma VLAN); fuera solo responden y usan NTP y Syslog
 permit udp any any eq bootps
 permit tcp 192.168.60.0 0.0.0.255 192.168.20.0 0.0.0.255 established
 permit icmp 192.168.60.0 0.0.0.255 192.168.20.0 0.0.0.255 echo-reply
 permit icmp 192.168.60.0 0.0.0.255 192.168.10.0 0.0.0.255 echo-reply
 permit udp 192.168.60.0 0.0.0.255 host 192.168.40.12 eq ntp
 permit udp 192.168.60.0 0.0.0.255 host 192.168.40.12 eq syslog
 deny ip any any
!
ip access-list extended SEGURIDAD-ENTRADA
 remark Camaras: solo hacia el grabador (servidor de respaldos); sin Internet
 permit icmp 192.168.70.0 0.0.0.255 host 192.168.70.1 echo
 permit ip 192.168.70.0 0.0.0.255 host 192.168.40.11
 permit tcp 192.168.70.0 0.0.0.255 192.168.20.0 0.0.0.255 established
 permit icmp 192.168.70.0 0.0.0.255 192.168.20.0 0.0.0.255 echo-reply
 deny ip any any
!
ip access-list extended HUESPEDES-ENTRADA
 remark Wi-Fi de huespedes: solo Internet; ningun equipo del hotel
 permit udp any any eq bootps
 permit icmp 172.16.0.0 0.0.3.255 host 172.16.0.1 echo
 permit udp 172.16.0.0 0.0.3.255 host 198.51.100.53 eq domain
 deny ip any 10.0.0.0 0.255.255.255
 deny ip any 172.16.0.0 0.15.255.255
 deny ip any 192.168.0.0 0.0.255.255
 permit ip 172.16.0.0 0.0.3.255 any
!
ip access-list extended GESTION-ENTRADA
 remark Equipos de red: solo responden a administracion y usan NTP y Syslog
 permit tcp 192.168.99.0 0.0.0.255 192.168.20.0 0.0.0.255 established
 permit icmp 192.168.99.0 0.0.0.255 192.168.20.0 0.0.0.255 echo-reply
 permit udp 192.168.99.0 0.0.0.255 host 192.168.40.12 eq ntp
 permit udp 192.168.99.0 0.0.0.255 host 192.168.40.12 eq syslog
 deny ip any any
!
! ---- Gateways de cada VLAN ----
"""
for vid, nombre, red, mascara, gw in VLANS:
    nucleo += f"interface Vlan{vid}\n description Gateway de {nombre}\n ip address {gw} {mascara}\n"
    if vid in ACL_SVI:
        nucleo += f" ip access-group {ACL_SVI[vid]} in\n"
    nucleo += " no shutdown\n"
nucleo += "!\n! ---- DHCP (la VLAN 60 la atiende R-TELEFONIA; servidores, camaras y gestion usan IP fija) ----\n"
for vid, nombre, red, mascara, gw in VLANS:
    if vid in POOLS:
        base = gw.rsplit(".", 1)[0]
        nucleo += f"ip dhcp excluded-address {gw} {base}.30\n"
for vid, nombre, red, mascara, gw in VLANS:
    if vid in POOLS:
        nucleo += f"ip dhcp pool {nombre}\n network {red} {mascara}\n default-router {gw}\n dns-server {POOLS[vid]}\n"
archivos["SW-NUCLEO"] = nucleo + final()

# ---------------------------------------------------------------------
# Switches de acceso (3560-24PS: dan energia PoE a telefonos)
# ---------------------------------------------------------------------
def acceso(nombre, ip_gestion, vlans, puertos, usados, proposito):
    """Configuración completa de un switch de acceso: VLAN, troncales LACP, puertos de usuario y seguridad de capa 2."""
    lista = ",".join(map(str, vlans))
    snooping = ",".join(str(v) for v in vlans if v in (10, 20, 30, 50, 60, 80))
    t = CABECERA.format(equipo=nombre, modelo="3560-24PS", proposito=proposito) + \
        endurecimiento(nombre, bloqueo_login=False) + "vtp mode transparent\nspanning-tree mode rapid-pvst\n!\n" + \
        vlans_de_acceso(vlans) + f"""!
! Proteccion contra servidores DHCP falsos: solo se confia en el enlace al nucleo
ip dhcp snooping
ip dhcp snooping vlan {snooping}
no ip dhcp snooping information option
!
! Enlace doble (EtherChannel LACP) hacia el nucleo
interface range GigabitEthernet0/1 - 2
 description Enlace doble a SW-NUCLEO
 switchport trunk encapsulation dot1q
 switchport trunk native vlan 999
 switchport trunk allowed vlan {lista}
 switchport mode trunk
 switchport nonegotiate
 ip dhcp snooping trust
 channel-group 1 mode active
 no shutdown
interface Port-channel1
 description Enlace doble a SW-NUCLEO
 switchport trunk encapsulation dot1q
 switchport trunk native vlan 999
 switchport trunk allowed vlan {lista}
 switchport mode trunk
 switchport nonegotiate
 ip dhcp snooping trust
!
"""
    for puerto, desc, datos, voz, maximo in puertos:
        t += f"interface {puerto}\n description {desc}\n switchport mode access\n switchport access vlan {datos}\n"
        if voz:
            t += f" switchport voice vlan {voz}\n"
        t += " spanning-tree portfast\n spanning-tree bpduguard enable\n"
        if maximo:
            t += (f" switchport port-security\n switchport port-security maximum {maximo}\n"
                  " switchport port-security mac-address sticky\n switchport port-security violation restrict\n")
        t += " no shutdown\n"
    sin_uso = [f"FastEthernet0/{n}" for n in range(1, 25) if n not in usados]
    rangos, inicio, anterior = [], None, None
    for n in [int(p.rsplit("/", 1)[1]) for p in sin_uso]:
        if inicio is None:
            inicio = anterior = n
        elif n == anterior + 1:
            anterior = n
        else:
            rangos.append((inicio, anterior)); inicio = anterior = n
    rangos.append((inicio, anterior))
    texto = ", ".join(f"FastEthernet0/{a}" if a == b else f"FastEthernet0/{a} - {b}" for a, b in rangos)
    t += f"""!
! Puertos sin uso: apagados y en una VLAN que no lleva a ningun lado
interface range {texto}
 description Puerto sin uso
 switchport mode access
 switchport access vlan 666
 shutdown
!
! Administracion del switch por la VLAN 99
interface Vlan99
 description Gestion de {nombre}
 ip address {ip_gestion} 255.255.255.0
 no shutdown
ip default-gateway 192.168.99.1
"""
    return t + final()


archivos["SW-RECEPCION"] = acceso(
    "SW-RECEPCION", "192.168.99.11", [10, 20, 30, 50, 60, 70, 80, 99],
    [("FastEthernet0/1", "TEL-RECEPCION y PC-RECEPCION-1 (PC conectado al telefono)", 10, 60, 3),
     ("FastEthernet0/2", "PC-RECEPCION-2", 10, None, 2),
     ("FastEthernet0/3", "IMPRESORA-RECEPCION", 10, None, 1),
     ("FastEthernet0/5", "PC-GERENCIA", 20, None, 2),
     ("FastEthernet0/6", "PC-TI (administra la red)", 20, None, 2),
     ("FastEthernet0/8", "CAJA-RESTAURANTE", 30, None, 1),
     ("FastEthernet0/9", "CAJA-BAR", 30, None, 1),
     ("FastEthernet0/11", "AP-PERSONAL (SSID Soluna-Personal)", 50, None, None),
     ("FastEthernet0/12", "AP-LOBBY (SSID Soluna-Huespedes)", 80, None, None),
     ("FastEthernet0/14", "CAM-LOBBY", 70, None, 1)],
    {1, 2, 3, 5, 6, 8, 9, 11, 12, 14},
    "Planta baja: recepcion, administracion, cajas, Wi-Fi del personal y del lobby.")

for piso in (1, 2, 3):
    archivos[f"SW-PISO{piso}"] = acceso(
        f"SW-PISO{piso}", f"192.168.99.{11 + piso}", [60, 70, 80, 99],
        [("FastEthernet0/1", f"AP-PISO{piso} (SSID Soluna-Huespedes)", 80, None, None),
         ("FastEthernet0/2", f"Habitacion {piso}01: TEL-{piso}01 y toma de red", 80, 60, 3),
         ("FastEthernet0/3", f"Habitacion {piso}02: TEL-{piso}02 y toma de red", 80, 60, 3),
         ("FastEthernet0/5", f"CAM-PISO{piso} (pasillo)", 70, None, 1)],
        {1, 2, 3, 5},
        f"Piso {piso}: Wi-Fi de huespedes, telefonos de las habitaciones y camara del pasillo.")

# ---------------------------------------------------------------------
# R-TELEFONIA: central telefonica (Cisco CME)
# ---------------------------------------------------------------------
extensiones = [("100", "Recepcion"), ("101", "Habitacion 101"), ("102", "Habitacion 102"),
               ("201", "Habitacion 201"), ("202", "Habitacion 202"), ("301", "Habitacion 301"),
               ("302", "Habitacion 302")]
tel = CABECERA.format(
    equipo="R-TELEFONIA", modelo="2811",
    proposito="Central telefonica (CME): registra los telefonos IP y les da direccion por DHCP.") + \
    endurecimiento("R-TELEFONIA") + """interface FastEthernet0/0
 description VLAN 60 VOZ: enlace a SW-NUCLEO G1/0/20
 ip address 192.168.60.2 255.255.255.0
 no shutdown
ip route 0.0.0.0 0.0.0.0 192.168.60.1
!
! DHCP de la VLAN de voz: la opcion 150 indica a los telefonos donde registrarse
ip dhcp excluded-address 192.168.60.1 192.168.60.20
ip dhcp pool VOZ
 network 192.168.60.0 255.255.255.0
 default-router 192.168.60.1
 option 150 ip 192.168.60.2
!
! Central telefonica: hasta 10 telefonos y 10 extensiones; las extensiones se
! asignan en el orden en que se registran los telefonos (ver la guia)
telephony-service
 max-ephones 10
 max-dn 10
 ip source-address 192.168.60.2 port 2000
 auto assign 1 to 10
!
"""
for n, (numero, quien) in enumerate(extensiones, 1):
    tel += f"! Extension {numero}: {quien}\nephone-dn {n}\n number {numero}\n"
archivos["R-TELEFONIA"] = tel + final()

for nombre, texto in archivos.items():
    texto.encode("ascii")   # falla si se colo una tilde
    (SALIDA / f"{nombre}.txt").write_text(texto)
    print(f"{nombre}.txt: {texto.count(chr(10))} lineas")
