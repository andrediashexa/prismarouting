# Registros: verificar la exportación

Esta página muestra cómo saber, en el equipo, si los registros están llegando al colector, y la prueba que demuestra que la retención aguanta una caída.

# El comando

```
show cgnat logging
```

La pantalla tiene una parte para el UDP y una para cada transporte TCP.

| Línea | Qué responde |
|-------|--------------|
| `state` | si la exportación por UDP está activa |
| `exporter` | adónde va el UDP. `none: nothing is sent over UDP` quiere decir que nada sale por UDP, **aun con** `**state enabled**` |
| `sender` | quién envía el UDP: el contenedor de log, o el dataplane y por qué |
| `exhaustion` | cuántas repeticiones de puertos agotados no se convirtieron en registro: va uno por suscriptor cada 10 segundos |
| `queue`, `export` | eventos descartados con una cola llena, la de un núcleo del dataplane o la del contenedor de log |
| `boot marker` | el template del marcador, cuántos se enviaron y el instante de inicio de esta encarnación del dataplane |
| `TCP streams carried by` | quién lleva los dos transportes TCP: `the log container` o `the dataplane` |
| `TCP transport` y `syslog transport` | cada una con el colector y el estado de la conexión: `connected`, `connecting` o `disconnected`; un transporte desactivado aparece como `disabled` |
| `enterprise` | en syslog: el número de empresa, la facility y la severity en uso |
| `spill` | por transporte: bytes que fueron al disco, cuántos ya volvieron al colector y cuántos se descartaron, desde el inicio |
| `file` | por transporte: los bytes en el archivo de desborde ahora, su tope y cuánto ya rechazó el tope |
| `ceiling` | por transporte: de dónde vino el tope (el volumen de log, lo que queda reservado y cuántos transportes lo dividen, o los 256 MB fijos cuando el desborde no está en un volumen propio) y, en la línea de abajo, cuántos días de colector caído aguanta con 200 mil suscriptores |

# Qué buscar

| Lo que usted ve | Qué quiere decir | Qué hacer |
|-----------------|------------------|-----------|
| `disconnected` por más de algunos segundos | el colector está caído o inalcanzable por las rutas del Linux. Los bytes en disco en la línea `spill` suben mientras eso dure | traer el colector de vuelta o corregir la ruta hasta él |
| descartados en la línea `spill` por encima de cero | hubo registros perdidos | revisar el espacio del volumen de log y el colector |
| la línea `file` llegando al tope | el colector lleva caído demasiado tiempo, y lo que venga después del tope se va a perder | traer el colector de vuelta antes del tope |
| bytes en disco y reenviados iguales, con la conexión `connected` | el colector volvió y recibió todo lo que quedó atrás | nada      |

# Otros avisos

* **UDP:** el autotest de arranque compara lo que pide la configuración con lo que tiene el dataplane, y falla cuando los dos no coinciden.
* **Pool sin exportación:** el `commit check` avisa, nombrando el pool, cuando un pool BPA (o determinístico con `reserve`) queda en un equipo en el que nada exporta.
* **Colector que desaparece y vuelve:** el propio equipo lo registra, en `show log kind collector`. Ese registro va a los colectores de syslog de `system` > `logging`. Por SNMP, los avisos `recordsTransportChange` y `recordsLost` le dicen lo mismo al NMS.

# Cómo saber si salió bien

Antes de dar la retención por montada, haga la prueba que importa:


1. Con tráfico de suscriptores pasando, tire el colector por algunos minutos.
2. Traiga el colector de vuelta.
3. Verifique en el **colector** que llegaron las asignaciones y liberaciones del intervalo.


:::success
Las asignaciones y liberaciones del intervalo están en el colector, y `show cgnat logging` muestra la conexión `connected`, con bytes en disco y reenviados iguales: la retención aguanta una caída del colector.

:::

# Ver también

* [Adónde van los registros: colector, transporte y retención](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V)
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy)
