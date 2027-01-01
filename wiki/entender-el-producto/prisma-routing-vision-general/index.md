# Prisma Routing — visión general

Prisma Routing es un enrutador por software con CGNAT integrado. Esta página dice qué es el producto, de qué está hecho y qué deliberadamente no hace, para quien lo está evaluando o necesita explicarle el equipo a alguien.


:::info
**En pocas palabras:** un appliance Debian, instalado a partir de una ISO, que reenvía paquetes con **VPP/DPDK**, enruta con **FRR** y hace CGNAT dándole a cada suscriptor un **bloque de puertos**. El log baja a un registro por bloque (BPA) o a cero (determinístico).

:::

# De qué está hecho

* **VPP/DPDK** es el **plano de datos** (*dataplane*): la parte que reenvía y traduce cada paquete, a alta velocidad.
* **FRR** es el **plano de control**: la parte que habla los protocolos de enrutamiento (BGP, OSPF, IS-IS) y decide las rutas.
* Todo se entrega como **appliance Debian**, instalable a partir de una ISO.

El diferencial es el **CGNAT por bloque de puertos**. En lugar de registrar cada flujo NAT, el equipo le da a cada suscriptor un **bloque contiguo de puertos**. Eso reduce el log de terabytes a:

* un registro por bloque con **BPA** (*Bulk Port Allocation*, bloques asignados bajo demanda);
* **cero** con el **determinístico** (bloque calculado por fórmula).

# Por qué bloque de puertos

El Marco Civil (Ley 12.965/2014 de Brasil; los requisitos de retención varían según el país) exige un año de retención de los registros de conexión. El log por flujo en CGNAT genera un volumen impracticable.

Este equipo **exporta** los registros y no guarda ninguno. Quien los guarda durante el año es el **colector** (el servidor externo que recibe y archiva los registros). Usted elige la forma por pool:

| Modo | Cómo sale el bloque | Qué se exporta |
|------|---------------------|----------------|
| **Determinístico** (`mode deterministic`) | La dirección pública y el bloque se *calculan* a partir de la definición del pool | Nada: no existe evento de asignación. Excepción: los bloques de una `reserve`, que la fórmula no produce, se exportan uno por uno |
| **BPA** (`mode bpa`) | Se asigna dinámicamente, bajo demanda y en escalones | Un registro IPFIX por asignación y por liberación (RFC 8158), no por flujo |

En el determinístico, la prueba entregada a una autoridad es *"el algoritmo, más la configuración vigente en ese instante"*. Por eso el equipo mantiene un trail fechado de la configuración.

BPA es solo el modo dinámico: el determinístico no es un tipo de BPA. Los dos juntos son el *CGNAT por bloque de puertos*.

# Más allá del CGNAT de IPv4

* [**NAT64**](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS): suscriptores solo IPv6 saliendo por el mismo espacio público, en los mismos bloques de puertos.
* **Terminación PPPoE**: el equipo termina suscriptores PPPoE, autenticados por RADIUS y traducidos por el CGNAT.
* **Monitoreo** por SNMP.
* Una [API gRPC de gestión](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu), desactivada por defecto, que permite a un sistema externo configurar y leer el equipo con las mismas reglas de la VTY.

# Dimensionamiento en una línea

* 200 mil suscriptores en modo determinístico con bloques de 512 puertos exigen un `/21` de IPv4 público. BPA con sobresuscripción necesita mucho menos.
* El mínimo es **6 GB de RAM** (8 recomendados) y una CPU con **SSE4.2**. Con menos de 6 GB el equipo arranca y no reenvía nada.
* La memoria que el CGNAT recibe para sesiones es un número que usted define.

# Páginas de esta parte

| Página | Responde |
|--------|----------|
| [Arquitectura: qué corre en cada contenedor](/s/wiki-es/doc/arquitectura-que-corre-en-cada-contenedor-h01OrQ1213) | Cómo se dividen en el equipo el dataplane, el enrutamiento, la gestión y el sistema base |
| [Estado de cada componente y lo que no existe](/s/wiki-es/doc/estado-de-cada-componente-y-lo-que-no-existe-dzL8jzkYYe) | Lo que ya se verificó, lo que no se midió y las ausencias deliberadas |

El proyecto permanece en `0.x.x` hasta que se declare listo para producción. Se permiten cambios incompatibles, y se anuncian.

# Ver también

* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — la aritmética detrás
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — el par, qué preserva la conmutación y qué corta
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — RAM, CPU y direcciones públicas para su caso
* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ) — donde esto se vuelve una máquina en servicio
