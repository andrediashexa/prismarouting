# Memoria para la tabla BGP completa

Esta página es para quien va a recibir la tabla BGP completa de uno o más tránsitos. En ese caso 6 GB no alcanzan: el enrutamiento solo pasa a ocupar más de un gigabyte.


:::info
**En pocas palabras:** una tabla IPv4 llena ocupa cerca de 1,4 GB. Use 16 GB de RAM con un tránsito lleno, y 32 GB con dos tránsitos más IPv6.

:::

# Cuánto ocupa el enrutamiento

6 GB es el piso de un equipo que **no** carga la tabla llena. Al recibir una tabla IPv4 completa de un tránsito, el enrutamiento solo pasa a ocupar cerca de **1,4 GB** de RAM.

Medido con una sesión y un millón de prefijos: el `bgpd` quedó con \~840 MB y el `zebra` con \~550 MB, contra 37 MB sumados en un equipo que solo recibe ruta por defecto. Cada tránsito adicional con tabla llena suma de nuevo, e IPv6 suma por encima.

| Escenario de peering | RAM solo para el enrutamiento | Piso recomendado de la máquina |
|----------------------|------------------------------:|-------------------------------:|
| Solo ruta por defecto | \~40 MB                       | 6 GB                           |
| Una tabla IPv4 llena | \~1,4 GB                      | 16 GB                          |
| Dos tránsitos con tabla llena, más IPv6 | más que eso                   | 32 GB                          |

# Por qué 8 GB es poco

El dataplane reserva la mayor parte de la RAM en hugepages (páginas grandes de memoria solo para él). Sin ajuste, deja `máx(2, RAM/4)` GB para todo lo demás. `system memory control-plane <GB>` cambia ese número (vea [Núcleos y memoria: lo que usa el dataplane](/s/wiki-es/doc/nucleos-y-memoria-lo-que-usa-el-dataplane-qU0EygjW10), sección *Memoria por rol*).

En un equipo de 6 GB eso son 2 GB, y una tabla llena sola ya ocupa casi todo. Por eso 8 GB ya es poco y 16 GB es el número sensato.


:::info
**No existe un límite de memoria configurado para el enrutamiento, y eso es deliberado.** Un límite ajustado no hace más lento al BGP: mata al `bgpd` en medio de la convergencia, el servicio se reinicia cinco segundos después, converge de nuevo y muere de nuevo.

Quien protege al equipo es el otro lado. El dataplane está fuera de la elección del OOM killer (el mecanismo del kernel que mata un proceso cuando falta memoria). Si falta memoria, el kernel elige el propio proceso de enrutamiento que creció, y el equipo sigue reenviando con lo que ya aprendió. El self-test de arranque dice en pantalla si esa protección está activa.

:::

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx)
* Vuelva a [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd)
