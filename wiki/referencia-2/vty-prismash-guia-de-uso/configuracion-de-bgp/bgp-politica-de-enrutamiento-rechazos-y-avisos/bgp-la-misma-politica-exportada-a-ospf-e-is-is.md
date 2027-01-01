# BGP: la misma política exportada a OSPF e IS-IS

El mismo lenguaje de `policy-options` sirve para elegir qué entra en OSPF o en IS-IS. Esta página muestra cómo, y la diferencia importante con respecto a BGP.


:::info
**En pocas palabras:** `export <política>` dentro del `router ospf` o del `router isis`. Aquí es lo contrario de BGP: la ruta que ningún term aceptó **no** se exporta. Y lo que solo existe en BGP (communities, AS-path) se rechaza.

:::

# Un ejemplo comentado

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list LOOPBACKS
prisma# [edit policy-options / prefix-list LOOPBACKS] 10.255.0.0/16
prisma# [edit policy-options / prefix-list LOOPBACKS] exit
prisma# [edit policy-options] policy-statement PARA-O-OSPF
prisma# [edit policy-options / policy-statement PARA-O-OSPF] term estaticas
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] from protocol static
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] set metric 77
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] then accept
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] top
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```


1. El term `estaticas` toma las rutas estáticas (`from protocol static`), les da costo 77 y las acepta.
2. `top` vuelve a `[edit]`.
3. `export PARA-O-OSPF` en el `router ospf` redistribuye lo que la política acepta, y solo eso.

# Las reglas

* **En una exportación a OSPF o IS-IS, una ruta que ningún term aceptó no se exporta**, como en Junos. Es lo contrario de BGP, donde lo que nadie decidió pasa: aquí, solo entra en el protocolo lo que la política aceptó a propósito.
* `from protocol` indica de dónde vino la ruta: `static`, `direct` (las redes de las interfaces), `kernel`, `bgp`, o el otro protocolo interno. Un term sin `from protocol` vale para cualquier origen.
* `no export <política>` lo deshace.
* En IS-IS, la exportación vale para IPv4 e IPv6 y para los dos niveles.


:::warning
**Lo que solo existe en una ruta BGP se rechaza en una exportación a OSPF o IS-IS:** `from community`, `from as-path`, `set local-preference`, `set community`, `set as-path-prepend` y `set next-hop`. Un mapa que ignorara en silencio la condición de un term exportaría justamente lo que ese term se escribió para retener. La lista completa está en [policy-options: qué se rechaza](/s/wiki-es/doc/policy-options-que-se-rechaza-HrmZmDACf6).

:::

# Lo que se midió

En un laboratorio con una adyacencia OSPF y dos rutas estáticas:

* la política que aceptaba solo una de ellas, con `set metric 77`, hizo que el vecino recibiera esa ruta con costo 77, y solo esa;
* con `redistribute static` en lugar de la política, llegaron las dos, con el costo por defecto.

# Ver también

* [BGP: política de enrutamiento, rechazos y avisos](/s/wiki-es/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD): la página que reúne este tema
* [policy-options: aplicar en OSPF, en IS-IS y en la FIB](/s/wiki-es/doc/policy-options-aplicar-en-ospf-en-is-is-y-en-la-fib-riwCVcNQS9): la referencia completa
