# PPPoE: quién tenía esta dirección (historial de sesiones)

Esta página responde la pregunta de una orden judicial o de un reporte de abuso: **qué suscriptor** usaba una dirección en un instante del pasado. Es para quien atiende esas solicitudes o investiga un incidente.


:::info
**En pocas palabras:** el registro del CGNAT indica qué dirección interna estaba detrás de una IP pública y un puerto. El historial de sesiones PPPoE indica qué suscriptor tenía esa dirección interna a esa hora. Los dos juntos completan la respuesta.

:::

# Por qué existe un historial

Con PPPoE, la dirección interna del suscriptor se entrega en el momento de la marcación, por orden de llegada. Mañana la misma dirección puede ser de otra persona. Por eso el equipo guarda su propio historial de sesiones:

* lo escribe el plano de control al inicio y al final de cada sesión, responda o no algún servidor RADIUS;
* está en `/var/log/prisma-routing/pppoe-sessions.log`, junto al trail de configuración;
* solo crece, y cada línea va al disco antes de que la sesión continúe;
* cada línea lleva un **hash encadenado** a la anterior: una huella digital que depende de la línea previa, de modo que editar cualquier línea rompe la cadena desde allí en adelante;
* en una sesión con IPv6, la línea de inicio trae el prefijo de la WAN, y el prefijo delegado entra en una línea propia en el momento en que se delega, repetida al final de la sesión.

# Un ejemplo

```
prisma> show pppoe history address 100.64.0.11 at 2026-10-13T02:51:00Z
maria.souza held 100.64.0.11
  from 2026-10-13T02:49:02.789Z  to still held
  session 7f3a0c1e00000005  mac 02:aa:00:00:00:05  on enp2s0.100
```

A las 02:51 UTC la dirección `100.64.0.11` era de `maria.souza`, en una sesión que empezó a las 02:49 y sigue activa, por la `enp2s0.100`.

# Los comandos

| Comando | Qué muestra |
|---------|-------------|
| `show pppoe history address <A.B.C.D> at <hora>` | La sesión que tenía esa dirección interna en ese instante: el usuario, desde cuándo hasta cuándo, el id de la sesión, la MAC y la interfaz de acceso. |
| `show pppoe history address <endereço IPv6> at <hora>` | La sesión cuyo prefijo de WAN contiene esa dirección, o cuyo prefijo delegado la contenía en ese instante. El delegado cuenta a partir del momento en que se delegó, no del inicio de la sesión. |
| `show pppoe history user <nome>` | Las sesiones de un usuario. |
| `show pppoe history session <id>` | Una sesión, por su id. |
| `show pppoe history since <hora>` | Las sesiones que estuvieron activas desde esa hora en adelante. |
| `show pppoe history last <n>` | Solo las últimas `n` sesiones. También después de un filtro (`user`, `address`, `since`). |
| `show pppoe history verify` | Verifica la cadena de hashes e indica la primera línea que no coincide. |
| `show cgnat translation <público> <porta> at <hora>` | En un pool determinístico, las dos etapas a la vez: la dirección interna por la fórmula y la sesión que la tenía en ese instante. |

**Cómo escribir la hora.** Es la misma del `show log`: una hora ISO con `Z` (la del log de bloques, copiada tal cual), sin zona horaria (la del equipo), o `30m`, `2d` hacia atrás. Las horas que muestra el historial son siempre UTC, como las del log de bloques.

# En un pool dinámico

En un pool **dinámico**, el bloque de puertos pertenece a quien lo tiene ahora: el `show cgnat translation` responde solo por el ahora y rechaza el `at`. Para un instante pasado, hágalo en dos pasos:


1. En el log de bloques, busque la línea `BLOCK-ALLOC` cuyo rango contiene el puerto. Le da la dirección interna y la hora.
2. Ejecute `show pppoe history address <endereço> at <hora>`. Le da el suscriptor.

# Líneas que no se escribieron

El `show pppoe summary` tiene la línea `session trail`: cuántas líneas se escribieron y, en mayúsculas, cuántas **no** se pudieron escribir (volumen lleno, por ejemplo). Cada una es una sesión por la que el equipo no puede responder.

# Probar que el historial es el original


:::warning
Una cadena que coincide prueba que el archivo no fue editado, **no que es el mismo archivo**. Por eso el equipo envía la cabeza de la cadena (el número `seq` y el `sha256` de la última línea) fuera de él. Sin un colector de syslog configurado, esa copia no sale del equipo.

:::

El equipo graba un evento `trail` con el `seq` y el `sha256`:

* cada hora, mientras el historial crece;
* cuando arranca el vigía de eventos;
* con la última línea de cada mes, cuando se rota el archivo.

El registro de eventos va a los colectores de syslog configurados en `system` > `logging` y al `WatchEvents` de la API.

Para verificar:


1. Ejecute `show pppoe history verify` y anote el `head seq` y el `sha256`.
2. Compárelos con el último evento `trail` que recibió el colector. `show log kind trail` muestra la copia del propio equipo.

**Retención.** El equipo nunca borra el historial. Una vez al mes el archivo pasa a ser `pppoe-sessions.log.<AAAA-MM>`, y los meses que exceden el plazo de retención pueden ser archivados o eliminados por usted.

# Ver también

* [PPPoE: sesiones, historial y registro](/s/wiki-es/doc/pppoe-sesiones-historial-y-registro-GbLU5TFIXq) — la página que reúne este tema
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — el log de bloques y la fórmula del determinístico
