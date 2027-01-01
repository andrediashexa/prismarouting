# policy-options: set, then y no

Esta página lista qué cambia un term en la ruta (`set`), cómo termina la evaluación (`then`) y cómo deshacer cada parte (`no`).


:::info
**En pocas palabras:** cambiar la ruta es siempre `set`, y los `set` solo valen cuando el term coincide. El `then` solo indica el final: `accept`, `reject`, `next term` o `next policy`. A diferencia de Junos, `then local-preference 200` se rechaza.

:::

# Un ejemplo comentado

```
policy-options
 policy-statement DO-TRANSITO
  term preferido
   from prefix-list CLIENTES
   set local-preference 200
   set community add MARCA
   then accept
   exit
  term resto
   then next policy
   exit
  exit
 exit
```


1. `term preferido`: la ruta de la lista recibe preferencia local 200 y la community `MARCA`, se acepta, y no se lee ningún term siguiente.
2. `term resto`: sin `from`, coincide con todo lo demás; `then next policy` pasa la ruta a la próxima política de la cadena (o, si está sola, al comportamiento por defecto del lugar).

# `set`: atributos de BGP

| Acción | Argumento | Qué hace |
|--------|-----------|----------|
| `set local-preference` | `<0-4294967295>`, `+<n>` o `-<n>` | La preferencia local de BGP, o sumada o restada a la que tiene la ruta. |
| `set med` | `<0-4294967295>`, `+<n>`, `-<n>` o `igp` | El MED de BGP. `igp` usa la métrica del IGP hasta el siguiente salto. |
| `set weight` | `<0-65535>` | El peso, que solo vale en este equipo y pesa antes que la preferencia local. |
| `set origin` | `igp`, `egp` o `incomplete` | El atributo origin. |

# `set`: communities y AS-path

| Acción | Argumento | Qué hace |
|--------|-----------|----------|
| `set community` | `add <nombre>` | Agrega las communities del conjunto a las que la ruta ya tiene. |
| `set community` | `set <nombre>` | Reemplaza las communities de la ruta por las del conjunto. |
| `set community` | `delete <nombre>` | Quita de la ruta las communities del conjunto. |
| `set large-community` | `add`, `set` o `delete` `<nombre>` | Agrega, reemplaza o quita las large communities del conjunto. |
| `set extended-community` | `add` o `set` `<nombre>` | Agrega o reemplaza las extended communities del conjunto. No hay `delete`: el enrutamiento no sabe quitar extended communities por lista. |
| `set as-path-prepend` | `<asn>...` | Antepone esos ASN, en el orden escrito. |
| `set as-path-prepend` | `last-as <1-10>` | Repite el primer AS del camino (el del vecino) esa cantidad de veces. |
| `set as-path` | `remove-private` | Quita del AS-path todo AS privado (64512 a 65534 y 4200000000 a 4294967294), dondequiera que esté, incluso el del propio vecino. |

# `set`: métrica, tag y siguiente salto

| Acción | Argumento | Qué hace |
|--------|-----------|----------|
| `set metric` | `<0-4294967295>` | La métrica: el MED en BGP, el costo en OSPF e IS-IS. |
| `set metric-type` | `1` o `2` | El tipo de la ruta externa en OSPF. Solo en un `export` hacia OSPF o en el `default-information` de OSPF. |
| `set tag` | `<0-4294967295>` | La tag de la ruta. |
| `set next-hop` | `<dirección>` | El siguiente salto en BGP, IPv4 o IPv6. |
| `set next-hop` | `self`    | En un `export`, anuncia este equipo como siguiente salto. |
| `set next-hop` | `peer-address` | En un `import`, usa la dirección del vecino como siguiente salto. |
| `set next-hop` | `discard` | Descarta el tráfico hacia el prefijo. Vea abajo. |
| `set src` | `<dirección>` | La dirección de origen que lleva la ruta instalada en Linux, para lo que el propio equipo envía por ella. Solo en una `fib-policy`. Un term con `set src` IPv4 vale solo para rutas IPv4, como si tuviera `from family inet` (y lo mismo para IPv6). |

`**set next-hop discard**` **(RTBH).** Es el blackhole disparado remotamente: un vecino marca un prefijo y el tráfico hacia él se descarta. El siguiente salto pasa a ser 192.0.2.1 (o 100::1 en IPv6), que el equipo resuelve a un blackhole.


:::warning
En un vecino eBGP directo, `set next-hop discard` necesita `neighbor <vecino> disable-connected-check`. Sin eso el enrutamiento no resuelve ese siguiente salto, la ruta no se instala y el tráfico sigue la ruta menos específica. El `commit` lo rechaza e indica la línea que falta.

:::

Los `set` solo se aplican cuando el term coincide.

# `then`: cómo termina el term

| Comando | Qué hace |
|---------|----------|
| `then accept` | Acepta la ruta, con los `set` del term, y **detiene** la evaluación. |
| `then reject` | Rechaza la ruta y detiene la evaluación. |
| `then next term` | Aplica los `set` y sigue al siguiente term. |
| `then next policy` | Aplica los `set` y pasa la ruta a la siguiente política de la cadena. En una política sola, vale el comportamiento por defecto del lugar donde se aplica. |
| sin `then` | Lo mismo que `then next term`. |

* Un term tiene un solo `then`: escribir otro reemplaza al anterior.
* Cambiar la ruta es siempre `set`. A diferencia de Junos, `then` no lleva acción: `then local-preference 200` se rechaza, y la forma correcta es `set local-preference 200` con `then accept`.

# `no` dentro del term

| Comando | Qué hace |
|---------|----------|
| `no from <condición>` | Quita esa condición. |
| `no set <acción>` | Quita esa acción. |
| `no then <como>` | Quita el `then`, y el term vuelve a seguir al siguiente. |

El `no` lleva la declaración completa, tal como se escribió: `no from prefix-list CLIENTES`, no `no from`.

# Próximo paso

* [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) — poner la política a funcionar
