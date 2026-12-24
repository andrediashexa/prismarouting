# Modo BPA: IPFIX por bloque, el nombre del suscriptor y el syslog

El IPFIX por bloque del modo BPA, cómo dar nombre al suscriptor en el registro y qué hacer si su colector solo habla syslog. Esta página forma parte de [Logging IPFIX y trail de auditoría](/s/wiki/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy).

# Modo BPA: IPFIX por bloque

Un registro por **asignación de bloque** (RFC 8158) — no por flujo. Es la diferencia entre algunos registros por suscriptor por día y uno por conexión.

Tres transportes, que pueden estar activos al mismo tiempo:

| Transporte | Por dónde sale | Cuándo usarlo |
|------------|----------------|---------------|
| IPFIX sobre UDP | por el contenedor de log del equipo, desde un socket en la dirección `src`; por el propio dataplane cuando el exportador está en una VRF, cuando el contenedor no puede usar esa dirección o cuando no está en marcha | telemetría. Pierde registros bajo congestión, sin aviso |
| IPFIX sobre TCP | por el Linux del equipo (el contenedor de log; el propio dataplane, si el contenedor no está en marcha), con spill en disco si el colector se cae | **retención legal**. Lleva la identidad del suscriptor, como el syslog; el UDP no |
| syslog (RFC 5424 sobre TCP) | por el Linux, con el mismo spill | el colector que solo lee syslog, que es la mayoría |


:::warning
**Un pool BPA sin ninguna exportación es un pool que no puede responder a una orden judicial.** En modo BPA el registro exportado es la única prueba de quién tenía un puerto público. `commit check` y `commit` advierten, nombrando el pool, cuando un pool BPA — o determinístico con `reserve` — va a quedar en un equipo en el que nada exporta: ni UDP activado con colector, ni colector TCP, ni syslog. Es una advertencia y no un rechazo, porque un pool montado antes de que exista el colector es una configuración correcta; pero no lo deje llevando suscriptores así.

:::

## Configurar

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

`src` es la dirección de origen de los paquetes IPFIX y **no es opcional**: sin ella el equipo rechaza. Use una dirección que el colector reconozca como de este equipo — normalmente la de gestión. Sin `port`, vale 4739, el puerto registrado por la RFC 7011.

Los demás comandos, todos dentro de `nat` > `cgnat`:

| Comando | Qué hace |
|---------|----------|
| `logging tcp <colector> [port <n>]` | exportación por TCP |
| `logging tcp disable` | desactiva el transporte TCP |
| `logging syslog <colector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta los mismos eventos como líneas syslog (RFC 5424) |
| `logging syslog disable` | desactiva el transporte syslog |
| `logging udp disable` | borra el destino UDP |
| `logging disable` | desactiva la exportación UDP |

El destino UDP vuelve en `show running-config`, sobrevive a `save`, a `rollback` y al arranque — y se reaplica en el orden correcto, el destino antes que el estado.

### Si activa la exportación sin decir adónde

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

El rechazo vale cuando es **este cambio** el que crea el problema. En un equipo que ya está en ese estado — exportación activada y el destino borrado por debajo — la misma frase sale como `warning:` y el commit pasa, porque si no la única configuración que el equipo no podría aplicar sería justamente la que lo corrige.


:::warning
**En versiones hasta la 0.63.0 la exportación por UDP no funcionaba en ningún appliance instalado.** No había comando en la VTY que dijera a qué colector enviar, así que el dataplane rechazaba `logging enable` — y, hasta la 0.63.0, el `commit` respondía `commit complete` por encima de ese rechazo. Una operación que creía estar guardando registros de retención legal no estaba guardando nada.

Si usted opera en modo BPA (llamado `dynamic` hasta la 0.151.0) y activó la exportación por UDP en una versión anterior, trátelo como un hueco de retención en ese período: los registros de ese intervalo no existen. La exportación por TCP nunca se vio afectada.

:::

### Verificar que realmente está exportando

```
show cgnat logging       estado de la exportación y adónde va
```

Una línea `exporter` con dirección es la prueba de que existe un destino; `exporter none` significa que nada sale por UDP, **incluso con el estado** `**enabled**` — borrar el destino no desactiva la exportación, solo la deja sin adónde ir.

La misma pantalla tiene una parte para el transporte TCP y otra para el syslog. Cada una dice el colector y si está `connected`, `connecting` o `disconnected`, cuánto se envió ya y cuánto está pendiente, y la línea `spill`: bytes en el disco, cuántos ya volvieron al colector y cuántos se descartaron. Un transporte desactivado aparece como `disabled`.

Encima de las dos, una línea dice quién lleva los flujos TCP: `TCP streams carried by the log container`, el contenedor de log del equipo, o `TCP streams carried by the dataplane` cuando no está en marcha. En la parte del UDP, la línea `sender` dice lo mismo para el IPFIX sobre UDP y, cuando es el dataplane, por qué. Y la línea `file` de cada transporte dice cuántos bytes tiene ahora el archivo de spill, su techo y cuánto ya rechazó el techo; la línea `ceiling` debajo de ella dice de dónde vino el techo — el volumen de log, lo que queda reservado y cuántos transportes lo comparten, o los 256 MB fijos — y cuántos días de colector caído aguanta a 200 mil suscriptores.

El autotest de arranque también verifica esto, y compara dos cosas diferentes: lo que se le ordenó hacer al equipo y lo que el dataplane realmente tiene. Si la configuración pide exportación y el dataplane no la tiene, el arranque falla y dice cuál de las dos mitades no funcionó — porque una configuración rechazada es indistinguible de una que está funcionando cuando se mira solo el archivo.

```
show cgnat logging       estado de la exportación
show cgnat blocks        bloques actualmente asignados (y cuántos están retenidos)
```

Los bloques en uso ahora; los registros ya exportados están en el colector.

### Ver los registros en vivo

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

Cada línea es un evento de bloque: `ALLOC` (el suscriptor recibió el bloque), `RELEASE` (lo devolvió), `EXHAUSTED` (lo pidió y no había bloque libre; uno por suscriptor cada 10 segundos, no uno por paquete rechazado), con la IP del suscriptor, la IP pública, el rango de puertos y el pool por su nombre. La hora es la misma que va en el registro. Cuando el equipo conoce la identidad del suscriptor (login PPPoE o DHCP), aparece justo debajo.

Las líneas `--` salen cada 10 segundos, solo cuando algo cambió, y dicen por transporte cuánto se envió, cuánto está esperando y cuánto se perdió. La pantalla no sabe si **un** registro específico llegó al colector — la exportación cuenta por transporte, no por registro — y lo dice en el encabezado.

Filtros, que pueden combinarse:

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

## Un bloque retenido por reenvío de puertos también es un evento

Un [Reenvío de puertos (port forward)](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) en un pool BPA retiene el bloque del suscriptor mientras exista el forward. Retener genera una **asignación** y soltar genera una **liberación**, como cualquier otro bloque: en modo BPA el log es el único registro de quién tuvo un bloque, y un bloque retenido sin registro es un mapeo que nadie puede atribuir después.

Un segundo forward dentro de un bloque que ya está retenido **no** genera otro registro — el evento es del bloque, no del forward. Dos asignaciones del mismo bloque sin una liberación entre ellas es exactamente el hueco que hace que una consulta futura responda mal.

## Por qué existe TCP

Con UDP, la pregunta *"¿el colector lo recibió?"* no tiene respuesta — y la pregunta que realmente importa es **"¿qué pasa cuando el colector se cae?"**. Con UDP, la respuesta es silencio: los registros de retención legal desaparecen sin que nada lo indique.

Es exactamente ese el caso que verifica el producto: tirar el colector y verificar qué pasa con los registros.

# Ponerle nombre al suscriptor en el registro

Una orden judicial nombra a una persona. El registro nombra una dirección privada en un instante. Unir las dos cosas exigía un segundo sistema y un paso manual, hecho bajo presión por quien está de guardia — que es exactamente la condición en que se envía la respuesta equivocada.

El equipo pasa a llevar la identidad en el propio registro:

```
nat
 cgnat
  identity file /etc/prisma-routing/subscribers.map
  identity none
  exit
 exit
```

El archivo es un suscriptor por línea, escrito por su sistema de aprovisionamiento:

```
# los comentarios y las líneas en blanco se ignoran
100.64.0.5   joao.silva@isp
100.64.0.6   pppoe-4471
```

**O directamente del archivo de leases de su DHCP**, si usted ejecuta IPoE y ya tiene la respuesta:

```
nat
 cgnat
  identity dhcp-leases /var/lib/dhcp/dhcpd.leases
  exit
 exit
```

La gramática es la del ISC dhcpd. La identidad es el `client-hostname` cuando el lease tiene uno, y la dirección `hardware ethernet` cuando no lo tiene — lo primero es lo que reconoce soporte, lo segundo es lo que siempre existe. Un lease sin ninguno de los dos no se convierte en entrada, y esa dirección queda `unknown` en lugar de recibir algo inventado.

**Solo cuenta el lease** `**active**`**.** El archivo guarda todo lease que el servidor escribió alguna vez, y uno `free` todavía lleva el nombre del último cliente — nombrar a un suscriptor a partir de uno de esos es dar la respuesta equivocada a una orden judicial con apariencia de correcta. Una dirección renovada aparece varias veces y **gana la última**, que es lo contrario de la regla del mapa estático; por eso son dos comandos y no uno que adivine por el comienzo del archivo.

**El archivo se lee entero o se rechaza entero.** Una línea que no es comentario ni `<dirección> <identidad>` se rechaza indicando qué línea, y la tabla vigente no cambia — un aprovisionamiento que escribió una línea torcida puede haber escrito otra, y una tabla a la que le falta un suscriptor en silencio es justamente la falla que esto existe para evitar. Una dirección repetida también se rechaza: dos identidades para una dirección son dos respuestas a la pregunta que hace el juez, y elegir una sería el equipo decidiendo a qué suscriptor nombrar. Un nombre de más de 31 caracteres se lleva en parte, y el `show cgnat identity` cuenta cuántos se cortaron: el suscriptor existe, y un nombre parcial es mejor que ningún registro.

**O del accounting que su BNG ya envía**, si la autenticación es PPPoE y la respuesta ya existe en un RADIUS:

```
nat
 cgnat
  identity radius secret <secreto compartido> [port <n>]
  identity radius disable
  exit
 exit
```

Sin `port`, el equipo escucha en el 1813, el puerto de accounting de RADIUS. `identity radius disable` cierra el listener.

Aquí el equipo no es el servidor RADIUS: no autentica a nadie y no responde Access-Request. Es un segundo destino del accounting, del que lee una sola cosa — qué suscriptor está en qué dirección. Un `Start` o un `Interim` que trae dirección y nombre dice quién está ahí, un `Stop` quita el nombre, y un `Interim` sin dirección no cambia nada, porque adivinar de qué dirección hablaba es exactamente como un suscriptor termina nombrado en el registro de otro.

**El secreto es obligatorio y se verifica en todo paquete**, y el paquete que no coincide se descarta sin respuesta. Sin esa verificación, cualquiera que alcance el puerto nombraría a cualquier suscriptor en cualquier dirección, y el log de compliance pasaría a aceptar dictado. Los dos rechazos se cuentan por separado — un autenticador malo es el equipo de otro (o el secreto de este equivocado), un paquete malformado es el cliente roto de alguien:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
radius accounting: listening on port 1813
  packets    2 received, 1 applied, 1 answered
  refused    1 bad authenticator, 0 malformed
```

**El secreto no vuelve en ninguna pantalla.** El `show configuration` imprime `secret <set, not shown>`, y el archivo guardado guarda el valor real — el equipo necesita levantar su propio listener después de un reinicio. Es el mismo tratamiento que ya tiene la community SNMP.

**La identidad se toma en el instante de la asignación**, no en el momento en que sale el registro. Entre una cosa y otra el lease puede haber cambiado de dueño, y un registro que nombra a quien tiene la dirección después es un registro bien formado, guardado, y equivocado.

**Y la liberación repite el nombre que dijo la asignación.** El bloque guarda el nombre con que fue anunciado, y el registro de liberación lee ese nombre de vuelta, aunque la tabla haya cambiado en el medio - un lease que cambió de dueño, un `Stop` del RADIUS, un mapa reescrito. Así cualquiera de los dos registros responde por sí solo a una orden judicial, y lo que dice sobre el mes pasado es lo que era verdad el mes pasado. Cuando no hay nombre guardado - un suscriptor que la tabla nunca tuvo -, la liberación consulta la tabla vigente en ese instante.

**Una dirección que el equipo no conoce se convierte en** `**unknown**`**, y el registro sale así de todos modos.** Un registro faltante es peor que un registro incompleto, y el colector necesita distinguir "el equipo no sabe" de "el equipo no lo dijo".

**Es un dato personal, y nada imprime una entrada.** El `show cgnat identity` dice cuántas entradas existen y cuándo se leyó el archivo - y, en un equipo sin tabla, que todo registro va a decir `unknown`:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
```

Ninguna otra pantalla de este equipo lleva identidad. Su presencia en el log es la razón por la que el log está protegido.

**En los dos transportes que la llevan:** en syslog va como `subscriberId` dentro del dato estructurado; en IPFIX sobre TCP va como elemento **371** `**userName**`. El id del template del registro de bloque pasó de 256 a 258 por eso — IPFIX no permite que un id signifique dos conjuntos de campos, y un colector con el 256 en caché leería los primeros bytes de la identidad como id de pool. Si su colector guarda templates, simplemente va a esperar el nuevo, que el equipo reenvía cada minuto.

El exportador **UDP** no cambió: sigue con los siete campos de la RFC 8158 y sin identidad.

**Suscriptor solo IPv6, de un** [**pool NAT64**](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS)**:** quien lo nombra es el `Delegated-IPv6-Prefix` (atributo 123 de la RFC 4818), el prefijo que delegó el BNG. El registro lleva el nombre de la delegación que **cubre** el prefijo del suscriptor: un /56 delegado a cada cliente de un pool cortado en /56, o un /48 que cubre todos los /56 de una empresa. Una delegación más larga que el suscriptor — un /60 dentro de un /56 — cubre solo parte de él, y el registro dice `unknown`. Una delegación nueva sustituye a cualquier otra con la que se superponga: el prefijo delegado ahora es de ese cliente, y la entrada antigua es un `Stop` que no llegó.

**Cuando el propio equipo es el BNG** (PPPoE), quién tenía cada dirección interna lo registra él mismo: el historial de sesiones, `show pppoe history`, escrito al inicio y al fin de cada sesión, responda o no el RADIUS, encadenado por hashes como el trail de configuración y guardado en el mismo volumen de log. La dirección interna y el instante de un registro de bloque llevan al suscriptor con `show pppoe history address <dirección> at <hora>`; vea *Configuración de PPPoE*.

**El accounting se lee cada segundo, con o sin exportación activada.** Antes solo se leía después de que salía el primer template IPFIX — hasta un intervalo de template después del `logging enable` —, y todo bloque asignado en ese lapso salía `unknown` aunque el BNG ya hubiera dicho quién era.

# Cuando su colector solo habla syslog

La mayoría de los colectores de ISP leen syslog y nada más. Los mismos eventos salen como líneas **RFC 5424**, sin cambiar lo que se registra: un registro por asignación y por liberación, nunca por flujo.

```
nat
 cgnat
  logging syslog 10.0.0.9 enterprise 44444
  exit
 exit
```

Una línea de asignación llega así:

```
<134>1 2026-09-18T02:40:59.123Z cgnat-sp-01 prisma-cgnat - BLOCK-ALLOC
[cgnat@44444 natEvent="16" subscriber="100.64.0.5" public="200.150.0.16"
portStart="1024" portEnd="1027" pool="0" subscriberId="joao.silva@isp"]
100.64.0.5 -> 200.150.0.16 ports 1024-1027 pool 0
```

(partida aquí en tres líneas para que quepa en la página; llega como una sola línea.)

El campo que viene después de `prisma-cgnat -` dice qué es la línea, y es por él que se filtra:

| Nombre | Evento |
|--------|--------|
| `BLOCK-ALLOC` | bloque asignado (`natEvent` 16) |
| `BLOCK-RELEASE` | bloque liberado (`natEvent` 17); la frase al final dice `released` en lugar de la flecha |
| `PORTS-EXHAUSTED` | puertos agotados (`natEvent` 12) |
| `BOOT-MARKER` | el marcador de reinicio, con el instante en que comenzó esta encarnación del dataplane |

`subscriberId` viene siempre: con el nombre de la tabla de identidad, o `unknown` cuando el equipo no sabe quién estaba en la dirección.

**La hora es la misma del registro IPFIX, con la misma precisión de milisegundo, en UTC.** Eso es lo que permite poner los dos lado a lado: un log cuyo reloj no puede compararse con el otro no corrobora nada — y corroborar es la razón de que exista un segundo transporte.

**El número de empresa es suyo, y no tiene valor por defecto.** La RFC 5424 reserva un nombre de dato estructurado sin sufijo `@empresa` para nombres registrados en la IANA, y este producto no tiene uno. Inventar uno pondría, en el log de todo operador, un nombre que mañana significa otra cosa para quien lo registre. Entonces el equipo **rechaza** el comando sin `enterprise <n>` — en el prompt, donde se puede resolver, y no en un año de líneas que el colector interpretó mal.

El transporte es TCP, con encuadre por conteo de octetos (RFC 6587): el tamaño y un espacio antes de cada línea. El puerto por defecto es 601. Vale lo mismo que para el IPFIX sobre TCP — si el colector se cae, los bytes van a un archivo de spill en el propio equipo y vuelven al reconectar, en orden. Cada transporte tiene su propio archivo.

Los dos pueden estar activos al mismo tiempo: el colector del proveedor leyendo syslog y otro leyendo IPFIX. `logging syslog disable` desactiva solo el syslog.

| Usted escribió | El equipo dice |
|----------------|----------------|
| `logging syslog 10.0.0.9` | `an enterprise number is required`, con el porqué |
| `... enterprise 9 sideways 2` | `not an option of this statement`, listando las que sí lo son |
| `... enterprise 9 port 70000` | `port is 0-65535` |
| `... enterprise 9 facility 24` | `facility is 0-23` |

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la página que reúne este tema
