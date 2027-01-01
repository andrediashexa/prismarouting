# Fragmentos y errores ICMP

Esta página explica dos causas de fallas difíciles de diagnosticar: los paquetes fragmentados y los avisos de error ICMP. El equipo ya trata las dos solo; aquí usted ve qué buscar cuando aparece el síntoma.


:::info
**En pocas palabras:** el equipo asocia cada fragmento a la sesión correcta y reescribe el paquete que va dentro de los errores ICMP, con los checksums correctos. No hay nada que configurar. Para TCP, `tcp-mss` en el pool es una protección adicional.

:::

# Fragmentos

Un paquete grande puede cortarse en **fragmentos** en el camino. Solo el primer fragmento lleva el **encabezado de capa 4** (donde están los puertos). Los demás no tienen puerto para asociarlos a una sesión.

Sin tratamiento, esos fragmentos se descartan, y el DNS grande, las VPN y los juegos fallan **de forma intermitente**, el síntoma más difícil de diagnosticar que existe.

El equipo hace un **reensamblado virtual superficial**: guarda los puertos del primer fragmento y los agrega a los siguientes. No hay nada que configurar; está activo en el camino.


:::info
Este tratamiento tiene un modo de falla caro: si los puertos guardados se leen en el orden de bytes equivocado, el nodo no encuentra la sesión y abre otra, **quemando un puerto por fragmento**. Un suscriptor que fragmenta mucho agota su propio bloque solo. Si usted ve a un suscriptor consumiendo puertos sin tráfico que lo justifique, es la primera hipótesis que hay que revisar.

:::

# Errores ICMP: por qué algunos sitios no cargan

Un error ICMP (*fragmentation needed*, *time exceeded*, *destination unreachable*) no es un paquete sobre sí mismo. Lleva **dentro** una copia del paquete que causó el error, y es esa copia incrustada la que dice de qué sesión habla. La dirección que va ahí dentro es la del suscriptor, privada, escrita antes de la traducción.

Un equipo que traduce el encabezado de afuera e ignora el de adentro le entrega al suscriptor un aviso sobre una conexión que no reconoce. Su pila lo descarta, y el aviso se pierde. Se rompen dos cosas:

| Lo que se pierde | El síntoma que llega a soporte |
|------------------|--------------------------------|
| PMTUD (*fragmentation needed*) | "algunos sitios no cargan": la conexión abre, intercambia poco y se traba en el primer paquete grande |
| *time exceeded*  | el `traceroute` del suscriptor deja de funcionar |

**PMTUD** es el mecanismo por el cual la computadora descubre el paquete más grande que cabe en el camino: un router que no puede pasar el paquete devuelve un *fragmentation needed* que dice el tamaño que cabría.

Este equipo reescribe el paquete incrustado. Y reescribe junto con él lo que casi todo el mundo olvida: el **checksum del ICMP cubre el paquete incrustado entero**, incluso el checksum del encabezado IP que está ahí dentro. Traducir con el checksum equivocado es peor que no traducir: la pila del suscriptor descarta el paquete, el PMTUD sigue roto, y el contador del equipo dice que salió bien.


:::info
Para TCP común existe una segunda red de protección, el *MSS clamp* (`tcp-mss` en el pool), que evita el problema antes de que necesite un aviso. **Dentro de un túnel no existe MSS que ajustar**, y ahí el error ICMP es la única señal que tiene el suscriptor. Ese caso se detalla en [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu), con lo que le exige a usted y dónde se detiene.

:::

# Síntoma, causa y qué hacer

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| Suscriptor consume puertos sin tráfico que lo justifique | fragmentos que abren cada uno una sesión nueva | es la primera hipótesis que hay que revisar: vea las sesiones en `show cgnat subscriber <ip-interno>` |
| La conexión TCP se traba en el primer paquete grande | PMTUD          | revise si el pool tiene `tcp-mss` |
| La VPN conecta y se traba en el primer archivo grande | PMTUD dentro del túnel | vea [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu) |

# Ver también

* [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) — la visión general
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el campo `tcp-mss`
