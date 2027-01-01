# Route-maps: la política en sí

Esta página explica cómo escribir una route-map y qué verifica el equipo en ella. Una **route-map** es la política que decide qué rutas pasan y qué cambia en ellas.


:::info
**En pocas palabras:** una route-map es una lista de cláusulas numeradas. Cada una tiene `match` (a qué rutas se aplica) y `set` (qué cambia). La primera que coincide decide. El equipo rechaza `deny` con `set` y `set local-preference` sin número, y avisa de `permit` sin `match` y de cláusulas que ninguna ruta alcanza.

:::

# Ejemplo completo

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


1. La prefix-list `PL-MEUS-BLOCOS` nombra el bloque `200.150.8.0/22`.
2. La cláusula 10 coincide con ese bloque y agrega el AS 65000 dos veces al camino (prepend), para que sea menos preferido.
3. La cláusula 20 no tiene `match`: deja pasar todo lo demás, sin cambiar nada.
4. El vecino `200.150.0.2` aplica la route-map a lo que el equipo le anuncia (`out`).

La primera cláusula que coincide decide; las de abajo no se consultan. `?` y TAB dentro de la cláusula listan lo que entienden `match` y `set`, y completan nombres que ya existen en el equipo: prefix-lists, listas de AS-path, listas de comunidad, otras route-maps y vecinos.

# Qué se rechaza y qué solo se informa

| Caso | Qué hace el equipo | Por qué |
|------|--------------------|---------|
| cláusula `deny` con `set` | la rechaza         | el `set` nunca corre — la ruta fue denegada; es un error siempre |
| cláusula `permit` sin `match` | avisa              | deja pasar todo; puede ser el final intencional de la política o una política a medias |
| `set local-preference` con un valor que no es número | la rechaza         | el enrutamiento la aceptaría y no ajustaría nada |
| cláusula que ninguna ruta alcanza | avisa              | una política que parece correcta y no hace nada merece una frase |

## `permit` sin `match`

Dejar pasar todo es una forma común e intencional de terminar una política — y es también exactamente lo que parece una política a medias. El equipo no puede distinguirlo, y nadie puede después, así que lo dice:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-OUT permit 20
```

Si era la intención, el aviso es ruido de una línea. Si no lo era, es la diferencia entre una política que filtra y una que deja pasar todo.

## `set local-preference` con un valor que no es número

La gramática del enrutamiento para esa cláusula acepta **cualquier palabra**. `set local-preference banana` se acepta en el prompt, pasa el `commit check` y termina en la configuración en vigor del BGP — donde no ajusta nada. La cláusula queda ahí, con apariencia de política, sin hacer nada:

```
error: 'banana' is not a local-preference: expected 0-4294967295. FRR takes
    this statement with any word in it and then sets nothing
    set local-preference banana
```

El equipo la rechaza aquí porque el enrutamiento no la rechaza en ningún lado. Es lo contrario de `maximum-paths` y `set weight`, donde el enrutamiento es la autoridad y rechaza en el `commit`: ahí el equipo solo informa el rango y deja el rechazo a quien manda.

El rechazo **solo sale para lo que está pidiendo este cambio**. Un `set local-preference` de esos que el equipo ya llevaba no se vuelve a rechazar en cada commit. Si no, un equipo con una línea así en la configuración en vigor quedaría con todos los commits rechazados, incluso los que no tienen nada que ver con route-maps — y rechazar un cambio por un estado que ya estaba ahí deja al operador afuera de su propio equipo.

## Cláusula que ninguna ruta alcanza

Si la cláusula 10 deja pasar todo, la 20 nunca se consulta. Los números de secuencia son suyos y el equipo no renumera nada.

Quien manda en el orden es el **número de secuencia**, no el orden en que se escribieron las cláusulas. Insertar una cláusula 5 cuando ya existe una 10 que deja pasar todo pone la nueva adelante — para eso existen los números. El equipo lee en el mismo orden que el enrutamiento y no avisa nada en ese caso.

`on-match next` y `continue` cambian ese recorrido: la cláusula que coincide no termina la política, la lectura sigue adelante. En una route-map que tiene una de ellas, el equipo ya no dice qué cláusulas son alcanzables: adónde va la lectura depende de si la cláusula coincidió o no, y eso no está en la configuración.

# Lo que no se verificó aparece marcado

La mayor parte de una route-map sigue pasando directo al enrutamiento. Sin marca, quien lee la configuración no distingue lo que se verificó de lo que solo se pasó — y termina leyendo una garantía en los dos:

```
route-map RM-CLIENTES permit 10
 match ip address prefix-list PL-CLIENTES
 set tag 100  <- not checked
```

La marca es solo de la visualización: no va a la configuración guardada, ni a una revisión de rollback, ni al enrutamiento. Si usted copia la pantalla a un archivo y lo vuelve a cargar, se quita al leerlo — la pantalla y el archivo no divergen.

# Cómo saber si salió bien

* `show running-config` muestra las route-maps como el equipo las lee de vuelta, con lo que no se verificó marcado;
* `commit check` muestra los avisos sin tocar el equipo;
* `show route` muestra lo que **reenvía** — si la política era para cambiar el camino, es aquí donde aparece el cambio.

# Próximo paso

* [Rango de prefijo (ge/le) y el anuncio del pool](/s/wiki-es/doc/rango-de-prefijo-gele-y-el-anuncio-del-pool-02uUwaxk1K)
