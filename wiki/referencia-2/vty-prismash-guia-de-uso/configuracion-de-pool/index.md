# Configuración de pool

Cada campo que acepta un pool de CGNAT, con el argumento, el rango, el valor predeterminado y si el cambio tira sesiones. Para quien está creando un pool o modificando uno que transporta suscriptores.

Se entra en `nat`, después en `cgnat`, y allí `pool <nombre>`; el nombre tiene hasta 63 caracteres. El prompt pasa a ser `prisma# [edit nat / cgnat / pool residencial] `: nombra el pool y los niveles en los que está. `exit` vuelve a `cgnat`; `top` va directo al nivel superior. La página [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) explica los niveles. `commit` funciona desde dentro del pool, y después de él usted sigue en el pool.

Modificar un pool exige la capacidad de CGNAT: una cuenta `cgnat-operator` o de administrador.


:::info
¿Busca **cómo hacer una tarea** (abrir un puerto, limitar un host, ampliar el pool)? Empiece por las **Recetas del día a día**. Esta página es la referencia campo por campo.

:::

# La división que importa antes que nada

Algunos campos **reconstruyen el pool**, y todas sus sesiones mueren en el instante de la aplicación. Otros se aplican **sin reconstruir**, en un pool que está transportando tráfico.

| Reconstruyen el pool: tiran todas las sesiones | Aplicados sin reconstruir: sin impacto en las sesiones |
|------------------------------------------------|--------------------------------------------------------|
| `inside`                                       | `timeout ...`                                          |
| `outside`                                      | `max-blocks`                                           |
| `reserve`                                      | `block-stride`                                         |
| `block-size`                                   | `bypass ...`                                           |
| `ports`                                        | `utilisation-alarm`                                    |
| `policy`                                       | `max-sessions`                                         |
| `mode`                                         | `max-session-rate`                                     |
| `vrf`                                          | `tcp-mss`                                              |
| `outside-vrf`                                  | `filter`                                               |
|                                                | `alg ...`                                              |
|                                                | `forward ...`                                          |
|                                                | `initial-allocation`                                   |

```mermaid
flowchart TD
    C{"¿Qué campo va a cambiar?"}
    C -->|"inside · outside · block-size<br/>ports · policy · mode<br/>vrf · outside-vrf · reserve"| R["Cambia el MAPEO<br/>→ pool reconstruido<br/>→ TODAS las sesiones se caen<br/>→ exige commit remap"]
    C -->|"timeouts · max-* · bypass · alg<br/>forward · tcp-mss · filter<br/>block-stride · initial-allocation<br/>utilisation-alarm"| I["Aplicado SIN RECONSTRUIR<br/>→ el pool sigue transportando tráfico<br/>→ nadie se cae"]
```

La regla detrás: los de la izquierda cambian el **mapeo**, es decir, qué dirección pública y qué bloque de puertos recibe cada suscriptor. Si cambió el mapeo, toda sesión existente pasó a ser inválida.

Equivocarse en esta clasificación es malo en los dos sentidos: un campo de mapeo tratado como sin reconstrucción nunca llega al dataplane; un campo sin reconstrucción tratado como de mapeo **desconecta a toda la base de suscriptores para desactivar un ALG**.


:::warning
**Cuidado con** `**inside**` **y** `**outside**`**.** Cambiar cualquiera de los dos reconstruye el pool y termina todas sus sesiones, en ambos modos. En un pool `mode deterministic` el costo es mayor: el mapeo es **aritmético, no una tabla** (la dirección pública y el bloque de puertos de un suscriptor se *calculan* a partir de la definición del pool), así que **cambiar la definición cambia la función**. Agregar un prefijo público mueve a **todos** los suscriptores en ese instante. Nada se corrompe, las respuestas pasadas siguen pudiendo resolverse con la configuración que estaba vigente, pero todos los clientes se caen de una vez y la máquina no reporta nada anormal, porque no pasó nada anormal. Por eso el `commit` **rechaza** un cambio que remapea suscriptores hasta que se pida por su nombre, con `commit remap`.

:::

# Campos de mapeo

| Comando | Argumento | Qué define |
|---------|-----------|------------|
| `prefix-inside <prefijo>` | `<A.B.C.D/M\|X:X::X:X/M>` | prefijo interno (los suscriptores); se puede repetir. Obligatorio: el `commit` rechaza un pool sin `prefix-inside` o sin `prefix-outside` (o la `prefix-list-inside`/`prefix-list-outside` de ese lado, más abajo). IPv6 convierte el pool en un pool NAT64 (vea más abajo) |
| `prefix-outside <prefijo>` | `<A.B.C.D/M>` | prefijo público; se puede repetir |
| `subscriber-length <n>` | `<32-128>` | solo NAT64: la longitud del prefijo IPv6 de **un** suscriptor, el prefijo delegado, por ejemplo `56` |
| `nat64-prefix <prefijo>` | `<X:X::X:X/M>` | solo NAT64: dónde están los destinos IPv4 (RFC 6052); si no está, vale `64:ff9b::/96` |
| `block-size <n>` | `<64-32768>` | puertos por bloque, potencia de dos; predeterminado `512`. Un número que no es potencia de dos se rechaza indicando las dos potencias más cercanas |
| `ports <min> <max>` | `<1-65535> <1-65535>` | rango de puertos utilizable; si no está, vale el rango del propio equipo |
| `policy interleaved` |           | vecinos en direcciones públicas distintas; es el valor predeterminado |
| `policy blocked` |           | vecinos en la misma dirección pública |
| `mode deterministic` |           | por fórmula, sin log de asignación: al suscriptor se lo encuentra mediante la configuración vigente. Es el valor predeterminado. Solo se registra el bloque entregado de la reserva |
| `mode bpa` |           | BPA: bloques asignados bajo demanda, cada asignación registrada. En este modo el registro es la única prueba de quién usó un puerto: configure la exportación (`logging` en `cgnat`). El `commit` no advierte cuando falta; quien dice si el equipo exporta es el `show cgnat logging` |
| `vrf <n>` | `<0-4294967295>` | la VRF cuyos suscriptores atiende este pool; si no está = todas |
| `outside-vrf <n>` | `<0-4294967295>` | la VRF por donde sale el tráfico traducido; si no está = lo deja donde estaba |
| `reserve <n>` | `<0-65535>` | bloques de **cada** dirección pública guardados fuera de la fórmula, para dárselos a quien llene el suyo; `0` = ninguno |

Hasta la 0.148.2 estas dos instrucciones se llamaban `inside` y `outside`. Los nombres antiguos se siguen leyendo (de una configuración guardada, de una revisión de rollback o escritos), pero el equipo solo escribe los nuevos, y `?` solo ofrece los nuevos. El rol de una interfaz en el CGNAT (`interface <nombre> inside|outside`) no cambió.

**Los prefijos.** `prefix-outside` y `bypass` son IPv4; `prefix-inside` es IPv4 o, en un pool NAT64, IPv6, nunca los dos en el mismo pool. Un prefijo con bits de host (`100.64.0.1/10`) se rechaza indicando qué red nombra (`100.64.0.0/10`), y un `/0` se rechaza: todas las direcciones no son ni pool ni bypass.

`**policy interleaved**` **vs** `**blocked**`: `interleaved` distribuye vecinos en direcciones públicas distintas, lo que diluye el impacto de un bloqueo de reputación en una IP. `blocked` mantiene a los vecinos en la misma dirección pública.

El resto de la configuración de pool tiene página propia:

| Página | Qué trae |
|--------|----------|
| [Pool: prefix-list, rango de puertos y reserva](/s/wiki/doc/pool-prefix-list-rango-de-puertos-y-reserva-T7rbw88II7) | prefix-list, rango de puertos, reserva y bloques extra |
| [Pool: quitar un ajuste y el ejemplo completo](/s/wiki/doc/pool-quitar-un-ajuste-y-el-ejemplo-completo-Y5U94za08d) | `no` en cada campo y un pool completo |

# Timeouts del pool

`timeout <tipo> <segundos>`, de `1` a `4294967295`. Si no está, hereda el global. Cero no es un timeout: es el valor que el equipo lee como "no toque este", y por eso se rechaza en el momento en que usted lo escribe, y no se ignora en silencio.

| Tipo | Qué expira |
|------|------------|
| `udp` | sesiones UDP |
| `icmp` | sesiones ICMP |
| `tcp-syn` | TCP semiabierto |
| `tcp-transitory` | TCP en transición |
| `tcp-established` | TCP establecido |
| `gre` | el mapeo GRE de una llamada PPTP |
| `port-holddown` | cuánto tiempo espera un puerto liberado antes de ser reutilizado |
| `alg-expect` | cuánto tiempo espera un puerto de medios anunciado |

`port-holddown` no es un detalle: reutilizar un puerto de inmediato hace que el registro de quien lo usaba se superponga con el del próximo dueño.

# Límites por suscriptor

| Comando | Argumento | Qué limita |
|---------|-----------|------------|
| `max-blocks <n>` | `<1-255>` | cuántos bloques puede retener un suscriptor |
| `initial-allocation <puertos>` | un número entero de bloques | cuántos puertos recibe de una vez un suscriptor nuevo de un pool dinámico |
| `block-stride <n>` | `<0-65535>` | distancia entre los bloques de un mismo suscriptor; `0` deja que elija el pool |
| `max-sessions <n>` | `<0-4294967295>` | máximo de sesiones simultáneas por suscriptor; `0` = ilimitado |
| `max-session-rate <n>` | `<0-4294967295>` | máximo de sesiones nuevas por segundo, por suscriptor; `0` = ilimitado |
| `utilisation-alarm <pct>` | `<1-100>` | registra en el log una vez cuando el bloque de un suscriptor alcanza ese porcentaje |

`max-sessions` y `max-session-rate` son la defensa contra una máquina infectada que consume el pool completo. `utilisation-alarm` advierte **antes** del agotamiento, no después.

# Bypass: lo que no se traduce

| Comando | Argumento | Efecto |
|---------|-----------|--------|
| `bypass source <prefijo>` | `<A.B.C.D/M>` | origen que necesita mantener su propia dirección |
| `bypass destination <prefijo>` | `<A.B.C.D/M>` | destino que necesita ver el origen real |

El tráfico en bypass sale **sin traducción y sin asignar nada**.

# Reenvío de puertos

```
forward tcp <puerto-público> to <ip-privada> <puerto-privado>
forward udp <puerto-público> to <ip-privada> <puerto-privado>
```

Fija un puerto de entrada en un suscriptor. **La dirección pública es la del propio suscriptor**, no una IP suelta del pool.

# Comportamiento NAT

| Comando | Efecto |
|---------|--------|
| `filter endpoint-independent` | cualquiera alcanza un mapeo abierto (*full cone*): **predeterminado** |
| `filter address-dependent` | solo el remoto al que contactó el suscriptor (*restricted cone*) |

Corresponde al REQ-8 de la RFC 4787.

# MSS clamping

```
tcp-mss <536-9000>
tcp-mss auto
```

Rebaja el MSS de los handshakes para que los segmentos quepan en el camino. `auto` deriva el valor de las MTU de las interfaces con `cgnat inside` o `cgnat outside` (la menor de ellas menos 40: con las interfaces en el valor predeterminado del equipo, 1500, da 1460); mientras ninguna interfaz esté en el CGNAT, no tiene de dónde derivarlo y no rebaja nada. Por debajo de 536 (el MSS que acepta todo host IPv4) el valor no sirve para nada, y por encima de 9000 no describe ningún camino: los dos se rechazan. `no tcp-mss` lo desactiva.

Conviene notar el modo de falla que esto corrige: sin clamp, el par descarta el segmento y la conexión se traba, en silencio, con un contador afirmando que todo se aplicó.

# ALG

```
alg ftp  <on|off>
alg rtsp <on|off>
alg pptp <on|off>
alg esp  <on|off>
alg sip  <on|off>
```

| ALG | Qué reescribe |
|-----|---------------|
| `ftp` | PORT/EPRT y las respuestas 227/229 |
| `rtsp` | el `client_port` del encabezado Transport |
| `pptp` | el canal de control y el canal de datos GRE |
| `esp` | nada del payload: ata el túnel IPsec al gateway remoto |
| `sip` | `Via`, `Contact` y el SDP de SIP sobre UDP, y abre el par RTP/RTCP |

Son los protocolos que llevan una dirección dentro del payload o, en el caso de `esp`, que no tienen ningún puerto que pueda usar el CGNAT. Sin el ALG correspondiente, anuncian la dirección privada al otro lado y la conexión de datos nunca se establece.

Los cinco vienen **activados**. `alg <nombre> off` es la excepción escrita en el pool, y `no alg <nombre>` devuelve el ALG al valor predeterminado del equipo en lugar de fijarlo en un valor.

# Vea también

* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): estos campos aplicados a tareas reales
* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl): por qué algunos campos tiran sesiones
* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS): el pool NAT64 puesto en servicio: rutas, PREF64, DNS64, registros y el par
