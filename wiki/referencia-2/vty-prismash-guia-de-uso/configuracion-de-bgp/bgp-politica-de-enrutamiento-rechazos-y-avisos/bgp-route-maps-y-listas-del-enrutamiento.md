# BGP: route-maps y listas del enrutamiento

`policy-options` es la forma recomendada de escribir una política, pero no la única: las route-maps y las listas del propio enrutamiento siguen siendo aceptadas. Esta página muestra lo que el `prismash` verifica en ellas.


:::info
**En pocas palabras:** un vecino usa `neighbor <vecino> route-map <nombre> in|out` y `neighbor <vecino> prefix-list <nombre> in|out`. Las listas y las route-maps se escriben en la raíz del modo de configuración. Lo que no está en las tablas de abajo también llega al enrutamiento, marcado con `<- not checked`.

:::

# Un ejemplo comentado

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```

* `route-map RM-TRANSITO-IN deny 5` es una cláusula: con `match rpki invalid`, descarta las rutas inválidas.
* `route-map RM-TRANSITO-IN permit 10`, sin `match`, deja pasar todo lo demás.
* `neighbor ... route-map RM-TRANSITO-IN in` la aplica en la entrada del vecino.

(Más sobre RPKI en [BGP: validación de origen (RPKI)](/s/wiki-es/doc/bgp-validacion-de-origen-rpki-nI5ucJ9ESw).)

# Las listas y las route-maps

Se escriben en la raíz del modo de configuración:

| Comando | Qué crea |
|---------|----------|
| `ip prefix-list <nombre> ...` e `ipv6 prefix-list <nombre> ...` | Una lista de prefijos, con `permit`/`deny` y rango `ge`/`le`. |
| `bgp as-path access-list <nombre> ...` | Una lista de expresiones de AS-path. |
| `bgp community-list <nombre> ...` y `bgp large-community-list <nombre> ...` | Una lista de communities o de large communities. |
| `route-map <nombre> permit\|deny <seq>` | Una cláusula de route-map. Entra en ella. |

# Dentro de una cláusula: `match`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `match ip address prefix-list` | `<lista>` | Rutas IPv4 cuyo prefijo está en la lista. |
| `match ip next-hop prefix-list` | `<lista>` | Rutas IPv4 cuyo próximo salto está en la lista. |
| `match ipv6 address prefix-list` | `<lista>` | Rutas IPv6 cuyo prefijo está en la lista. |
| `match rpki` | `valid`, `invalid` o `notfound` | Por el estado de la validación de origen. |
| `match as-path` | `<lista>` | Por el AS-path. |
| `match community` y `match large-community` | `<lista>` | Por las communities. |
| `match metric` | `<0-4294967295>` | Por el MED. |
| `match peer` | `<vecino>` | Por el vecino que envió la ruta. |

# Dentro de una cláusula: `set` y control

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `set local-preference` | `<0-4294967295>` | Qué camino prefiere este equipo; gana el mayor. |
| `set metric` | `<valor>`, `+`/`-` valor, `rtt`, `+rtt`, `-rtt`, `igp` o `aigp` | El MED enviado, reemplazado o ajustado. |
| `set community` y `set large-community` | `<AS:NN> [additive]` | Las communities que se llevan. `additive` mantiene las que ya estaban. |
| `set next-hop` | `<A.B.C.D>` | El próximo salto anunciado. |
| `set as-path prepend` y `set as-path exclude` | `<asn> [<asn> ...]` | Alarga el camino, o le quita AS. |
| `set weight` | `<0-4294967295>` | La preferencia local de este equipo, nunca anunciada. |
| `set origin` | `igp`, `egp` o `incomplete` | El atributo de origen. |
| `call`  | `<route-map>` | Ejecuta otra route-map antes de decidir. |
| `on-match next` u `on-match goto <seq>` |           | Qué hacer cuando la cláusula coincide. |
| `description` | `<texto>` | Para qué sirve la cláusula. |

Los detalles (el orden de las cláusulas, lo que se rechaza, el rango `ge`/`le`, las expresiones de AS-path) están en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).


:::warning
Una route-map citada en un vecino y nunca definida se rechaza: el enrutamiento negaría todo en silencio. Vea [BGP: lo que se rechaza antes del enrutamiento](/s/wiki-es/doc/bgp-lo-que-se-rechaza-antes-del-enrutamiento-mn3jkySStQ).

:::

# Ver también

* [BGP: política de enrutamiento, rechazos y avisos](/s/wiki-es/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD): la página que reúne este tema
