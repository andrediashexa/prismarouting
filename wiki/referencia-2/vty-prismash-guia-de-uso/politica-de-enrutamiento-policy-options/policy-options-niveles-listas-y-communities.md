# policy-options: niveles, listas y communities

Esta página muestra cómo moverse dentro de `policy-options` y cómo crear las listas que citan los terms: prefijos, communities, large y extended communities y expresiones de AS-path.


:::info
**En pocas palabras:** `policy-options` tiene tres niveles, uno dentro del otro: el propio `policy-options`, la política (`policy-statement`) y el term. Las listas están en el primer nivel. `exit` sube un nivel, `top` vuelve a `[edit]`.

:::

# Un ejemplo comentado

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list CLIENTES
prisma# [edit policy-options / prefix-list CLIENTES] 203.0.113.0/24
prisma# [edit policy-options / prefix-list CLIENTES] exit
prisma# [edit policy-options] community MARCA members 65000:100
prisma# [edit policy-options] policy-statement SAIDA
prisma# [edit policy-options / policy-statement SAIDA] term 10
```


1. `policy-options` entra en el nivel.
2. `prefix-list CLIENTES` crea la lista y entra en ella; la línea siguiente pone una red; `exit` vuelve.
3. `community MARCA members 65000:100` crea el conjunto de communities en una sola línea.
4. `policy-statement SAIDA` crea la política y entra en ella; `term 10` crea el term y entra en él.

# Los niveles y los prompts

| Nivel | Cómo se entra | Prompt | Qué se escribe allí |
|-------|---------------|--------|---------------------|
| `policy-options` | `policy-options` en `[edit]` | `prisma# [edit policy-options]` | Listas, communities, as-paths y políticas |
| lista de prefijos | `prefix-list <nombre>` | `prisma# [edit policy-options / prefix-list <nombre>]` | Una red por línea   |
| política | `policy-statement <nombre>` | `prisma# [edit policy-options / policy-statement <nombre>]` | Los terms           |
| term  | `term <nombre>` dentro de la política | `prisma# [edit ...ptions / policy-statement <nombre> / term <nombre>]` | `from`, `set` y `then` |

* Un prompt de más de 44 caracteres conserva el **final**, que es donde caerá la próxima línea. Por eso el del term empieza con `...`.
* Entrar en un nivel con nombre ya crea lo que nombra: una lista o un term recién creado existe antes de tener nada dentro.
* En cualquier nivel, `exit` sube un nivel y `top` vuelve a `[edit]`. `?` y TAB listan lo que acepta el nivel.

# El nivel `policy-options`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `prefix-list` | `<nombre>` | Crea o edita una lista de redes y entra en ella. |
| `community` | `<nombre> members <asn:valor>...` | Un conjunto con nombre de communities. Cada miembro es `ASN:valor`, ambos de 0 a 65535. Escribir el mismo nombre de nuevo **reemplaza** el conjunto. |
| `large-community` | `<nombre> members <asn:valor:valor>...` | Un conjunto con nombre de large communities (RFC 8092, la community de tres números). Cada parte va de 0 a 4294967295. Escribir el mismo nombre de nuevo reemplaza el conjunto. |
| `extended-community` | `<nombre> members rt:<asn>:<valor>\|soo:<asn>:<valor>...` | Un conjunto con nombre de extended communities: route target (`rt`) y site of origin (`soo`). Vea los límites abajo. |
| `as-path` | `<nombre> <expresión>` | Una expresión regular de AS-path con nombre. Las comillas alrededor se quitan. Escribir el mismo nombre de nuevo reemplaza la expresión. |
| `policy-statement` | `<nombre>` | Crea o edita una política y entra en ella. |
| `no`    | `<declaración>` | Elimina una lista, una community, un conjunto de large o extended communities, un as-path o una política, con todo lo que tiene dentro. |

**Extended community.** El primer campo es un ASN o una dirección IPv4. Con ASN de hasta 65535, el valor llega hasta 4294967295; con ASN mayor o con dirección, hasta 65535.

**Nombres.** Un nombre, de lista, community, as-path, política o term, tiene letras, números, `.`, `_` y `-`, empieza por letra o número y tiene hasta 32 caracteres.

**Expresión de AS-path.** El `_` es la regla del enrutamiento: cualquier frontera (inicio, fin, espacio o coma), no un guion bajo. Una expresión que no compila se rechaza en el momento.

# Dentro de `prefix-list <nombre>`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `<red>` | dirección/longitud | Pone la red en la lista. IPv4 e IPv6 pueden estar en la misma lista. Los bits de host tienen que ser cero: `10.0.0.1/8` se rechaza. |
| `no`    | `<red>`   | Quita la red de la lista. |


:::info
**Una red en una lista coincide solo consigo misma**, con esa longitud exacta. `203.0.113.0/24` en la lista no coincide con `203.0.113.128/25`. Para que coincidan también los más específicos, use `from route-filter` en el term (vea [policy-options: las condiciones from](/s/wiki-es/doc/policy-options-las-condiciones-from-64KfByu9ZO)).

:::

# Dentro de `policy-statement <nombre>`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `term`  | `<nombre>` | Crea o edita un term y entra en él. Los terms se evalúan **en el orden en que fueron creados**, no por el orden del nombre. |
| `default-action` | `accept` o `reject` | Lo que la política hace con la ruta que ningún term decidió, en lugar del comportamiento por defecto del lugar donde se aplica. Escribirlo de nuevo lo reemplaza. |
| `no`    | `term <nombre>` | Elimina el term completo. |

# Próximo paso

* [policy-options: las condiciones from](/s/wiki-es/doc/policy-options-las-condiciones-from-64KfByu9ZO) — qué escribir dentro del term
