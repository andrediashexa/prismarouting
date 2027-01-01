# policy-options: las condiciones from

Esta página lista todo lo que un term puede exigir de una ruta con `from`, y cómo se combinan varias condiciones.


:::info
**En pocas palabras:** las condiciones del **mismo tipo** valen como "o"; las de **tipos distintos**, como "y". Un term sin `from` coincide con cualquier ruta: así se escribe el "todo lo demás".

:::

# Cómo se organiza un term

Un term tiene tres partes, todas opcionales:

* `from` dice con qué tiene que coincidir la ruta;
* `set` dice qué cambia en ella;
* `then` dice cómo termina la evaluación.

Un ejemplo de `from` combinado:

```
policy-options
 policy-statement ENTRADA
  term clientes-marcados
   from prefix-list CLIENTES
   from route-filter 198.51.100.0/24 orlonger
   from community MARCA
   then accept
   exit
  exit
 exit
```

* `from prefix-list` y `from route-filter` son del mismo tipo (hablan del prefijo): basta con que coincida una de las dos.
* `from community` es de otro tipo: la ruta tiene que llevar **también** la community `MARCA`.
* Resultado: acepta la ruta que está en `CLIENTES` o dentro de `198.51.100.0/24`, **y** que tiene la community.

# Condiciones de prefijo

| Condición | Argumento | Coincide cuando |
|-----------|-----------|-----------------|
| `from prefix-list` | `<nombre>` | El prefijo de la ruta está en la lista, exactamente. |
| `from route-filter` | `<red> exact` | El prefijo es esa red, con esa longitud. |
| `from route-filter` | `<red> orlonger` | El prefijo es esa red o uno más específico dentro de ella. |
| `from route-filter` | `<red> longer` | El prefijo es uno más específico dentro de ella, sin incluirla a ella. |
| `from route-filter` | `<red> upto /<n>` | El prefijo está dentro de ella, desde su longitud hasta `/n`. `n` está entre la longitud de la red y 32 (o 128). |
| `from family` | `inet` o `inet6` | El prefijo es IPv4 (`inet`) o IPv6 (`inet6`). Sin otra condición de prefijo, coincide con todos los prefijos de la familia. |

# Condiciones de origen y de atributos

| Condición | Argumento | Coincide cuando |
|-----------|-----------|-----------------|
| `from protocol` | `bgp`, `ospf`, `isis`, `static`, `direct` o `kernel` | La ruta vino de ese protocolo. `direct` son las redes de las propias interfaces. |
| `from tag` | `<0-4294967295>` | La ruta lleva esa tag. |
| `from metric` | `<0-4294967295>` | La ruta tiene esa métrica. |
| `from neighbor` | `<dirección>` | La ruta vino de ese vecino BGP. |
| `from origin` | `igp`, `egp` o `incomplete` | El atributo origin de BGP. |
| `from local-preference` | `<0-4294967295>` | La ruta tiene esa preferencia local. |
| `from next-hop` | `<dirección>` | El siguiente salto de BGP es ese. |

# Condiciones de communities y AS-path

| Condición | Argumento | Coincide cuando |
|-----------|-----------|-----------------|
| `from community` | `<nombre>` | La ruta lleva la community del conjunto con nombre. |
| `from large-community` | `<nombre>` | La ruta lleva la large community del conjunto. |
| `from extended-community` | `<nombre>` | La ruta lleva la extended community del conjunto. |
| `from as-path` | `<nombre>` | El AS-path de la ruta coincide con la expresión con nombre. |

# Condiciones especiales

| Condición | Argumento | Coincide cuando |
|-----------|-----------|-----------------|
| `from validation-state` | `valid`, `invalid` o `unknown` | El resultado de la validación RPKI de origen (la comprobación de que el AS puede anunciar ese prefijo). `unknown` es la ruta que ningún ROA cubre. |
| `from source-vrf` | `<vrf>` o `default` | La ruta fue importada de esa VRF, o de la tabla default. Solo en una política de `vrf-import`. |
| `from policy` | `<política>` | Llama a otra política como subrutina. Vea abajo. |

**Cómo funciona el** `**from policy**`**.**

* Si la política llamada rechaza, la ruta se rechaza; si acepta, el term continúa.
* En un term `then reject` es distinto: el term rechaza exactamente lo que la subrutina acepta, y lo que ella rechaza sigue al siguiente term. Hasta la 0.148.12, este caso rechazaba todo lo que tomaban las demás condiciones del term.
* Un term llama a una sola política.

`from validation-state` solo tiene sentido con un caché RPKI configurado. Sin caché, toda ruta es `unknown`, y el `commit` lo advierte.

# Cómo se combinan las condiciones

* **El mismo tipo es "o"; tipos distintos es "y".** Dos `from prefix-list` coinciden con una ruta que esté en cualquiera de las dos; un `from prefix-list` y un `from community` exigen ambas cosas.
* `from prefix-list` y `from route-filter` son del mismo tipo: los dos hablan del prefijo.
* `from tag` y `from metric` valen por un solo valor: un segundo, en el mismo term, reemplaza al primero.
* `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` y `from source-vrf` aceptan varios valores, que valen como "o".
* **Un term sin** `from` **coincide con cualquier ruta.**


:::warning
Cada combinación de valores de `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` y `from source-vrf` se convierte en una regla en el enrutamiento. Un term puede tener como máximo **10 combinaciones**: más que eso se rechaza en el `commit`, y la salida es dividir el term en dos.

:::

# Próximo paso

* [policy-options: set, then y no](/s/wiki-es/doc/policy-options-set-then-y-no-JvLItwO9hC) — qué hace el term con la ruta que coincidió
