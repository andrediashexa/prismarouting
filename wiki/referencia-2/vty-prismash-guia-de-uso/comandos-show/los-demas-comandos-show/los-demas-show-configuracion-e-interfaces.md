# Los demás show: configuración e interfaces

Esta página lista los `show` de configuración y de interfaces que no tienen página propia. Úsela para verificar lo que está configurado, lo que va a cambiar y cómo están los puertos.


:::info
**En pocas palabras:** la **candidata** es la configuración que usted está editando; la **vigente** es la que el equipo está usando. `show configuration` muestra la primera, `show running-config` la segunda, y `show configuration compare` la diferencia.

:::

# Ejemplo

```
prisma> show running-config interface ens16.3002
```

Muestra solo el bloque de la interfaz `ens16.3002`, tal como está vigente. La salida completa está en [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie).

# Configuración

| Comando | Muestra |
|---------|---------|
| `show configuration` | La configuración candidata; en el modo operativo, donde no hay candidata, la vigente |
| `show configuration compare` | Las diferencias de la candidata contra la configuración vigente, o `no differences` |
| `show configuration pending` | Lo que tiene el archivo guardado para una placa que el equipo no tenía en el arranque, y que quedó esperándola (vea *Commit, rollback y save*) |
| `show running-config` (o `show run`) | La configuración en efecto, CGNAT y enrutamiento |
| `show running-config interface <nombre>`, `show configuration interface <nombre>` | Solo el bloque de una interfaz, en lo que está en efecto o en la candidata |
| `show this` | La configuración del nivel en el que usted está. Vea [show this y show configuration](/s/wiki-es/doc/show-this-y-show-configuration-lo-que-esta-configurado-SYBdlaKz57) |
| `show rollback` | Las revisiones con commit disponibles, con fecha y comentario |

# Interfaces y placas

| Comando | Muestra |
|---------|---------|
| `show interface [<nombre>]` (o `show interfaces`) | Las interfaces del dataplane; con el nombre, una interfaz en detalle, con los contadores |
| `show interface terse`, `description`, `utilization` | Las tres lecturas de interfaz: estado administrativo y de enlace, descripción, y cuánto está pasando ahora |
| `show interface drops` | Por qué cada interfaz descartó lo que descartó, con lo que ningún contador explica |
| `show interface transceiver`, `show interface <nombre> transceiver` | El módulo de cada puerto: identidad, temperatura, tensión, bias, potencias de TX y RX y los límites del módulo |
| `show hardware` | Las placas de red físicas del equipo, con dirección PCI, driver, enlace y **cuál de ellas lleva la ruta por defecto** |
| `show lacp` | Los bundles LACP: cada miembro y si está en el bundle |
| `show tunnel [<túnel>]` | Los túneles: tipo, extremos, tablas, MTU, MSS, y si cifran. GRE e IPIP aparecen como `NOT ENCRYPTED` |

Los comandos de interfaz están explicados en [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie), y `show hardware` en [show hardware y show version](/s/wiki-es/doc/show-hardware-y-show-version-las-placas-y-las-versiones-EgnpSqZL6g).

# Ver también

* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — la guía de estas páginas
