# Verificar la exportación y ver los registros en vivo

Esta página muestra cómo confirmar que el equipo realmente está exportando los registros de conexión, y cómo ver cada registro en el momento en que sale.


:::info
**En pocas palabras:** `show cgnat logging` muestra el estado de cada transporte, el destino y el spill. `exporter none` quiere decir que nada sale por UDP, aun con `enabled`. `monitor cgnat logging` muestra los eventos de bloque en vivo, sin estorbar la exportación.

:::

# Verificar el estado

```
show cgnat logging       estado de la exportación y adónde va
```

## La parte del UDP

* Una línea `exporter` con dirección es la prueba de que existe un destino.
* `exporter none` significa que nada sale por UDP, **aun con el estado** `**enabled**`. Borrar el destino no desactiva la exportación, solo la deja sin adónde ir.
* La línea `sender` dice quién envía el IPFIX sobre UDP y, cuando es el dataplane, por qué.

## Las partes del TCP y del syslog

Cada una dice:

* el colector y si está `connected`, `connecting` o `disconnected`;
* cuánto se envió ya y cuánto está pendiente;
* la línea `spill`: bytes en el disco, cuántos ya volvieron al colector y cuántos se descartaron.

Un transporte desactivado aparece como `disabled`.

Encima de las dos, una línea dice quién lleva los flujos TCP: `TCP streams carried by the log container` (el contenedor de log del equipo), o `TCP streams carried by the dataplane` cuando el contenedor no está en marcha.

## El archivo de spill

* La línea `file` de cada transporte dice cuántos bytes tiene ahora el archivo de spill, su techo y cuánto ya rechazó el techo.
* La línea `ceiling`, debajo de ella, dice de dónde vino el techo (el volumen de log, lo que queda reservado y cuántos transportes lo comparten, o los 256 MB fijos) y cuántos días de colector caído aguanta a 200 mil suscriptores.

## Lo que el equipo verifica solo

El autotest de arranque también verifica esto, y compara dos cosas diferentes: lo que se le ordenó hacer al equipo y lo que el dataplane realmente tiene. Si la configuración pide exportación y el dataplane no la tiene, el arranque falla y dice cuál de las dos mitades no funcionó. Una configuración rechazada es indistinguible de una que está funcionando cuando se mira solo el archivo.

## Los bloques en uso ahora

```
show cgnat logging       estado de la exportación
show cgnat blocks        bloques actualmente asignados (y cuántos están fijados)
```

`show cgnat blocks` muestra los bloques en uso ahora; los registros ya exportados están en el colector.

# Ver los registros en vivo

`show cgnat logging` muestra contadores. Para ver los propios registros que el equipo está exportando, uno por línea, mientras ocurren:

```
monitor cgnat logging
```

```
monitor cgnat logging   Ctrl-C to stop
  each block event as the dataplane exports it, at the time its record carries.
  Whether an event reached a collector is not known one by one: the '--' lines
  say what each stream sent.
21:26:05 BOOT      this dataplane has been up since 2026-10-02 21:26:01
21:26:10 ALLOC     100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:10 EXHAUSTED 100.64.0.12     no free block in pool din
21:26:12 RELEASE   100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:15 -- ipfix-udp 10.0.0.2:4739  by the dataplane:  +7 sent
21:26:15 -- +30 exhaustion repeats held back
```

## Cómo leerlo

| Línea | Qué significa |
|-------|---------------|
| `ALLOC` | el suscriptor recibió el bloque |
| `RELEASE` | el suscriptor devolvió el bloque |
| `EXHAUSTED` | lo pidió y no había bloque libre; uno por suscriptor cada 10 segundos, no uno por paquete rechazado |
| `BOOT` | desde cuándo está en marcha este dataplane |
| `--`  | por transporte, cuánto se envió, cuánto está esperando y cuánto se perdió; sale cada 10 segundos, solo cuando algo cambió |

Cada evento trae la IP del suscriptor, la IP pública, el rango de puertos y el pool por su nombre. La hora es la misma que va en el registro. Cuando el equipo conoce la identidad del suscriptor (login PPPoE o DHCP), aparece justo debajo.

La pantalla no sabe si **un** registro específico llegó al colector: la exportación cuenta por transporte, no por registro, y el encabezado lo dice.

## Filtros

Se pueden combinar:

```
monitor cgnat logging subscriber 100.64.0.5      solo ese suscriptor
monitor cgnat logging public 200.150.0.16:2000   solo quien usa ese puerto público
monitor cgnat logging event release              solo un tipo de evento
monitor cgnat logging pool din                   solo ese pool
monitor cgnat logging seconds 60                 se detiene solo después de 60 s
monitor cgnat logging raw                        la forma en el cable
```

Con `raw`, cada evento sale como el registro IPFIX campo por campo (323 hora, 230 tipo de evento, 8 suscriptor, 225 IP pública, 361/362 puertos, 283 pool, 371 identidad) y, si el syslog está configurado, la línea RFC 5424 exactamente como la recibe el colector.

El monitor solo lee: no detiene, no atrasa y no le quita nada a la exportación. Si se queda atrás (un terminal lento, por ejemplo), dice cuántas líneas no mostró.

# Síntoma, causa y qué hacer

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| `exporter none` con `enabled` | destino UDP borrado | configure `logging udp <colector> src <origen>` |
| TCP o syslog en `disconnected`, `spill` creciendo | colector caído o inalcanzable | restablezca el colector; los bytes vuelven al reconectarse, en orden |
| `spill` con descartes | archivo de spill en el techo | el colector estuvo caído más tiempo del que aguanta el techo: hay un hueco de registros |
| El arranque falla en la exportación | la configuración pide exportación y el dataplane no la tiene | lea en el mensaje del autotest qué mitad no funcionó |

# Próximo paso

[De dónde viene el nombre del suscriptor](/s/wiki-es/doc/de-donde-viene-el-nombre-del-suscriptor-bwgR0T7Xhu)
