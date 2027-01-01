# BGP: policy-options en una sesión

Esta página es el resumen de `policy-options` para quien trabaja con BGP: cómo se organiza la política, cómo aplicarla en un vecino y cómo verificar lo que hace. La referencia completa está en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).


:::info
**En pocas palabras:** la política se escribe una vez, con nombre, y se aplica en cada vecino como `import` (lo que entra) o `export` (lo que sale). El formato es el de Junos. Una ruta que ningún term decidió se **acepta**.

:::

# Un ejemplo

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

# Lo que acepta cada nivel

| Nivel | Comando | Qué hace |
|-------|---------|----------|
| `policy-options` | `prefix-list <nombre>` | Crea o edita una lista de redes y entra en ella. Dentro, una red por línea (`<red>/<longitud>`, sin bits de host) y `no <red>` para quitarla. |
| `policy-options` | `community <nombre> members <asn:valor>...` | Un conjunto de communities con nombre. Escribir de nuevo el mismo nombre lo reemplaza. |
| `policy-options` | `as-path <nombre> <expresión>` | Una expresión regular de AS-path con nombre. |
| `policy-options` | `policy-statement <nombre>` | Crea o edita una política y entra en ella. |
| `policy-options` | `no <declaración>` | Elimina una lista, una community, un as-path o una política. |
| `policy-statement` | `term <nombre>` | Crea o edita un term y entra en él. |
| `policy-statement` | `no term <nombre>` | Elimina el term completo. |
| `term` | `from ...`, `set ...`, `then ...` | Las tres partes, en la tabla de abajo. |
| `term` | `no <declaración>` | Elimina un `from`, un `set` o el `then`. |

Un nombre, de lista, community, as-path o política, tiene letras, números, `.`, `_` y `-`, hasta 32 caracteres. Un `then` nuevo reemplaza al anterior del mismo term: vale la última palabra.

# Las tres partes de un term

Cada `term` se evalúa en el orden en que se escribió:

| Parte | Qué dice |
|-------|----------|
| `from` | Con qué tiene que coincidir la ruta: `prefix-list <nombre>`, `route-filter <red> exact\|orlonger\|longer\|upto /<n>`, `community <nombre>`, `as-path <nombre>`, `protocol bgp\|ospf\|isis\|static\|direct\|kernel`, `tag <n>`, `metric <n>`. Varias del mismo tipo valen como "o"; de tipos diferentes, como "y". Sin `from`, el term coincide con todo. |
| `set` | Qué cambia en la ruta: `local-preference <n>`, `community add\|set\|delete <nombre>`, `as-path-prepend <asn>...`, `metric <n>`, `tag <n>`, `next-hop <dirección>`. |
| `then` | Cómo termina el term: `accept` o `reject` detienen la evaluación; `next term`, o ningún `then`, aplica los `set` y sigue al próximo term; `next policy` pasa la ruta a la próxima política de una cadena. |

**Una ruta que ningún term decidió se acepta**, en el `import` y en el `export`, como en Junos. Para rechazar el resto, use `default-action reject` en la política, o termine con un term sin `from` y con `then reject`.

Estas tablas son el resumen. Todas las condiciones y acciones, las cadenas de políticas, el `default-action` y los demás lugares donde se aplica una política están en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).

# Aplicar en el vecino

La política se aplica dentro de la familia de direcciones de BGP, por vecino o por peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

El equipo traduce cada política aplicada a lo que entiende el enrutamiento. En la configuración vigente, el vecino aparece con `route-map PO-DO-TRANSITO-IN in`. Los nombres que empiezan con `PO-` son de esa traducción: una `route-map` o una `prefix-list` escrita a mano con ese comienzo se rechaza.

**Lo que se midió**, en un laboratorio con dos enlaces al mismo tránsito y un tercer AS detrás de él:

* el `import` con `then reject` quitó del enlace el prefijo del otro AS;
* `set local-preference 200` en un enlace lo convirtió en el camino elegido, y el dataplane pasó a reenviar solo por él;
* el `export` con `as-path-prepend` y `community add` llegó así al vecino;
* sin las líneas de `import` y `export`, no pasó nada de eso.

# Verificar: `show policy` y `test policy`

`show policy` lista las políticas, cuántos terms tiene cada una y dónde las aplica el enrutamiento vigente. Con el nombre, muestra los terms tal como se escribieron:

```
prisma> show policy
policy-statement UP
  terms: 2
  applied: neighbor 10.0.0.2 import, ospf export
```

`test policy <política> <prefijo>` muestra qué hace la política con una ruta hacia ese prefijo, term por term, antes de que usted la aplique en cualquier lugar:

```
prisma> test policy UP 198.51.100.0/23
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: reject
      matches
result: reject, by term 20
```

* La prueba parte solo del prefijo. Una condición que el prefijo solo no responde (community, as-path, protocolo, tag, métrica) no se adivina: el term aparece como "decide, si la ruta tiene eso", y la prueba sigue como si no lo tuviera, para que usted vea los dos caminos.
* Cuando ningún term decide, la respuesta indica los dos comportamientos por defecto: aceptada en un vecino BGP, no exportada a OSPF o IS-IS.


:::info
En modo de configuración, `show policy` mira la **candidata**, lo que usted está escribiendo y todavía no aplicó. El `test policy` existe solo en el modo operacional y prueba la política vigente: para probar un cambio, haga el `commit` y pruebe enseguida, o lea la candidata con `show policy`.

:::

Las pruebas con una ruta descrita o con una ruta del equipo están en [policy-options: simular con test policy](/s/wiki-es/doc/policy-options-simular-con-test-policy-QTZFaGnKQ4).

# Ver también

* [BGP: política de enrutamiento, rechazos y avisos](/s/wiki-es/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD): la página que reúne este tema
* [policy-options: aplicar en BGP](/s/wiki-es/doc/policy-options-aplicar-en-bgp-ZMKtoNvblO): cadenas, default, network, agregado y anuncio condicional
