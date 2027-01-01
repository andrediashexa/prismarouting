# Política de enrutamiento: qué verifica la VTY

Esta página explica qué verifica la VTY cuando usted escribe prefix-lists y route-maps, y qué quiere decir `commit complete` después de un cambio de enrutamiento.


:::info
**En pocas palabras:** las prefix-lists y route-maps las guarda el enrutamiento (FRR). Si sus daemons están detenidos, acepta la línea y no guarda nada — por eso el `commit` la rechaza. Después de aplicar, el equipo lee de vuelta lo que el FRR está ejecutando; `commit complete` solo aparece si todo lo que usted escribió está ahí.

:::

# La VTY completa los nombres que existen

Las prefix-lists y route-maps se escriben en la sintaxis del enrutamiento y las guarda él. La VTY completa los nombres que el equipo ya tiene:

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-CLIENTES   ip prefix-list
```

El autocompletado sale de la misma fuente a la que responde el `show running-config`, así que no ofrece un nombre que el equipo no tiene.

# Qué agrega el equipo a una prefix-list

Tres cosas de una prefix-list son del equipo, por encima de la sintaxis del enrutamiento:

| Comando | Qué hace |
|---------|----------|
| `... description <texto>` al final de una entrada | una descripción por entrada, guardada por el equipo porque el enrutamiento no tiene descripción por entrada |
| `ip prefix-list <lista> insert seq <n> before\|after seq <m>` | cambia una entrada de lugar, al estilo de Junos |
| `ip prefix-list <lista> resequence` | renumera la lista de 10 en 10 |

Las descripciones acompañan a las entradas en los dos casos. Para cambiar el nombre de una prefix-list, de una route-map o de un peer group BGP en todos los lugares que lo citan, use `rename` en el modo de configuración.

# La política necesita los daemons de enrutamiento en marcha


:::warning
**Prefix-list y route-map no pertenecen a ningún protocolo**, así que no es el `bgpd` el que las guarda. Con el daemon dueño detenido, el enrutamiento **acepta la línea y no guarda nada**, sin error.

:::

El `commit` la rechaza en ese caso y dice qué daemon falta y qué hacer:

```
error: 2 policy statement(s) need mgmtd, which is not running
    first one: ip prefix-list PL-CLIENTES seq 10 permit 200.150.0.0/24
    they would commit and store nothing. mgmtd is started by frr itself, not
    listed in /etc/frr/daemons - so frr did not finish starting. 'systemctl
    restart frr' and read its journal
```

El consejo es **diferente** del que sale para `bgpd`, a propósito. `zebra`, `mgmtd` y `staticd` no están en `/etc/frr/daemons`: quien los levanta es el propio `frr`. Si uno de ellos no está en marcha, no hay línea que habilitar — lo que pasó es que el `frr` no terminó de arrancar, y la respuesta está en su journal. Las estáticas responden con la misma frase, cambiando `staticd` por `mgmtd`.

Una estrofa `router bgp` que no va a ninguna parte se nota: ninguna sesión sube. Una prefix-list que no va a ninguna parte es invisible hasta que el tráfico que debía filtrarse no se filtra.

# Los avisos del enrutamiento le llegan a usted

Los avisos del enrutamiento le llegan al operador incluso cuando el `commit` tiene éxito:

```
frr: The route-map 'RM-CLIENTES' does not exist.
commit complete
```

Antes esa línea se descartaba, y la persona salía con una política que apuntaba a nada.

# Qué pasó a significar `commit complete`

Después de aplicar, el equipo **lee de vuelta la configuración que el FRR está ejecutando** y la compara con lo que usted escribió. Si una declaración que este commit introdujo no está ahí, lo rechaza y dice cuáles.

Esto existe porque la herramienta que aplica la configuración puede terminar con éxito habiendo descartado una línea. El síntoma es el peor que existe: usted sale de la ventana de mantenimiento creyendo que aplicó, y el problema aparece días después, sin que nadie relacione una cosa con la otra.


:::info
**No todo lo que el FRR acepta lo guarda, y eso no es un error.** Tres formas, todas medidas en este equipo y no deducidas:

* **Lo omite.** `ip ospf hello-interval 10` es su valor por defecto, así que lo acepta y no lo graba. Pero `ip ospf dead-interval 40` también es el valor por defecto y ese sí lo graba — o sea, **no se puede prever por el valor**, es declaración por declaración.
* **Lo reescribe.** `passive-interface vppwan0` vuelve como `ip ospf passive`, dentro de la estrofa de la interfaz y no de la del router. `continue 20` vuelve como `on-match goto 20`. El propio FRR avisa cuando usted escribe la primera.
* **Ya lo tenía activado.** `neighbor 10.0.0.2 activate` en una familia ipv4-unicast es implícito, así que lo acepta y no graba nada.

El equipo conoce esas formas y no se queja de ellas. Usted no necesita cambiar cómo escribe.

:::

**Route-map y prefix-list tienen un tratamiento más estricto.** Si el enrutamiento aceptó la sintaxis y el daemon que aplica la política rechazó la línea, el `commit` dice `FRR refused <n> line(s) of your route-maps and lists`, lista las líneas y **vuelve al estado anterior**. Una cláusula que perdió un `set` o un `match` sigue corriendo, haciendo lo que nadie escribió; por eso el equipo deshace en lugar de solo avisar.

Si aparece un rechazo de la lectura de vuelta, la lectura es: **lo que guarda este equipo y lo que está ejecutando el FRR no son lo mismo.** `show configuration` muestra la de este equipo; `start shell` y luego `vtysh -c "show running-config"` muestra la del FRR. Vea [Rechazos del enrutamiento (FRR)](/s/wiki-es/doc/rechazos-del-enrutamiento-frr-66CdvzWDj7).

# Próximo paso

* [API de gestión: cómo activarla](/s/wiki-es/doc/api-de-gestion-como-activarla-950crWhUjz)
