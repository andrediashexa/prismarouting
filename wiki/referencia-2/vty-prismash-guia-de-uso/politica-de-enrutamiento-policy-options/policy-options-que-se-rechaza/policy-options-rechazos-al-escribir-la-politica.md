# policy-options: rechazos al escribir la política

Esta página lista lo que se rechaza **en el prompt** mientras usted escribe listas, communities, condiciones y acciones. Nada de lo que se rechaza aquí se guarda en la candidata.


:::info
**En pocas palabras:** el mensaje indica el formato correcto. En la mayoría de los casos lista lo que acepta esa palabra: lea la línea y escríbala de nuevo.

:::

# Un ejemplo

```
prisma# [edit policy-options] community C members 70000:1
```

El equipo responde `'70000:1' is not a community: ASN:value, each 0-65535`. Cada parte de una community llega hasta 65535; para números mayores, use una `large-community`.

# Nombres y listas

| Usted escribió | El equipo dice |
|----------------|----------------|
| Un nombre con un carácter fuera de lo permitido o con más de 32 | `prefix-list '<nombre>': not a name` (o el tipo que sea), y debajo `a name is letters, digits, '.', '_' and '-', at most 32 characters`. El prompt sigue en el nivel en que estaba. |
| `10.0.0.1/8` en una lista o en un `route-filter` | `'10.0.0.1/8' is not a network (address/length, host bits zero)` |
| `community C members 70000:1` | `'70000:1' is not a community: ASN:value, each 0-65535` |
| `large-community L members 1:2` | `'1:2' is not a large community: ASN:value:value, each 0-4294967295` |
| `extended-community E members xx:1:2` | `'xx:1:2' is not an extended community: rt:<asn>:<value> or soo:<asn>:<value>, or an address in place of the ASN` |
| Una expresión de as-path que no compila | `the expression does not compile`, con el motivo |
| Una `route-map` o lista con nombre que empieza por `PO-` | `the PO- names belong to policy-options; nothing staged` |

# Condiciones `from`

| Usted escribió | El equipo dice |
|----------------|----------------|
| `from route-filter 10.0.0.0/8 between` | `route-filter: exact, orlonger, longer or upto /<length>` |
| `from route-filter 10.0.0.0/8 upto /4` | `the length is between 8 and 32` |
| `from protocol rip` | `from protocol: bgp, ospf, isis, static, direct or kernel` |
| `from metric 99999999999` | `from metric <0-4294967295>` |
| `from family ipx`, `from origin bgp`, `from validation-state good` | La lista de lo que acepta la condición |
| Una condición que no existe | `from:` seguido de la lista de condiciones |
| Un segundo `from policy` en el mismo term | `a term calls one policy` |

# Acciones `set` y `then`

| Usted escribió | El equipo dice |
|----------------|----------------|
| `set extended-community delete E` | `set extended-community add\|set <name>`: el enrutamiento no quita extended communities por lista |
| `set next-hop abc` | `set next-hop: 'abc' is not an address` |
| Una acción que no existe | `set:` seguido de la lista de acciones |
| `then next hop` | `then: accept, reject, next term or next policy; a change to the route is 'set ...'` |

# Quitar

| Usted escribió | El equipo dice |
|----------------|----------------|
| `no` de algo que no existe | `policy-options has no such statement; nothing removed`, con la declaración |

# Próximo paso

* [policy-options: rechazos al aplicar la política](/s/wiki-es/doc/policy-options-rechazos-al-aplicar-la-politica-HtLTyaGXbx)
