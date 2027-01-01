# BFD: la caída del vecino en milisegundos

Esta página muestra cómo configurar el **BFD**, que detecta en milisegundos un vecino que dejó de responder. Úselo en vecinos BGP y rutas estáticas donde un enlace puede quedar arriba con el otro lado mudo.


:::info
**En pocas palabras:** usted crea un `profile` con los tiempos en el bloque `bfd`, y el protocolo pide la sesión: `neighbor ... bfd profile <nombre>` en el BGP, `bfd profile <nombre>` después del próximo salto en una estática. Con 100 ms y multiplicador 3, la caída se detecta en 300 ms.

:::

# El problema

El BGP solo nota que el vecino murió cuando se acaba el hold time — 90 segundos por defecto. Una ruta estática nunca lo nota: sigue apuntando a un próximo salto que dejó de reenviar.

El caso que importa es el vecino que **deja de responder con el enlace arriba** — un switch en el medio que perdió la VLAN, una placa colgada. Ahí ninguna interfaz se cae para avisarle a nadie. El BFD intercambia paquetes pequeños con el vecino en intervalos de milisegundos y corta la sesión cuando dejan de llegar.

# Ejemplo completo

```
configure
 bfd
  profile rapido
   receive-interval 100
   transmit-interval 100
   detect-multiplier 3
  exit
  peer 10.0.0.2 interface enp1s0
   profile rapido
  exit
 exit
 router bgp 65000
  neighbor 10.0.0.2 bfd profile rapido
 exit
 router static
  203.0.113.0/24 next-hop 10.0.0.2 bfd profile rapido
 exit
 commit
```


1. `profile rapido` crea un conjunto de tiempos: 100 ms para recibir y enviar, se cae después de 3 paquetes perdidos.
2. `peer 10.0.0.2 interface enp1s0` crea la sesión con el vecino y usa el perfil.
3. En el BGP, `neighbor 10.0.0.2 bfd profile rapido` hace que el vecino BGP se caiga junto con el BFD.
4. En la estática, `bfd profile rapido` hace que la ruta salga de la tabla cuando el BFD se cae.

**Lo que se midió.** Con 100 ms y multiplicador 3, la sesión se cae después de 300 ms sin paquetes. En el laboratorio, con el vecino mudo y el enlace arriba: el BFD detectó la caída en 252 ms, la ruta estática salió de la tabla de reenvío en 252 ms y la ruta aprendida por BGP en 325 ms — con el hold time del BGP en 30 segundos. Sin el BFD, ninguna de las dos salió en 12 segundos.

# Los comandos

Dentro de `bfd`:

| Comando | Qué hace |
|---------|----------|
| `peer <dirección> [multihop] [local-address <dirección>] [interface <interfaz>] [vrf <nombre>]` | una sesión con un vecino; entra en su bloque |
| `profile <nombre>` | un conjunto de tiempos con nombre, que usan sesiones y protocolos; entra en su bloque |
| `exit`  | sale del bloque |

Dentro de un `peer` o de un `profile`:

| Comando | Qué hace |
|---------|----------|
| `detect-multiplier <2-255>` | cuántos paquetes perdidos hasta que la sesión se cae (por defecto 3) |
| `receive-interval <10-4294967>` | el intervalo más lento en que este equipo quiere recibir, en ms (por defecto 300) |
| `transmit-interval <10-4294967>` | el intervalo más rápido en que este equipo envía, en ms (por defecto 300) |
| `echo-mode` | envía paquetes de eco que el vecino devuelve; solo IPv4, a menos que el vecino también sea FRR |
| `echo receive-interval` y `echo transmit-interval` | los intervalos del eco, en ms (por defecto 50) |
| `passive-mode` | espera a que el vecino hable primero |
| `minimum-ttl <1-254>` | solo multihop: el menor TTL aceptado (por defecto 254) |
| `shutdown` | mantiene la sesión caída, conservando la configuración |
| `profile <nombre>` | solo dentro de un `peer`: la sesión usa los tiempos de ese perfil; lo que se configure en la propia sesión vale por encima |

El mismo `profile <nombre>` quiere decir dos cosas: en el nivel de `bfd` **crea** el perfil; dentro de un `peer` **usa** el perfil. El prompt muestra dónde está usted.

# Quién pide la sesión

Quien pide la sesión es el protocolo:

* en el BGP, `neighbor <dirección> bfd [profile <nombre>]` ([Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx));
* en una ruta estática, `bfd` después del próximo salto;
* en el OSPF, el OSPFv3 y el IS-IS, en la interfaz, con o sin perfil: `ip ospf bfd`, `ip ospf bfd profile <nombre>` (y `ipv6 ospf6 bfd ...`, `isis bfd ...`). El equipo escribe la línea `bfd` solo antes de la del perfil, porque el FRR rechaza el perfil sin ella.

Un `peer` en el bloque `bfd` sirve para darle a la sesión tiempos propios, y para que exista aunque ningún protocolo la pida.

# API y SNMP

* Las sesiones salen por la API, campo por campo y con un aviso en cada cambio de estado.
* Salen también por SNMP, en la BFD-STD-MIB (RFC 7331), que responde el agente del propio equipo. Una sesión que se cae o vuelve genera los avisos `bfdSessDown` y `bfdSessUp` de la propia MIB (desde la 0.152.3), para cada `snmp trap-host` configurado; vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).
* La configuración del BFD también se lee y se escribe campo por campo por la API: las sesiones y los perfiles del bloque `bfd`, el perfil de BFD de un vecino BGP y el BFD de una ruta estática. Una sesión se identifica por la dirección, el multihop, la dirección local, la interfaz y la VRF, como la identifica el FRR. Eliminar una sesión, un perfil o el bloque entero elimina todo lo que está dentro de ellos.


:::warning
**En un equipo actualizado por una versión de corrección, el BFD solo funciona después del reinicio.** Quien corre las sesiones es el `bfdd`, y lo activa el contenedor de enrutamiento cuando ese contenedor sube en la versión nueva — lo que, en una actualización de corrección, ocurre en el próximo reinicio. Hasta entonces el `commit` rechaza cualquier configuración con `bfd`, diciendo que el `bfdd` no está corriendo y que el reinicio lo activa. Es a propósito: sin el `bfdd`, el BGP y la ruta estática aceptan la palabra `bfd` y no se crea ninguna sesión — el vecino quedaría vigilado por nadie.

:::

# Cómo saber si salió bien

* `show bfd peers` — dos líneas por sesión: dónde corre (salto único o multihop, la interfaz, el origen, el perfil, y si la pidió un protocolo), y luego el estado, hace cuánto tiempo, el intervalo, en cuánto tiempo se cae, el diagnóstico cuando hay uno y cuántas veces se cayó.
* `show bfd peer <dirección>` — cada sesión con ese vecino en detalle: los tiempos de este equipo y los del vecino, el tiempo de detección, el eco, los paquetes que entraron y salieron, y cuántas veces subió y se cayó.

# Próximo paso

* [Ver la tabla de rutas y los daemons](/s/wiki-es/doc/ver-la-tabla-de-rutas-y-los-daemons-essCQ4yAHH)
