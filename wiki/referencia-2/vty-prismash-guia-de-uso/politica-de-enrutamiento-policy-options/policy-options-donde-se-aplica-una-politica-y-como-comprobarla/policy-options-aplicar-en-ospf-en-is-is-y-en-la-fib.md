# policy-options: aplicar en OSPF, en IS-IS y en la FIB

Esta página muestra cómo una política decide qué entra en OSPF y en IS-IS, qué va a la tabla de reenvío (la **FIB**, la tabla que usa el dataplane para mover paquetes) y cuándo el IGP origina la ruta default.


:::info
**En pocas palabras:** `export <política>` en el `router ospf` o en el `router isis` redistribuye solo lo que la política acepta; el resto **no** se exporta. `fib-policy` es la única forma de filtrar lo que OSPF e IS-IS instalan.

:::

# En un IGP: `export <política>`

Dentro del `router ospf` o del `router isis <nombre>`, `export <política>` redistribuye al protocolo lo que la política acepta, y solo eso:

```
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

| Comando | Dónde | Qué hace |
|---------|-------|----------|
| `export <política>` | `router ospf` | Redistribuye a OSPF lo que la política acepta, proveniente de `bgp`, `direct`, `kernel`, `static` o `isis`. |
| `export <política>` | `router isis <nombre>` | Lo mismo para IS-IS, proveniente de `bgp`, `direct`, `kernel`, `static` u `ospf`, en IPv4 e IPv6 y en los dos niveles. |
| `no export <política>` | en ambos | Deshace la exportación. |

* `from protocol` es lo que elige de dónde vino la ruta. Un term sin `from protocol` vale para cualquier origen.
* La exportación cubre todos los orígenes desde el principio: un term agregado después vale sin escribir el `export` de nuevo.
* El `router ospf6` no tiene `export`.
* Una ruta estática puede llevar tag: `<prefijo> next-hop <destino> tag <n>` en el `router static`, y `from tag <n>` coincide con ella. Es la forma de marcar una estática para un `export` o para una condición.

# En la tabla de reenvío: `fib-policy`

En `[edit]`, una política por protocolo decide lo que entra en la tabla de reenvío, después de que el protocolo eligió la ruta:

```
prisma# [edit] fib-policy ospf SO-O-QUE-SERVE
```

| Comando | Qué hace |
|---------|----------|
| `fib-policy bgp\|ospf\|isis\|static <política>` | La ruta que la política rechaza no se instala: el protocolo la conserva, pero el tráfico no la sigue. `set src <dirección>` le da a la ruta instalada la dirección de origen. |
| `no fib-policy <protocolo> <política>` | Deshace. |

* Así se filtra lo que OSPF e IS-IS instalan: el enrutamiento no tiene filtro de entrada dentro de esos protocolos.
* Vale para IPv4 e IPv6.
* Una `fib-policy` solo acepta `set src`, y nada que solo tenga BGP.

# El default de OSPF y de IS-IS

| Comando | Dónde | Qué hace |
|---------|-------|----------|
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <política>` | `router ospf` | Sin `always`, origina la default mientras haya una ruta que la política acepte, entre las que OSPF redistribuye. Con `always`, siempre, con los `set` de la política. |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <política>` | `router isis <nombre>` | La política se aplica a la propia ruta default: si la acepta, la default se origina con sus `set`; si la rechaza, no. |

Aquí el protocolo elige las rutas que mira, y `from protocol` se rechaza.


:::warning
En una exportación hacia OSPF o IS-IS, un term que habla de algo que solo tiene BGP (community, AS-path, preferencia local, siguiente salto) se rechaza. La lista completa está en [policy-options: qué se rechaza](/s/wiki-es/doc/policy-options-que-se-rechaza-HrmZmDACf6).

:::

# Cómo saber si salió bien

`show policy` muestra `ospf export`, `fib-policy static` u `ospf default-information` en la línea `applied:` de la política.

# Ver también

* [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) — la página que reúne este tema
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — OSPF e IS-IS
