# Configurar la exportación

Esta página muestra cómo activar la exportación de los registros de conexión de un pool BPA, por UDP, TCP o syslog.


:::info
**En pocas palabras:** para UDP, diga primero **adónde** (`logging udp <colector> src <origen>`) y después actívela (`logging enable`). Para TCP, basta con `logging tcp <colector>`. Los dos transportes son independientes.

:::

# Activar la exportación por UDP

La exportación por UDP necesita saber **adónde** ir antes de activarse. Son dos comandos, en este orden:

```
configure
 nat
  cgnat
   logging udp <colector> src <origen> [port <n>]   destino del UDP
   logging enable                                  activa la exportación UDP
   exit
  exit
 commit
```

* `src` es la dirección de origen de los paquetes IPFIX y **no es opcional**: sin ella el equipo rechaza. Use una dirección que el colector reconozca como de este equipo, normalmente la de gestión.
* Sin `port`, vale 4739, el puerto registrado por la RFC 7011.

El destino UDP vuelve en `show running-config`, sobrevive a `save`, a `rollback` y al arranque, y se reaplica en el orden correcto: el destino antes que el estado.

# Los demás comandos

Todos están dentro de `nat` > `cgnat`:

| Comando | Qué hace |
|---------|----------|
| `logging tcp <colector> [port <n>]` | exportación por TCP |
| `logging tcp disable` | desactiva el transporte TCP |
| `logging syslog <colector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta los mismos eventos como líneas syslog (RFC 5424) |
| `logging syslog disable` | desactiva el transporte syslog |
| `logging udp disable` | borra el destino UDP |
| `logging disable` | desactiva la exportación UDP |

El syslog tiene sus propios detalles en [Cuando su colector solo habla syslog](/s/wiki-es/doc/cuando-su-colector-solo-habla-syslog-EEdBanKrW6).

# Si activa la exportación sin decir adónde

`commit check` rechaza antes de aplicar cualquier cosa:

```
error: cgnat logging enable: UDP export has no collector
    nothing would leave this box; add 'logging udp <collector> src <source>'
    beside it under 'nat' / 'cgnat', or export over TCP with 'logging tcp
    <collector>'
    the dataplane refuses the statement, and it would refuse it half way
    through this commit
```

`logging tcp` **no** satisface ese requisito: los dos transportes son caminos independientes, y `logging enable` activa el de UDP.

El rechazo vale cuando es **este cambio** el que crea el problema. En un equipo que ya está en ese estado (exportación activada y el destino borrado por debajo), la misma frase sale como `warning:` y el commit pasa. Si no, la única configuración que el equipo no podría aplicar sería justamente la que lo corrige.


:::warning
**En versiones hasta la 0.63.0, la exportación por UDP no funcionaba en ningún appliance instalado.** No había comando en la VTY que dijera a qué colector enviar, así que el dataplane rechazaba `logging enable`, y el `commit` respondía `commit complete` por encima de ese rechazo. Una operación que creía estar guardando registros de retención legal no estaba guardando nada.

Si usted opera en modo BPA (llamado `dynamic` hasta la 0.151.0) y activó la exportación por UDP en una versión anterior, trátelo como un hueco de retención en ese período: los registros de ese intervalo no existen. La exportación por TCP nunca se vio afectada.

:::

# Cómo saber si salió bien

```
show cgnat logging
```

Una línea `exporter` con dirección prueba que existe un destino UDP, y el transporte TCP aparece como `connected`. Detalles en [Verificar la exportación y ver los registros en vivo](/s/wiki-es/doc/verificar-la-exportacion-y-ver-los-registros-en-vivo-03lzwDp0pm).

# Próximo paso

[Verificar la exportación y ver los registros en vivo](/s/wiki-es/doc/verificar-la-exportacion-y-ver-los-registros-en-vivo-03lzwDp0pm)
