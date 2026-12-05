# SD-WAN: desvío de tráfico por prefijo y DSCP

Cómo mandar por un túnel elegido el tráfico de una LAN que va a un prefijo, que lleva una marca DSCP, o las dos cosas - la voz por un enlace, un sitio por otro - y dejar el resto donde la tabla de enrutamiento lo manda. Para quien ya tiene túneles entre los sitios.


:::info
El desvío pasa por encima de la tabla de enrutamiento solo para el tráfico que una regla toma. Cuando el túnel de la regla no puede llevarlo - se cayó, fue degradado por la calidad medida (página *SD-WAN: selección de camino por calidad del enlace*) o su sesión BFD se cayó - el tráfico vuelve a donde la tabla de enrutamiento lo manda, solo.

:::

## 1. Las reglas

```
configure
 traffic-steering
  interface ens20
  rule SUCURSAL-B
   match destination 203.0.113.0/24
   via tun1
   exit
  rule VOZ
   match dscp ef
   via tun1
   exit
  rule VOZ-CENTRAL
   match destination 198.51.100.128/25
   match dscp ef
   via tun0
   exit
  exit
 commit
```

| Sentencia | Dónde | Qué hace |
|-----------|-------|----------|
| `traffic-steering` | modo de configuración | el nivel; `no traffic-steering` quita el bloque entero |
| `interface <interface>` | dentro de él | una LAN en la que valen las reglas, para el tráfico que llega por ella; se puede repetir |
| `rule <nombre>` | dentro de él | una regla, creada al entrar en ella: 1 a 32 letras, dígitos, `.`, `_` o `-` |
| `match destination <prefijo>` | dentro de la regla | el prefijo de destino que toma, IPv4 o IPv6; sin ella, cualquier destino |
| `match dscp <valor>` | dentro de la regla | la marca DSCP que toma: 0 a 63, `ef`, `af11` a `af43`, `cs0` a `cs7` o `default`; los dos bits de ECN no se leen; sin ella, cualquier DSCP |
| `via tun<n>` | dentro de la regla | el túnel por donde sale su tráfico |

Cada sentencia se quita con `no` delante: `no interface <interface>`, `no rule <nombre>`, y dentro de la regla `no match destination`, `no match dscp`, `no via`.

* **El prefijo más específico decide entre las reglas**, como en todo enrutador: en el ejemplo, un paquete EF hacia 198.51.100.200 sale por tun0 (el /25 de VOZ-CENTRAL), cualquier otro EF por tun1 (VOZ), y cualquier cosa hacia 203.0.113.0/24 por tun1, con cualquier DSCP (SUCURSAL-B).
* **El tráfico del propio equipo se queda donde está.** Un paquete hacia una dirección del equipo, o hacia una subred a la que está conectado, nunca se desvía, aun con una regla para cualquier destino.
* **IPv4 e IPv6.** Una regla con destino desvía la familia del destino; una solo con DSCP desvía cada familia en la que el túnel tiene dirección.

El `commit check` rechaza, antes de tocar el dataplane: una regla que no toma nada (sin destino y sin DSCP) o sin túnel; un túnel que la configuración no tiene, o sin dirección de la familia de la regla; dos reglas con el mismo match (`dscp ef` y `dscp 46` son el mismo); una regla hacia un destino dentro de una subred conectada al equipo; una interfaz que es túnel, loopback o subinterfaz de VLAN, o que tiene CGNAT; interfaces en VRF distintas, o el túnel de una regla en una VRF distinta de la de ellas; y una VRF numerada de 2147483000 a 2147483646, que son las tablas que usa el desvío.

## 2. Cuando el túnel no puede llevar el tráfico

| El túnel | Qué pasa | Cuánto tarda (medido) |
|----------|----------|-----------------------|
| se cayó (`shutdown`, o el dataplane lo ve caer) | el tráfico sigue la tabla de enrutamiento | en el acto            |
| degradado por la calidad medida | los caminos desviados por él salen, y vuelven cuando vuelve a ser bueno | el tiempo de espera de la calidad y un segundo más: 7,5 a 7,7 s con +100 ms en el enlace y `quality hold 3` |
| su sesión BFD se cayó | los caminos desviados salen, y vuelven cuando sube | 0,5 a 1,3 s después de que la otra punta dejó de responder |

Un túnel con una sesión BFD configurada que nunca subió no recibe tráfico desviado. Un `commit` en medio de una degradación no pone el tráfico de vuelta en el camino malo.

## 3. Ver

```
prisma> show traffic-steering
  interfaces  pg0
  families    IPv4, IPv6
  rule R1     203.0.113.0/24, any DSCP, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              4000 packets matched
  rule R2     any destination, DSCP ef, via tun1
              FALLEN BACK 5 s ago: tun1 demoted: latency 104.6 ms over 60 ms;
              9000 packets matched
  rule R3     198.51.100.128/25, DSCP ef, via tun0
              steering for 46 s; 2000 packets matched
  classifier  IPv4 dscp 46 9000 packets, IPv4 any 5000 packets, IPv6 dscp 46
              5000 packets, IPv6 any 1000 packets
```

Cada regla dice si está desviando (`steering`) o si volvió a la tabla de enrutamiento (`FALLEN BACK`) y por qué: el túnel se cayó, fue degradado (con la cifra que lo degradó) o su sesión BFD se cayó. Los paquetes son los que contaron las rutas de la regla.

* `show log kind steering`: cada regla que volvió a la tabla de enrutamiento, con el motivo, y cada una que volvió a desviar.
* SNMP: la tabla `prSteeringRuleTable` de la PRISMA-ROUTING-MIB, y la plantilla de Zabbix abre un aviso para una regla que volvió a la tabla de enrutamiento.
* API: `ListSteeringRules` trae cada regla y su estado; las sentencias vienen en el área `steering` de `GetConfig`.

# Cómo comprobar

* `show traffic-steering`: toda regla `steering`, y los paquetes de cada una subiendo mientras pasa el tráfico;
* `show running-config` muestra el bloque `traffic-steering` como se escribió;
* un `shutdown` en el túnel de una regla: la regla aparece `FALLEN BACK` con `tun<n> is down`, y vuelve a `steering` con el `no shutdown`.

# Vea también

* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) — la degradación que saca una regla del túnel
* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — los túneles entre los sitios
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — los túneles
