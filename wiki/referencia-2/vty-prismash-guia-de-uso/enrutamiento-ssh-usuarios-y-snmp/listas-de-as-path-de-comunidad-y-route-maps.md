# Listas de AS-path, de comunidad y route-maps

Las listas y los route-maps del enrutamiento. Esta página forma parte de [Enrutamiento, SSH, usuarios y SNMP](/s/wiki/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# Listas de AS-path y de comunidad

Son las que consulta una route-map en `match as-path`, `match community` y `match large-community`.

```
bgp as-path access-list AS-CLIENTES permit ^65001(_65001)*$
bgp community-list standard CM-NAO-EXPORTAR permit 65000:666
bgp large-community-list standard LC-REGIAO permit 65000:1:1
```

`?` y TAB completan los nombres que ya existen en el equipo, en los dos lugares: donde se crea la lista y donde la route-map la consulta.

## Una expresión que no compila se rechaza en el momento

FRR compila la expresión **en el momento de aplicar**, es decir, en medio del commit. Aquí se compila cuando usted la escribe:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

## Una expresión que compila y coincide con lo que no debe

Este es el error común, y **no** se puede rechazar — la expresión es legítima. `permit 65001` compila, es válida, y también coincide con `165001` y `650012`: sin `^` y `$`, una comparación exacta se convierte en comparación por fragmento.

Y el `_` de FRR no es el carácter guion bajo: significa **cualquier frontera** — comienzo, fin o separador entre ASN.

Leer la propia expresión de vuelta no muestra esto. Contrastarla con los caminos que el equipo **realmente recibió** sí lo muestra:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

Si el número resulta mucho mayor de lo que usted esperaba, falta un ancla. Si es cero, la lista existe y no filtra nada.


:::info
Cuando el equipo todavía no recibió ningún camino, lo dice en lugar de responder cero. "Coincidió 0" y "no había contra qué comparar" son respuestas distintas, y solo una de ellas habla de su expresión.

:::

## Un nombre que nadie definió genera una advertencia

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

La cláusula hace commit y no coincide con nada mientras la lista no exista. **No es un rechazo**: el enrutamiento acepta la cláusula y pasa a usarla por sí solo en el momento en que aparece la lista, así que escribir primero la política y después las listas es un orden de trabajo legítimo — y rechazar el commit por eso tiraría también cualquier otro cambio que estuviera en él.

Igual vale la pena leer la advertencia: si la lista no va a aparecer, el nombre tiene un error de tipeo y la cláusula no coincide con nada para siempre — y nada más en el equipo habla de eso.

Las dos grafías de lista de comunidad valen como definición: `bgp community-list standard NOME` y `bgp community-list NOME`.

## Cómo verificar

* `commit check` muestra los conteos y los rechazos sin tocar el equipo;
* `show bgp ipv4 unicast` muestra los caminos recibidos, que es contra lo que se hizo el conteo;
* `show route` muestra lo que **reenvía** — si la política era para quitar una ruta, es ahí donde desaparece.

# Route-maps: la política en sí

Una route-map es una lista de cláusulas numeradas. Cada cláusula dice **a qué rutas se aplica** (`match`) y **qué cambia en ellas** (`set`). La primera cláusula que coincide decide; las de abajo no se consultan.

```
ip prefix-list PL-MEUS-BLOCOS seq 10 permit 200.150.8.0/22

route-map RM-TRANSITO-OUT permit 10
 match ip address prefix-list PL-MEUS-BLOCOS
 set as-path prepend 65000 65000
exit
route-map RM-TRANSITO-OUT permit 20
exit

router bgp 65000
 address-family ipv4 unicast
  neighbor 200.150.0.2 route-map RM-TRANSITO-OUT out
 exit-address-family
 exit
```

`?` y TAB dentro de la cláusula listan lo que entienden `match` y `set`, y completan nombres que ya existen en el equipo: prefix-lists, listas de AS-path, listas de comunidad, otras route-maps y vecinos.

## Lo que se rechaza y lo que solo se advierte

**Una cláusula** `**deny**` **con** `**set**` **se rechaza.** El `set` nunca corre — la ruta fue denegada. Es un error siempre.

**Una cláusula** `**permit**` **sin** `**match**` **genera una advertencia, no un rechazo.** Deja pasar todo. Es una forma común e intencional de terminar una política — y es también exactamente cómo se ve una política a medias. El equipo no puede distinguirlas, y nadie puede después, así que lo dice:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-OUT permit 20
```

Si era la intención, la advertencia es ruido de una línea. Si no lo era, es la diferencia entre una política que filtra y una que deja pasar todo.

`**set local-preference**` **con un valor que no es un número se rechaza.** La gramática del enrutamiento para esa cláusula acepta **cualquier palabra**: `set local-preference banana` se acepta en el prompt, pasa el `commit check` y termina en la configuración vigente de BGP — donde no ajusta nada. La cláusula queda ahí, con apariencia de política, sin hacer nada:

```
error: 'banana' is not a local-preference: expected 0-4294967295. FRR takes
    this statement with any word in it and then sets nothing
    set local-preference banana
```

El equipo rechaza aquí porque el enrutamiento no rechaza en ningún lugar. Es lo contrario de `maximum-paths` y `set weight`, en los que el enrutamiento es la autoridad y rechaza en el `commit`: ahí el equipo solo informa el rango y deja el rechazo a quien manda.

El rechazo **solo sale para lo que este cambio está pidiendo**. Un `set local-preference` de esos que el equipo ya llevaba no vuelve a rechazarse en cada commit: un equipo con una línea así en la configuración vigente quedaría con todo commit rechazado, incluidos los que no tienen nada que ver con route-map, y rechazar un cambio por un estado que ya estaba ahí deja al operador fuera de su propio equipo.

**Una cláusula que ninguna ruta alcanza genera una advertencia.** Si la cláusula 10 deja pasar todo, la 20 nunca se consulta. Los números de secuencia son suyos y el equipo no renumera nada — pero una política que parece correcta y no hace nada merece una frase.

Quien manda en el orden es el **número de secuencia**, no el orden en que se escribieron las cláusulas. Insertar una cláusula 5 cuando ya existe una 10 que deja pasar todo pone la nueva adelante, y para eso existen los números: el equipo lee en el mismo orden que el enrutamiento y no advierte nada.

`on-match next` y `continue` cambian ese recorrido — la cláusula que coincide no termina la política, la lectura sigue adelante. En una route-map que tiene una de estas, el equipo ya no dice qué cláusulas son alcanzables: a dónde va la lectura depende de si la cláusula coincidió o no, y eso no está en la configuración.

## Lo que no se verificó aparece marcado

La mayor parte de una route-map sigue pasando directamente al enrutamiento. Sin marca, quien lee la configuración no distingue lo que se verificó de lo que solo se transmitió — y termina leyendo garantía en ambos:

```
route-map RM-CLIENTES permit 10
 match ip address prefix-list PL-CLIENTES
 set tag 100  <- not checked
```

La marca es solo de la visualización: no va a la configuración guardada, ni a una revisión de rollback, ni al enrutamiento. Y si usted copia la pantalla a un archivo y la vuelve a cargar, se quita en la lectura — la pantalla y el archivo no divergen.

## Cómo verificar

* `show running-config` muestra las route-maps como el equipo las lee de vuelta, con lo que no se verificó marcado;
* `commit check` muestra las advertencias sin tocar el equipo;
* `show route` muestra lo que **reenvía** — si la política era para cambiar el camino, es aquí donde aparece el cambio.

### Rango de prefijo: `ge` y `le`

En una entrada de prefix-list con `ge` y `le`, debe cumplirse `longitud de la máscara ≤ ge ≤ le ≤ 32` (o `≤ 128`, en IPv6). Cuando no se cumple, la línea se rechaza en el `commit` y en el `commit check`, con el nombre de la sentencia:

```
error: prefix range refused for 10.0.0.0/8: mask length <= ge <= le <= 32 does
    not hold (length 8, ge 24, le 16)
    ip prefix-list PL-CLIENTES seq 10 permit 10.12.0.0/8 ge 24 le 16
```

La sentencia rechazada va en una **línea propia**, completa, debajo del motivo - así sigue siendo buscable en la pantalla de `show configuration`, que es donde usted la va a corregir.

Observe que en el motivo el prefijo aparece normalizado - `10.12.0.0/8` se convierte en `10.0.0.0/8`, porque `/8` solo mira el primer octeto. La línea de abajo trae la sentencia como usted la escribió, y es por ella que se busca.


:::info
Este rechazo ocurre **antes** de que la línea llegue al enrutamiento. Es a propósito: rechazada más adelante, también tiraba el commit siguiente, con el mismo mensaje apuntando a un prefijo que no estaba en ninguna configuración — ni en la vigente, ni en la candidata. Quien viera eso buscaría el prefijo en su propia configuración y no encontraría nada que corregir.

:::

## El prefijo público de un pool tiene que anunciarse

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

Las dos últimas líneas son la parte accionable: la advertencia no solo dice que falta el anuncio, dice las dos líneas que lo resuelven cuando es aquí donde se quiere anunciar.

Esta es la única verificación que cruza las dos mitades del equipo. Configure bien el CGNAT, configure bien el BGP, y el servicio puede estar muerto igual: si nada anuncia un prefijo que **cubra** el lado público del pool, todo suscriptor detrás de él se traduce a una dirección a la que internet no sabe devolver el tráfico. El tráfico sale y nada vuelve.

Las dos mitades se configuran en lugares distintos, por personas distintas, en días distintos — y nada unía una con la otra.


:::info
La advertencia entiende **cobertura**, no igualdad: anunciar `200.150.0.0/24` cubre un pool en `200.150.0.16/28`.

**No rechaza** el commit — anunciar desde otro equipo es un diseño legítimo. Y **se calla** cuando hay `redistribute`, porque ahí no puede saberlo. Una advertencia que se dispara en un equipo que funciona se ignora, y la siguiente, verdadera, se ignora junto con ella.

:::

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la página que reúne este tema
