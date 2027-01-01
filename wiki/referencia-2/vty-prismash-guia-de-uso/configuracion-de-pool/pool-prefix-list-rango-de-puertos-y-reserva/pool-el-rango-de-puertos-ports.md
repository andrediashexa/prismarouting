# Pool: el rango de puertos (ports)

Esta página muestra cómo el equipo verifica el `ports <min> <max>` de un pool, y qué quiere decir cada rechazo. El rango dice qué puertos de cada dirección pública puede usar el pool.


:::info
**En pocas palabras:** cada extremo se verifica en el momento en que usted lo escribe. Si el rango es demasiado pequeño para que quepa un bloque, eso solo aparece en el `commit`, porque depende del `block-size`.

:::

# Ejemplo

```
prisma# [edit nat / cgnat / pool residencial] ports 1024 65535
```

El pool usa los puertos de 1024 a 65535 de cada dirección pública. Sin `ports`, vale el rango del propio equipo.

# Los dos extremos se verifican en el momento

Un puerto es un número de 16 bits. Si `ports 70000 80000` se aceptara, lo que llegaría al dataplane sería `4464-14464`, y a partir de ahí ningún rechazo podría nombrar los 70000 — el número ya no existiría. Por eso cada extremo se rechaza donde usted lo escribe, y el rechazo dice **cuál de los dos**:

```
error: invalid argument: ports min 70000: expected 1-65535
```

```
error: invalid argument: ports max 70000: expected 1-65535
```

Algo que no es un número recibe una respuesta en palabras, porque la acción es otra — no es elegir otro valor, es escribir un número:

```
error: invalid argument: ports min 'x': expected a number 1-65535
```

Dos puertos válidos en el orden equivocado son un rechazo distinto, a propósito: lo que está mal ahí no es el rango.

```
error: invalid argument: ports 9000 100: the max is below the min
```

# El rango debe alojar un bloque: se verifica en el `commit`

La tercera cosa que puede estar mal solo aparece en el `commit`: un rango demasiado estrecho para que quepa **un bloque**. Depende del `block-size`, que usted puede escribir después del `ports`; verificarlo en la línea rechazaría un orden de edición válido. Por eso la pregunta se hace una sola vez, con el pool completo:

```
error: pool 'residencial': block-size 512 exceeds the 177 usable ports
    ports 1024 1200
    block-size 512
    a pool whose port range is smaller than its block has no block to give
    anyone: widen the range, or make the block smaller
```

Las dos líneas de configuración salen completas, cada una en su línea: usted va a editar una de ellas, y las dos llevan los números que va a comparar.

| Rechazo | Qué hacer |
|---------|-----------|
| `ports min ...: expected 1-65535` o `ports max ...` | escriba un puerto de 1 a 65535 en ese extremo |
| `expected a number 1-65535` | escriba un número |
| `the max is below the min` | invierta el orden de los puertos |
| `block-size ... exceeds the ... usable ports` | amplíe el rango o reduzca el bloque |

# Próximo paso

* [Pool: cuántos puertos puede tener un suscriptor](/s/wiki-es/doc/pool-cuantos-puertos-puede-tener-un-suscriptor-g4rQLBzENg)
