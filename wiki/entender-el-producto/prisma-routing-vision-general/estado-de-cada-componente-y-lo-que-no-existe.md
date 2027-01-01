# Estado de cada componente y lo que no existe

Esta página dice lo que ya se verificó en cada parte del producto, lo que todavía no se midió y lo que el producto decidió no hacer. Sirve para quien evalúa el equipo.


:::info
**En pocas palabras:** traducción, enrutamiento, logging, VTY, appliance y el par activo/standby están verificados. **El rendimiento en bits por segundo no se midió.** La sincronización de sesiones y el log por flujo no existen, por decisión.

:::

# Estado por componente

| Componente | Estado |
|------------|--------|
| Núcleo de mapeo determinístico | Verificado contra el modelo de referencia en Python, mapeo por mapeo, el pool entero |
| Dataplane (traducción, handoff, modo BPA, fragmentos, errores ICMP, estado TCP) | Verificado con tráfico inyectado y real |
| Enrutamiento (BGP, OSPF, IS-IS, BFD, política de enrutamiento) | Verificado: las rutas llegan a la FIB de VPP (la tabla de reenvío del dataplane) |
| Logging IPFIX (UDP y TCP) | Verificado con un colector decodificando |
| VTY (`prismash`) | Candidata, `commit`, `rollback`, roles; cada línea se rechaza donde se escribe, incluidas las de enrutamiento |
| Appliance (ISO, kernel, contenedores, tuning) | Cada versión que publica ISO se instala en un disco y se reinicia desde él antes de salir, también en una máquina virtual sin páginas de 1 GB; el self-test reporta listo |
| **Alta disponibilidad** | **Activo/standby implementado** (detalles abajo) |
| **Throughput** | **Bits por segundo NO medidos** (detalles abajo) |

## Alta disponibilidad

El par activo/standby usa **VRRP** (el protocolo que permite a dos equipos compartir una misma dirección de gateway) en la interfaz del dataplane, en IPv4 y en IPv6. Un pool NAT64 también cambia de equipo.

La prueba de aceptación pasa en las tres fallas: uplink desconectado, dataplane detenido y dataplane muerto. Todo suscriptor mantiene su dirección pública y su bloque. Las sesiones **no** se sincronizan: las conexiones en curso se caen.

## Throughput

Medir bits por segundo exige una placa que DPDK maneje de forma nativa. Lo que está medido es el costo de cada paquete, en ciclos de CPU, en los nodos de traducción.


:::info
**Los números medidos en máquina virtual no son capacidad.** Con placa virtio, lo que se mide es el hipervisor, no el equipo. No se afirma ningún número de rendimiento hasta que se mida en una placa real.

:::

# Ausencias deliberadas

No son huecos: son decisiones registradas.

| Lo que no existe | Por qué |
|------------------|---------|
| **Sincronización de sesiones entre los equipos de un par** | El costo: en un equipo de 200 mil suscriptores, replicar cada creación y eliminación de sesión es un flujo comparable al propio log. El activo/standby existe y preserva dirección y bloque; las conexiones en curso se caen |
| **Números de throughput** | No se afirma nada sin medición en hardware |
| **Log por flujo** | Rechazado. Es exactamente lo que el bloque de puertos existe para evitar |
| **NPTv6 y DPI** más allá de lo que un ALG necesita reescribir | Fuera de alcance |
| **Migración gradual de pool** | Daría dos mapeos para un suscriptor, y la aritmética inversa no sabría distinguirlos |

El proyecto permanece en `0.x.x` hasta que se declare listo para producción. Se permiten cambios incompatibles, y se anuncian.

# Ver también

* [Prisma Routing — visión general](/s/wiki-es/doc/prisma-routing-vision-general-ehYILTAs3q)
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — el par, qué preserva la conmutación y qué corta
