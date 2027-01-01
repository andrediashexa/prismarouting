# show interface drops: por qué descartó la interfaz

Esta página muestra de qué está hecho el contador de descartes de cada interfaz. Úsela cuando `show interface` muestra descartes y usted necesita saber si son normales o un problema.


:::info
**En pocas palabras:** `show interface drops` lista, para cada interfaz que descartó algo, los motivos que suman el contador. Cada motivo viene marcado `expected` (normal en un equipo en servicio) o `look` (averigüe quién lo provoca). Lo que ningún contador explica aparece en una última línea, separada.

:::

`show interface` muestra cuántos paquetes descartó una interfaz, y `show cgnat drops` explica lo que descartó el CGNAT. Ninguno de los dos dice **de qué está hecho** el contador de descartes de una interfaz. Este sí lo dice.

# Ejemplo

```
show interface drops
```

```
prisma> show interface drops
  ens16.3002
      dropped 856016 of 45753584 received (1.9%)
          689458  aimed at a block nobody holds                     expected
          161137  aimed at a port in no block                       expected
            3910  a reply with no session                           expected
            1016  GRE that is not PPTP's                            expected
             395  a protocol the CGNAT does not translate           expected
              67  malformed: cut short                              look
              33  not explained by any counter read
```

# Cómo leerlo

* La primera línea de cada interfaz da el total descartado, sobre el total recibido, y el porcentaje.
* Cada línea siguiente es un motivo: cuántos paquetes, qué eran, y la marca.
* **La última línea de cada interfaz es un número.** Un motivo solo se atribuye a una interfaz cuando los contadores bastan para decir a cuál. Lo que ningún contador leído explica aparece en `not explained by any counter read`, y la pantalla nunca afirma que todo está explicado cuando no lo está.

| Marca | Quiere decir | Ejemplos |
|-------|--------------|----------|
| `expected` | Lo que cuenta un equipo en servicio | Un barrido de internet sobre un bloque que nadie tiene; LLDP en un puerto donde está apagado |
| `look` | Un contador que, cuando crece, le pide a usted que averigüe quién lo provoca | Tramas MPLS que llegan a un equipo que no enruta MPLS |

# Detalles de la cuenta

* **El contador de un puerto físico incluye el de sus subinterfaces.** Por eso la pantalla resta el de las subinterfaces antes de comparar el puerto con sus motivos.
* Los contadores del dataplane se suman entre todos los workers. Los motivos que no corresponden a una sola interfaz aparecen aparte, en `not tied to one interface`.
* La pantalla lee contadores: no captura paquetes, y cuesta pocas consultas al dataplane en un equipo que está llevando suscriptores.

# Ver también

* [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) — la visión general
* [show cgnat: las preguntas del CGNAT](/s/wiki-es/doc/show-cgnat-las-preguntas-del-cgnat-LA41z4ngE8) — `show cgnat drops`, lo que descartó el CGNAT
