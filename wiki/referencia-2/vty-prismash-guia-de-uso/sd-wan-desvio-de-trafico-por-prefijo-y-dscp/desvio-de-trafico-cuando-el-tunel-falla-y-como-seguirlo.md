# Desvío de tráfico: cuando el túnel falla y cómo seguirlo

Esta página muestra qué pasa con una regla de desvío cuando su túnel no puede llevar el tráfico, cuánto tarda eso y cómo ver el estado de cada regla.


:::info
**En pocas palabras:** la regla "vuelve a la tabla de enrutamiento" (`FALLEN BACK`) cuando el túnel se cae, es degradado por la calidad o pierde la sesión BFD, y vuelve a desviar (`steering`) cuando se recupera. `show traffic-steering` muestra el estado y el motivo.

:::

# Cuando el túnel no puede llevar el tráfico

| El túnel | Qué pasa | Cuánto tarda (medido) |
|----------|----------|-----------------------|
| se cayó (`shutdown`, o el dataplane lo ve caer) | el tráfico sigue la tabla de enrutamiento | en el acto            |
| degradado por la calidad medida | los caminos desviados por él salen, y vuelven cuando vuelve a ser bueno | el tiempo de espera de la calidad y un segundo más: 7,5 a 7,7 s con +100 ms en el enlace y `quality hold 3` |
| su sesión BFD se cayó | los caminos desviados salen, y vuelven cuando ella sube | 0,5 a 1,3 s después de que el otro extremo dejó de responder |

* Un túnel con una sesión BFD configurada que nunca subió no recibe tráfico desviado.
* Un `commit` en medio de una degradación no pone el tráfico de vuelta en el camino malo.

# Ver el estado de las reglas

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

| Dónde más mirar | Qué muestra |
|-----------------|-------------|
| `show log kind steering` | cada regla que volvió a la tabla de enrutamiento, con el motivo, y cada una que volvió a desviar |
| SNMP            | la tabla `prSteeringRuleTable` de la PRISMA-ROUTING-MIB; la plantilla de Zabbix abre una alerta para una regla que volvió a la tabla de enrutamiento |
| API             | `ListSteeringRules` trae cada regla y su estado; las sentencias vienen en el área `steering` de `GetConfig` |

# Cómo saber si salió bien

* `show traffic-steering`: todas las reglas en `steering`, y los paquetes de cada una subiendo mientras pasa el tráfico.
* `show running-config` muestra el bloque `traffic-steering` tal como se escribió.
* Pruebe con un `shutdown` en el túnel de una regla: la regla aparece `FALLEN BACK` con `tun<n> is down`, y vuelve a `steering` con el `no shutdown`.

# Ver también

* [SD-WAN: desvío de tráfico por prefijo y DSCP](/s/wiki-es/doc/sd-wan-desvio-de-trafico-por-prefijo-y-dscp-IIaxExzg6U): las reglas
* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3): la degradación
