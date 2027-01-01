# rename: renombrar y seguir las referencias

Esta página muestra cómo cambiar el nombre de un pool, de una lista, de una route-map, de un peer-group o de una interfaz creada por la configuración, sin dejar ninguna línea apuntando al nombre viejo.


:::info
**En pocas palabras:** `rename` cambia el nombre donde se declara **y en todo lugar que apunta a él**. Cambia solo la candidata; el `commit` lo aplica. Renombrar un pool lo recrea en el dataplane, y las sesiones en curso en él caen.

:::

# Ejemplo comentado

```
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

El equipo indica en cuántos lugares cambió el nombre. Revise con `show configuration compare` y aplique con `commit`.

# La sintaxis

```
rename <caminho> <nome> to <nome-novo>
```

La ruta es relativa al nivel en el que usted está, como en Junos:

| Dónde está usted | Cómo renombrar el pool `lab` |
|------------------|----------------------------|
| en la raíz       | `rename nat cgnat pool lab to lab-a` |
| dentro de `nat` > `cgnat` | `rename pool lab to lab-a` |

# Qué se puede renombrar, y qué lo sigue

| En la raíz | Lo que sigue |
|------------|--------------|
| `rename nat cgnat pool <nombre> to <nuevo>` / `rename nat nat64 pool ...` | el pool; un nombre único entre `cgnat` y `nat64`, como en el dataplane |
| `rename ip prefix-list <nombre> to <nuevo>` / `rename ipv6 prefix-list ...` | las entradas (con la descripción de cada una), el `prefix-list-inside`/`-outside` de un pool, el `match ip address prefix-list` de una route-map, el `neighbor ... prefix-list` de BGP, el `area ... filter-list prefix` de OSPF |
| `rename route-map <nombre> to <nuevo>` | las entradas y cada `route-map <nombre>` que la usa: BGP, `redistribute`, `ip protocol`, `call` |
| `rename router bgp <AS> peer-group <nombre> to <nuevo>` | la declaración y cada `neighbor` de esa instancia que lo nombra; desde dentro de `router bgp`, `rename peer-group <nombre> to <nuevo>` |
| `rename interface <nombre> to <nuevo>` | una subinterfaz (el padre queda igual), un loopback o un bundle: el bloque, la estrofa de FRR, la ruta estática, el `passive-interface`, el `track` de VRRP |


:::warning
**Renombrar un pool lo recrea en el dataplane** con el nombre nuevo. El mapeo es el mismo, pero las sesiones en curso en él caen, como en cualquier cambio que recrea un pool.

:::

**Lo que queda fuera, por ahora:** los nombres de `policy-options` (el compilador deriva de ellos las route-maps `PO-`), las VRFs y las cuentas. Un puerto físico también: su nombre es el de la placa, no el de la configuración.

# Qué se rechaza

El resultado pasa por las mismas verificaciones que `replace pattern` (la línea verificada en su nivel y después el `commit check`), y nada queda en la candidata si algo falla. Además, `rename` rechaza:

* un nombre que ya existe;
* una línea de enrutamiento que menciona el nombre antiguo en un lugar que la VTY no sabe leer. En lugar de renombrar el resto y dejar esa línea apuntando a nada, no renombra nada.

```
error: rename: that name is taken; nothing renamed
    'CGN-OUT' is already a prefix-list here, or a name it would collide with
error: rename: a reference this VTY cannot follow; nothing renamed
    distribute-list prefix CGN-INSIDE out
    change that statement by hand first, or take the reference out
```

Por la API nada cambia: `ConfigService.Edit` acepta la línea como el prompt, y `SetConfig` ya recibe la candidata completa.

# Ver también

* [replace pattern: cambiar un texto en muchas líneas](/s/wiki-es/doc/replace-pattern-cambiar-un-texto-en-muchas-lineas-9fTnMQTU0u)
* [Comandos del VTY: operativo, configuración y cambios masivos](/s/wiki-es/doc/comandos-del-vty-operativo-configuracion-y-cambios-masivos-Sm7TjEZzzS): la visión general
