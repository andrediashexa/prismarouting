# show this y show configuration: lo que está configurado

Esta página muestra cómo ver la configuración del bloque en el que usted está, y cómo saber qué líneas verificó el equipo y cuáles solo transmitió al enrutamiento. Úsela mientras edita, antes del `commit`.


:::info
**En pocas palabras:** `show this` muestra la **candidata** (lo que usted está construyendo) solo del nivel en el que está. La marca `<- not checked` indica que el equipo no tiene gramática para esa línea y la entregó al enrutamiento tal como se escribió.

:::

# `show this`: lo que hay en la jerarquía en la que estoy

Dentro de un bloque de configuración, `show this` muestra lo que tiene ese bloque, y nada por encima de él:

```
prisma# [edit nat / cgnat / pool residential] show this
pool residential
 prefix-inside 100.64.0.0/22
 prefix-outside 200.150.0.16/30
 block-size 512
 policy interleaved
 mode deterministic
 tcp-mss 1400
 exit
```

Muestra la **candidata**, no la configuración vigente: quien está en medio de una edición pregunta sobre lo que está construyendo.

**Por qué** `**policy**` **y** `**mode**` **aparecen sin que usted los haya escrito.** No es la pantalla agregando nada. Son los tres campos que todo pool tiene por construcción (`block-size`, `policy` y `mode`), y un pool sin ellos no existe. Si la pantalla los omitiera cuando están en el valor por defecto, dejaría de decir lo que está haciendo el pool mientras el pool lo sigue haciendo. Es la misma razón por la que `no policy` se rechaza.

## Lo que muestra cada nivel

| Dónde está usted | Lo que muestra `show this` |
|------------------|--------------------------|
| Dentro de un pool | El bloque tal como se escribe ahí: `pool residential` y los campos |
| En `cgnat`       | Lo que tiene el nivel    |
| En `nat`         | El bloque entero         |
| En `system` y en los niveles debajo de él | Lo que tiene ese nivel   |

`show configuration` y `show running-config` muestran el equipo entero:

* el CGNAT como el bloque `nat` > `cgnat` (pools y ajustes globales, en el orden en que se escriben);
* el lado de CGNAT de cada interfaz (`cgnat inside` o `cgnat outside`) dentro del bloque de la propia interfaz;
* las rutas estáticas en un bloque `router static`.

Es también como graba `save`. Por eso copiar la pantalla a un archivo y volver a cargarlo funciona.

El prompt nombra dónde está usted, incluso en qué pool o en qué interfaz (`[edit interface enp2s0]`), para que la próxima declaración no caiga en el bloque equivocado.

# Lo que el equipo verificó, y lo que solo transmitió

`prismash` conoce parte de las sentencias de enrutamiento y transmite el resto al enrutamiento sin leerlo. La pantalla marca la diferencia:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

**Qué quiere decir la marca** `**<- not checked**`**:** este equipo no tiene gramática para esta línea y la entregó al enrutamiento exactamente como se escribió.

* **No** quiere decir que la línea esté mal. Mucha configuración correcta de FRR pasa por aquí.
* Quiere decir que quien verificó fue el enrutamiento, en el `commit`, y no `prismash`, en el prompt.

**Lo que decide la marca** es la misma lista que ofrece `?` en ese bloque. Por eso la **misma** sentencia puede salir marcada en un lugar y no en otro: `soft-reconfiguration inbound` se conoce dentro de `address-family` y no se conoce directamente dentro de `router bgp`.

**Dónde aparece:** en `show configuration`, `show running-config` y `show this`. La más útil es la de `show this`, porque aparece **mientras usted todavía está escribiendo**, y no después.

**En un bloque que el equipo no modela de ninguna forma**, la marca viene ya en el encabezado. La noticia ahí es que no se leyó nada de ese bloque:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

## La marca es solo de pantalla

* No entra en el archivo que graba `save`, no va al enrutamiento en el `commit` y no aparece en las revisiones de rollback: el archivo que lee el equipo en el arranque tiene que ser un archivo que el enrutamiento acepte.
* Copiar la pantalla marcada a un archivo y volver a cargarla funciona: el equipo quita la marca y la línea final al leerla.
* La línea final (`! prismash: ...`) solo aparece cuando hay algo marcado. Un aviso que aparece siempre es un aviso que nadie lee.

# Ver también

* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — `show configuration compare`, `show rollback` y los demás comandos de configuración
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
