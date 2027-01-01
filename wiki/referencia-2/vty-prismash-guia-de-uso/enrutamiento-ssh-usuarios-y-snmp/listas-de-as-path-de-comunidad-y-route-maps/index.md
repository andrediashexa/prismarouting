# Listas de AS-path, de comunidad y route-maps

Esta página muestra cómo escribir las listas de AS-path y de comunidad que consulta una política de enrutamiento, y qué verifica el equipo en ellas. Forma parte de [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).


:::info
**En pocas palabras:** el equipo rechaza en el momento una expresión que no compila. Una expresión que compila pero coincide con demasiado no se puede rechazar; por eso el equipo cuenta con cuántos caminos recibidos coincide. Ancle siempre con `^` y `$`.

:::

# Los términos

* **AS-path** es la lista de sistemas autónomos (ASN) por donde pasó una ruta BGP.
* **Comunidad** es una etiqueta que lleva una ruta BGP (por ejemplo `65000:666`), usada para acordar un tratamiento entre redes.
* **Route-map** es la política: consulta esas listas en `match as-path`, `match community` y `match large-community`.

# Ejemplo

```
bgp as-path access-list AS-CLIENTES permit ^65001(_65001)*$
bgp community-list standard CM-NAO-EXPORTAR permit 65000:666
bgp large-community-list standard LC-REGIAO permit 65000:1:1
```


1. `AS-CLIENTES` coincide con caminos formados solo por el AS 65001, repetido una o más veces.
2. `CM-NAO-EXPORTAR` coincide con rutas que tienen la comunidad `65000:666`.
3. `LC-REGIAO` coincide con rutas que tienen la large community `65000:1:1`.

`?` y TAB completan los nombres que ya existen en el equipo, en los dos lugares: donde se crea la lista y donde la consulta la route-map.

Las dos grafías de lista de comunidad valen como definición: `bgp community-list standard NOME` y `bgp community-list NOME`.

# Una expresión que no compila se rechaza en el momento

El FRR compila la expresión **en el momento de aplicar**, es decir, en medio del commit. Aquí se compila cuando usted la escribe:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

# Una expresión que compila y coincide con lo que no es

Ese es el error común, y **no** se puede rechazar — la expresión es legítima.

* `permit 65001` compila, es válida, y también coincide con `165001` y `650012`. Sin `^` y `$`, una comparación exacta se vuelve una comparación por fragmento.
* El `_` del FRR no es el carácter guion bajo: quiere decir **cualquier frontera** — inicio, fin o separador entre ASN.

Leer de vuelta la propia expresión no lo muestra. Contar contra los caminos que el equipo **realmente recibió** sí lo muestra:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

Si el número es mucho mayor de lo que usted esperaba, falta un ancla. Si es cero, la lista existe y no filtra nada.


:::info
Cuando el equipo todavía no recibió ningún camino, lo dice en lugar de responder cero. "Coincidió con 0" y "no había contra qué comparar" son respuestas diferentes, y solo una de ellas habla de su expresión.

:::

# Se avisa de un nombre que nadie definió

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

La cláusula pasa el commit y no coincide con nada mientras la lista no exista. **No es un rechazo**: el enrutamiento acepta la cláusula y empieza a usarla solo en el momento en que aparece la lista. Escribir primero la política y después las listas es un orden de trabajo legítimo, y rechazar el commit por eso tiraría junto cualquier otro cambio que estuviera en él.

Aun así vale la pena leer el aviso: si la lista no va a aparecer, el nombre tiene un error de tipeo y la cláusula no coincide con nada para siempre — y nada más en el equipo habla de eso.

# Cómo saber si salió bien

* `commit check` muestra los conteos y los rechazos sin tocar el equipo;
* `show bgp ipv4 unicast` muestra los caminos recibidos, que es contra lo que se hizo el conteo;
* `show route` muestra lo que **reenvía** — si la política era para quitar una ruta, es ahí donde desaparece.

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Route-maps: la política en sí](/s/wiki-es/doc/route-maps-la-politica-en-si-S7iAAEeRqf) | Cómo se lee una route-map, qué rechaza el equipo y de qué solo avisa |
| [Rango de prefijo (ge/le) y el anuncio del pool](/s/wiki-es/doc/rango-de-prefijo-gele-y-el-anuncio-del-pool-02uUwaxk1K) | La verificación de `ge`/`le` en una prefix-list y el aviso de prefijo público no anunciado |

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la página que reúne este tema
