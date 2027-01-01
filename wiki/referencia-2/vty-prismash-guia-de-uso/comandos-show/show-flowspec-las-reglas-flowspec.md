# show flowspec: las reglas FlowSpec

Esta página muestra cómo ver las reglas BGP FlowSpec que enviaron los vecinos y lo que hizo el equipo con cada una. Úsela al activar la mitigación de ataques por FlowSpec o cuando una regla no está descartando lo que debería.


:::info
**En pocas palabras:** **FlowSpec** (RFC 8955 y 8956) es una forma de enviar, por BGP, reglas de filtro ("descarte todo lo de tal origen hacia tal puerto"). **Recibir no es aplicar:** no se descarta nada hasta que usted indique, con `flowspec interface` y `flowspec peer`, de quién aceptar y dónde aplicar. `show flowspec` dice el estado de cada regla; solo `enforced` quiere decir que el dataplane tiene la regla.

:::

# Lo que lista la pantalla

`show flowspec` lista cada regla BGP FlowSpec que guarda `bgpd` (el BGP de FRR):

* de qué vecino vino;
* qué manda hacer;
* qué coincide;
* el **estado**.

La familia solo existe para un vecino que usted activó: `address-family ipv4 flowspec` (o `ipv6 flowspec`) y `neighbor <endereço> activate`.

# Ejemplo: de quién aceptar y dónde aplicar

```
flowspec interface vppwan0
flowspec peer 10.0.0.2
flowspec peer 10.0.0.2 maximum-rules 200
flowspec maximum-rules 500
```

* `flowspec interface vppwan0` aplica las reglas aceptadas en la entrada de `vppwan0`.
* `flowspec peer 10.0.0.2` acepta las reglas de ese vecino.
* `flowspec peer 10.0.0.2 maximum-rules 200` limita ese vecino a 200 reglas.
* `flowspec maximum-rules 500` es el techo del equipo entero.

## Los techos

* `flowspec maximum-rules` es el techo del equipo: 1000 si no se indica nada.
* `flowspec peer <dirección> maximum-rules <n>` es el techo de ese vecino dentro de él, para que un vecino que envía miles de reglas no ocupe el lugar de los demás.
* Solo cuenta la regla que se está aplicando.
* Las que pasan el techo aparecen como `refused`, con el motivo: `more than 200 rules from 10.0.0.2`.
* Ese límite protege el dataplane, no la memoria de `bgpd`.

# Cómo leer el estado

| Estado | Quiere decir |
|--------|--------------|
| `received` | `bgpd` tiene la regla; ningún `flowspec peer` la acepta, o no se configuró nada: **no se está aplicando** |
| `pending` | El equipo eligió la regla y el dataplane todavía no confirmó que la tiene |
| `enforced` | El dataplane **devolvió** la regla cuando el equipo lo leyó: se descarta en la entrada de cada `flowspec interface` |
| `refused` | La regla se rechazó, y la línea `dataplane` dice por qué, con el nombre de lo que falta |

`enforced` solo aparece cuando el equipo leyó la regla de vuelta de VPP (el motor del dataplane). El equipo nunca dice "aplicada" porque tenía la intención de aplicarla.

**Cuánto ya coincidió.** Debajo de cada regla aplicada aparece `matched <n> packets, <n> bytes; dropped <n>`, actualizado cada 10 segundos, sin detener el tráfico. Solo la redirección no se cuenta.

# Lo que sabe hacer el dataplane

## Acciones

| Acción | Qué hace |
|--------|----------|
| `drop` | Descarta |
| `rate-limit` | Limita la tasa, con un policer de VPP: deja pasar lo que cabe y descarta el excedente (una ráfaga de una décima de segundo, nunca menos de 3000 bytes) |
| `mark` | Reescribe el DSCP y no limita nada |
| Redirección a una VRF | Hace que el tráfico se enrute por la VRF que declara `rt redirect import <rt>` en `router bgp <AS> vrf <nombre>`, `address-family ipv4 unicast`. Si ninguna o más de una lo declara, la regla se rechaza |

La tasa y la marcación son un policer de VPP, activado por un clasificador de entrada.

## Lo que se puede hacer coincidir

**Por la ACL**, cada componente con **un** operando:

* prefijo de origen y de destino;
* protocolo;
* puerto (de origen, de destino o cualquiera de los dos);
* tipo y código ICMP;
* *un* bit de flag TCP.

**Por el clasificador de entrada de VPP**, lo que la ACL no expresa:

* tamaño de paquete;
* DSCP;
* tipo de fragmento;
* rangos de puerto, de tamaño, de tipo y de código.

El clasificador acepta hasta 64 sesiones por regla; por encima de eso la regla se rechaza, nunca se aproxima. Vale para IPv4 sin opciones y para IPv6, siempre sin tag de VLAN. En IPv6 también compara la etiqueta de flujo (*flow label*); un paquete con cabecera de extensión, salvo la de fragmento, no coincide con una regla de protocolo o puerto. Una regla de puerto sin protocolo vale para TCP y UDP.

## Lo que se rechaza o queda pendiente

* Una regla con más de un operando en un componente (`= 53 , = 80`) se rechaza, porque FRR imprime el "y" y el "o" de la misma forma y el equipo no adivina.
* Las reglas de tamaño, DSCP, fragmento, rango, tasa, marcación y redirección solo valen en un puerto Ethernet común. En subinterfaz, túnel o loopback, se rechazan.
* Si `traffic-steering` ya usa la misma interfaz, la redirección queda `pending`, con el motivo.
* Una regla con dos de esas acciones juntas, o con muestreo, se rechaza.
* La redirección a una IP y la redirección de una regla IPv6 se rechazan, cada una por su nombre.

# Las protecciones antes de aplicar

**Quién puede hablar de qué destino.** Antes de aplicar, el equipo verifica si ese vecino **puede** hablar de ese destino (RFC 8955 y 9117). Tiene que ser quien anuncia la ruta de ese destino, o la regla tiene que haber nacido dentro de su red (iBGP, AS path vacío). Lo que no pasa aparece como `refused`, con el motivo.

Si su sistema de mitigación está en otro AS, no anuncia esas rutas: use `flowspec peer <dirección> validation off` solo para él.

**Dos vecinos con la misma regla.** Cuando dos vecinos aceptados anuncian la misma regla, vale la acción del mejor camino de BGP.

**Las direcciones del propio equipo.**

* Una regla cuyo destino **es** una dirección del propio equipo se rechaza.
* Una cuyo prefijo solo **contiene** una (el gateway de la red atacada, por ejemplo) se aplica con esa dirección liberada antes del `drop` (o del policer), para no tirar el BGP ni el acceso de gestión.
* Esto vale también para las reglas del clasificador. Hasta la 0.162.6, no tenían esa protección.

# Cuándo sale la regla

* La regla sale del dataplane en hasta una vuelta del vigilante (10 s) después de que el vecino la retira o de que la sesión cae.
* Un equipo en el que `bgpd` no responde dice que **no responde**, y eso es distinto de `no FlowSpec rule received`.


:::warning
**Límite de FRR:** una regla que el propio `bgpd` no logra leer (por ejemplo, un operando `!=` en un puerto) hace que FRR 10.7.1 tire la sesión del vecino con un error de UPDATE. Esto es de FRR, y el equipo no puede evitarlo.

:::

# El historial de las reglas

Para saber qué pasó y cuándo, use `show log kind flowspec`. Cada regla aplicada, rechazada o retirada se convierte en un evento, con el vecino, la regla y el motivo. Más de 10 reglas del mismo vecino que cambian juntas se convierten en un solo evento, con la cantidad.

# Ver también

* [show log: qué pasó en el equipo](/s/wiki-es/doc/show-log-que-paso-en-el-equipo-Q8eKCE3ces) — el registro de eventos
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
