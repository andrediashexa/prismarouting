# Rechazos de CGNAT y de pool

Estos rechazos aparecen cuando el CGNAT o un pool está incompleto o es contradictorio. En todos, no se aplica nada.

# `cgnat logging enable: UDP export has no collector`

**Qué significa:** el log está encendido y no hay adónde enviarlo. Un equipo en ese estado parece registrar todo y no entrega nada, y el registro es justamente lo que tiene que existir un año después.

**Qué hacer:** agregue `logging udp <colector> src <origen>` dentro de `nat` > `cgnat`, o exporte por TCP con `logging tcp <colector>`, en el mismo nivel.

Fíjese dónde se rechaza esto: **aquí**, y no en el dataplane. Si se rechazara allá, el resto del cambio ya se habría aplicado.

# `pool '<nombre>': no prefix-inside` / `no prefix-outside`

**Qué significa:** un pool sin uno de los dos lados no traduce nada. No es un ajuste que se completa después: un pool así aceptado sería un pool que existe y no sirve.

**Qué hacer:** el rechazo dice cuál de los dos falta y muestra la instrucción que lo completa:

```
error: pool 'RFC6598': no prefix-inside and no prefix-outside
    e.g. 'prefix-inside 100.64.0.0/10', 'prefix-outside 203.0.113.0/28'
```

Son los **prefijos del pool** —quién llega (`prefix-inside`) y a qué se traduce (`prefix-outside`)—, no el rol de la interfaz (`interface <nombre> inside|outside`), que es otra cosa. Hasta la versión 0.148.2 el mensaje decía `inside and outside required`.

# `pool '<nombre>' would be refused`

**Qué significa:** el dataplane miró la definición entera —tamaño de bloque, superposición de prefijos, capacidad, y si el rango público choca con una dirección local— y dijo que no.

**Qué hacer:** lea la línea siguiente. Trae el motivo del dataplane, con sus propias palabras.

# `block-stride applies to bpa pools only, not to pool <nombre>`

**Qué significa:** el pool está en `mode deterministic` y tiene `block-stride`, que solo vale en BPA.

El `block-stride` dice a qué distancia queda el **segundo** bloque de un suscriptor que llenó el primero, contada a lo largo de los bloques **mapeados** de su dirección pública. En un pool `deterministic` el bloque extra no sale de ahí: sale de la **reserva**, que es un conjunto aparte con su propia regla de elección. Es un bloque libre de la reserva en la misma dirección del suscriptor, si la porción de ese worker tiene uno; si no, cualquier bloque libre que la porción de ese worker tenga en la reserva, en cualquier dirección (vea [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA)). Ese camino nunca pasa por los bloques mapeados, y por eso el `block-stride` nunca se lee ahí: en ningún tamaño y en ninguna máquina.

**Qué hacer:** el rechazo muestra las dos líneas en conflicto, el `mode` y el `block-stride`. Cualquiera de las dos lo resuelve, y la elección es suya: quite el `block-stride`, o ponga el pool en `mode bpa`.

Es la misma simetría de `reserve`, que solo existe en pool determinístico: cada uno de los dos ajustes pertenece a un solo modo, y el equipo prefiere decirlo antes que guardar un ajuste que nunca tendría efecto. Un pool que **era** dinámico, tenía `block-stride` y pasa a `deterministic` cae justo aquí. Este es el momento de enterarse de lo que pierde, no meses después, mirando una pantalla que promete una distribución que el equipo no hace.

## Archivo guardado por una versión anterior

Un archivo antiguo puede tener los dos en el mismo pool, porque la combinación se aceptaba y el `block-stride` simplemente nunca valía ahí.

* **En el arranque el equipo no rechaza ese archivo.** Levanta el pool sin el `block-stride`, exactamente como ya funcionaba, y deja en el log del arranque la línea `note: block-stride <n> dropped from pool <nombre>`. El próximo `save` graba el archivo sin la línea.
* **Un** `**rollback**` a una revisión que todavía tiene los dos carga la revisión en la candidata y no aplica nada, como cualquier `rollback`. Es el `commit` siguiente el que cae en el rechazo de arriba.
* En un equipo que arrancó por ese camino, el pool ya está funcionando **sin** el `block-stride`. Entonces lo que ese `commit` rechaza es la línea agregada a un pool que sigue donde está, y no un pool nuevo.

La diferencia entre el arranque y el prompt es deliberada. En el arranque nadie está mirando, y un equipo que levanta sin ningún pool por un ajuste que nunca tuvo efecto es un precio que nadie pidió pagar.

# Ver también

* [Lo que el commit rechaza, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) — todos los mensajes
