# Rango de prefijo (ge/le) y el anuncio del pool

Esta página trae dos verificaciones que hace el equipo entre la configuración y el enrutamiento: el rango `ge`/`le` de una prefix-list y el aviso cuando no se anuncia el prefijo público de un pool.

# Rango de prefijo: `ge` y `le`

En una entrada de prefix-list, `ge` ("mayor o igual") y `le` ("menor o igual") dicen con qué longitudes de máscara coincide la entrada.

La regla es: `longitud de la máscara ≤ ge ≤ le ≤ 32` (o `≤ 128`, en IPv6). Cuando no se cumple, la línea se rechaza en el `commit` y en el `commit check`, con el nombre de la sentencia:

```
error: prefix range refused for 10.0.0.0/8: mask length <= ge <= le <= 32 does
    not hold (length 8, ge 24, le 16)
    ip prefix-list PL-CLIENTES seq 10 permit 10.12.0.0/8 ge 24 le 16
```

* La sentencia rechazada va en una **línea propia**, entera, debajo del motivo. Así se puede seguir buscando en la pantalla del `show configuration`, que es donde usted la va a corregir.
* En el motivo, el prefijo aparece normalizado: `10.12.0.0/8` se vuelve `10.0.0.0/8`, porque `/8` solo mira el primer octeto. La línea de abajo trae la sentencia como usted la escribió, y es por ella que se busca.


:::info
Ese rechazo ocurre **antes** de que la línea llegue al enrutamiento. Es a propósito: rechazada más adelante, también tumbaba el commit siguiente, con el mismo mensaje apuntando a un prefijo que no estaba en ninguna configuración — ni la en vigor, ni la candidata. Quien viera eso buscaría el prefijo en su propia configuración y no encontraría nada que corregir.

:::

# El prefijo público de un pool tiene que anunciarse

Esta es la única verificación que cruza las dos mitades del equipo. Usted puede configurar bien el CGNAT y bien el BGP, y el servicio estar muerto igual: si nada anuncia un prefijo que **cubra** el lado público del pool, todo suscriptor detrás de él se traduce a una dirección a la que internet no sabe devolver. El tráfico sale y nada vuelve.

Las dos mitades se configuran en lugares diferentes, por personas diferentes, en días diferentes — y nada unía una con la otra. Ahora el `commit` avisa:

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

Las dos últimas líneas son la parte accionable: dicen las dos líneas que lo resuelven cuando es en este equipo donde se quiere anunciar.


:::info
El aviso entiende **cobertura**, no igualdad: anunciar `200.150.0.0/24` cubre un pool en `200.150.0.16/28`.

**No rechaza** el commit — anunciar desde otro equipo es un diseño legítimo. Y **se calla** cuando hay `redistribute`, porque ahí no puede saberlo. Un aviso que se dispara en un equipo que funciona se ignora, y el próximo, verdadero, se ignora junto con él.

:::

# Ver también

* [Listas de AS-path, de comunidad y route-maps](/s/wiki-es/doc/listas-de-as-path-de-comunidad-y-route-maps-qdetwbTrCg) — la página que reúne este tema
* [Pool: lados dados por prefix-list](/s/wiki-es/doc/pool-lados-dados-por-prefix-list-suWoArWNuh) — cómo un pool lee una prefix-list como direcciones
