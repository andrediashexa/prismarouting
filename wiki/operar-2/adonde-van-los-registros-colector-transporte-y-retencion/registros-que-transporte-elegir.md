# Registros: qué transporte elegir

Esta página compara las tres formas en que los registros del CGNAT salen del equipo y lo ayuda a elegir. Los tres pueden estar activos al mismo tiempo, y todos se configuran en `nat` > `cgnat`.


:::info
**En pocas palabras:** para la retención legal, use **IPFIX sobre TCP** si el colector lee IPFIX, o **syslog RFC 5424 sobre TCP** si solo lee syslog. El UDP puede quedar al lado, como telemetría.

:::

**IPFIX** es un formato estándar para exportar registros de red en binario. **Syslog** es el formato de texto que lee la mayoría de los colectores.

# Resumen

| Transporte | Sirve para | Puerto por defecto |
|------------|------------|--------------------|
| IPFIX sobre UDP | telemetría: con congestión pierde registros sin aviso, y no lleva la identidad del suscriptor | 4739               |
| IPFIX sobre TCP | **retención legal**: desborde en disco, reenvío en orden, identidad del suscriptor en el registro | 4739               |
| syslog RFC 5424 sobre TCP | el colector que solo lee syslog, que es la mayoría; misma garantía que el IPFIX sobre TCP | 601                |

# IPFIX sobre UDP

* **Comando:** `logging udp <coletor> src <origem> [port <n>]` y `logging enable`.
* **Por dónde sale:** por el contenedor de log, desde un socket atado a la dirección `src`. Sale por el propio dataplane cuando el exportador está en una VRF, cuando el contenedor no puede usar el `src` o cuando no está en marcha.
* **Qué tiene que estar correcto:** el colector alcanzable desde el `src`. El `src` es obligatorio: una dirección que el colector reconozca como de este equipo.

# IPFIX sobre TCP

* **Comando:** `logging tcp <coletor> [port <n>]`.
* **Por dónde sale:** por el Linux del equipo, desde el contenedor de log (desde el propio dataplane, si el contenedor no está en marcha).
* **Qué tiene que estar correcto:** el colector alcanzable por las rutas del Linux.

`logging tcp` no cuenta como destino para `logging enable`. Son dos caminos separados, y `enable` activa el de UDP.

# Syslog RFC 5424 sobre TCP

* **Comando:** `logging syslog <coletor> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]`.
* **Por dónde sale:** por el Linux del equipo, por el mismo camino del IPFIX sobre TCP.
* **Qué tiene que estar correcto:** el colector alcanzable por las rutas del Linux, y un número de empresa (PEN) de la IANA, obligatorio.

# Firewall en los transportes TCP

Los dos transportes TCP abren la conexión **desde el equipo**. Lo que tiene que estar abierto es el puerto del colector, en su firewall y en cualquiera que haya en el camino. Un intento que falla se repite cada 5 segundos.


:::warning
**Una retención legal solo por UDP es una retención con huecos.** Un datagrama perdido es un registro perdido, sin nada en el equipo ni en el colector que lo delate. Perder un `natEvent 17` (la liberación) hace que la consulta natural apunte al suscriptor equivocado. Use TCP o syslog para la retención; el UDP, si quiere, al lado.

:::

# Próximo paso

[Registros: qué tiene que guardar el colector](/s/wiki-es/doc/registros-que-tiene-que-guardar-el-colector-8JT47RIQQO)
