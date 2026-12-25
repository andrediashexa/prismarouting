# Los demás comandos show

Los comandos `show` que no tienen página propia, agrupados por tema. Esta página forma parte de [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX).

## `show` — el resto

| Comando | Muestra |
|---------|---------|
| `show configuration` | la configuración candidata; en el modo operacional, donde no hay candidata, la vigente |
| `show configuration compare` | diferencias de la candidata contra la configuración vigente, o `no differences` |
| `show configuration pending` | lo que el archivo guardado tiene para una placa que el equipo no tenía en el arranque, y que quedó esperándola (vea *commit, rollback y save*) |
| `show running-config` (o `show run`) | la configuración en efecto, CGNAT y enrutamiento |
| `show this` | la configuración del nivel en el que usted está (arriba) |
| `show rollback` | revisiones commiteadas disponibles, con fecha y comentario |
| `show interface [<nombre>]` (o `show interfaces`) | las interfaces del dataplane; con el nombre, una interfaz en detalle, con los contadores |
| `show interface terse`, `description`, `utilization` | las tres lecturas de interfaz descritas arriba |
| `show interface transceiver`, `show interface <nombre> transceiver` | el módulo de cada puerto: identidad, temperatura, tensión, bias, potencias de TX y RX y los límites del módulo (arriba) |
| `show hardware` | las placas de red físicas del equipo, con dirección PCI, driver, enlace y **cuál de ellas lleva la ruta por defecto** |
| `show lacp` | los bundles LACP: cada miembro y si está en el bundle |
| `show tunnel [<túnel>]` | los túneles: tipo, extremos, tablas, MTU, MSS, y si cifran - GRE e IPIP aparecen como `NOT ENCRYPTED` |
| `show system cpu` | qué núcleos hacen qué: lo configurado y lo vigente |
| `show system cpu cores` | cada CPU lógica, una por línea: socket, núcleo, nodo NUMA, hermanos de HT, el plano al que sirve en este arranque (plano de control, hilo principal, worker N o ninguno) y cuán ocupada está, con el steal aparte, medido en un segundo. Una CPU donde un hilo del VPP hace polling marca `polling` — aparece cerca del 100% ocupada sin importar lo que reenvíe — y, en un worker, el busy del propio VPP al lado, que es la carga real |
| `show system memory` | la RAM por rol: lo configurado y lo vigente |
| `show system hardware` | los ajustes de las placas: los módulos SFP+ que `ixgbe` no lista y el anillo de recepción y de transmisión, con lo que acepta la placa instalada; lo configurado, que vale a partir del próximo arranque, y lo que tiene este arranque |
| `show system management` | en qué VRF está la gestión del equipo: lo configurado y lo que el host tiene vigente — las reglas, los servicios que atienden en esa VRF y las interfaces en ella; el paso a paso está en [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) |
| `show traffic by-set` | el tráfico contado por conjunto de prefijos que el cliente de la API definió (por ejemplo, un contenido): bytes de descarga y de subida de cada conjunto y su parte del total, y lo que no está en ningún conjunto (`other`), para que las partes sumen 100%. Gana el prefijo más largo. Cuenta en las interfaces donde corre el CGNAT, antes de que cambie una dirección |
| `show system tuning advice [seconds <1-60>] [host-topology]` | el ajuste de este equipo juzgado por lo que tiene y mide en una ventana de algunos segundos (5 por defecto): cada hallazgo con la medida, el límite y el porqué, y qué cambiar, en el equipo y — en una máquina virtual — en el host. No cambia nada |
| `show system logging` | adónde va el registro de eventos del equipo: cada destino syslog configurado en `system` > `logging` y si el vigilante está logrando entregar (`sending`, `not reached: <motivo>`), con cuántos eventos ya envió |
| `show system uptime` | desde cuándo están arriba el equipo, el dataplane (VPP) y el enrutamiento (FRR), el motivo del último arranque cuando se registró (`system reboot by <cuenta>`; si no, `not recorded`) y cuándo se instaló la versión. Un dataplane más nuevo que el equipo aparece como `restarted after the boot`, y desde la 0.151.14 la línea `started by:` dice **por qué**, como lo registró el equipo: el arranque, un `system dataplane restart`, una actualización, o `nothing recorded: unexpected` cuando nada en el equipo lo pidió |
| `show version` | versiones de Prisma Routing, del VPP y del FRR, **qué build es el dataplane cargado**, **qué daemons de enrutamiento se están ejecutando** y una línea `uptime` con el tiempo del equipo y del dataplane |
| `show route [verbose] [<prefijo>]` | la tabla que reenvía (arriba) |
| `show bgp summary` | una línea por sesión BGP, con lo que llegó a la tabla que reenvía |
| `show bgp neighbor <vecino>` | una sesión en detalle; con `received-routes`, lo que envió el vecino antes de la política de entrada |
| `show bgp ...` | el resto del BGP (pasado al FRR) |
| `show ospf neighbor`, `show ospf interface` | las adyacencias OSPF y lo que cree cada interfaz (arriba); `show ip ospf ...` llega al mismo lugar |
| `show isis adjacency`, `show isis interface` | lo mismo para IS-IS |
| `show bfd peers` | cada sesión BFD en dos líneas: dónde corre, el estado, desde hace cuánto, el intervalo, el tiempo de detección, el diagnóstico y cuántas veces cayó |
| `show bfd peer <dirección>` | las sesiones con ese vecino en detalle: los timers de los dos lados, el eco, los paquetes y los conteos de subidas y caídas |
| `show policy [<política> \| route <prefijo> [vrf <nombre>]]` | las políticas de enrutamiento, los terms de cada una y dónde están aplicadas; con el nombre, la política completa y cuántas rutas hizo match cada term en cada lugar donde está aplicada; con `route`, qué política decidió una ruta en cada lugar por donde pasó |
| `show nat64 pool`, `show nat64 subscriber <dirección-IPv6>`, `show nat64 translation <dirección-pública> <puerto>` | las preguntas de `show cgnat`, solo para NAT64 (arriba) |
| `show pppoe sessions` | una línea por sesión PPPoE: id, usuario, dirección, límite de ancho de banda, desde hace cuánto |
| `show pppoe session <id>` | una sesión completa: MAC, tráfico, límite y los contadores de los policers |
| `show pppoe summary` | el plano de control PPPoE, los conteos de sesiones, el trail de sesiones y el estado de cada servidor RADIUS |
| `show pppoe history [user <nombre>] [address <dirección>] [session <id>] [at <tiempo> \| since <tiempo>] [last <n>]` | el trail de sesiones: quién tuvo qué dirección interna, desde cuándo hasta cuándo; `show pppoe history verify` verifica su encadenamiento de hashes |
| `show aaa radius dictionary` | el diccionario RADIUS de Prisma Routing (vendor 67033), para instalar en el servidor RADIUS |
| `show snmp mib` | la PRISMA-ROUTING-MIB, con el número de empresa que sirve este equipo, para cargar en el NMS |
| `show snmp zabbix-template` | el template de Zabbix 7.0 para este equipo, con el número de empresa completado, para importar |
| `show ip ...` | información de IP (pasado al FRR) |
| `show ip interface` | las interfaces como las ve el FRR |
| `show log [last <n>] [since <tiempo>] [severity <nivel>] [source <origen>] [kind <tipo>]` | **lo que pasó en el equipo**, lo más nuevo al final: commits, rollbacks, `commit confirmed` vencido, actualización, reinicio del equipo y del dataplane pedidos (por quién y desde dónde), cada arranque del dataplane y del enrutamiento con la causa, y lo que el equipo ve pasar — enlaces, módulos, sesiones BGP y BFD, pool agotado, colector de log, logins. Vea abajo |
| `show logging` | la configuración de log de cada daemon de enrutamiento, como la informa el FRR — no lo que pasó; eso es `show log` |

Lo que no responde el propio equipo se pasa al `vtysh` del FRR, así que la sintaxis completa del FRR vale después de la primera palabra.

### `show traffic by-set`

Muestra **cuánto del tráfico es de cada contenido**. El cliente de la API define los conjuntos (`SetPrefixSets`): cada uno tiene un nombre y sus prefijos IPv4 e IPv6, y por cada paquete que cruza las interfaces donde corre el CGNAT la caja cuenta en qué conjunto está la dirección **del otro extremo** - el origen para lo que llega (descarga), el destino para lo que sale (subida) - y suma los bytes. Cuando dos conjuntos se solapan gana el prefijo más largo; el tráfico que no está en ningún conjunto aparece como `other`, de modo que las partes suman 100%. La caja **guarda el último envío aceptado** y lo recarga sola después de un reinicio del dataplane o de la máquina, con un evento (`prefix sets restored ...`); un `SetPrefixSets` vacío apaga el conteo y borra lo guardado.

```
prisma> show traffic by-set
traffic by set (CGNAT interfaces, counted before translation)
  set                      prefixes        down   share          up   share
  YouTube                      3200      3.0 TB   71.4%      1.0 GB    8.7%
  Netflix                      2100      1.0 TB   23.8%    500.0 MB    4.3%
  other                                200.0 GB    4.8%     10.0 GB   87.0%
  down = the packet's source is in the set, up = its destination is;
  bytes from the IP header on, since the sets were loaded
```

Los contadores solo crecen desde que se cargaron los conjuntos; las tasas y las ventanas (1 h, 24 h, 7 días) son de quien lee. Lo que la caja **no** guarda: nada por abonado, ningún registro de flujo. Los conjuntos viven en la memoria del dataplane: un reinicio del dataplane los pierde y quien los envió debe enviarlos de nuevo. Sin conjuntos cargados la caja dice `no prefix sets loaded` y ningún paquete pasa por este trabajo.

### `capture`

Captura **los paquetes de un suscriptor** durante segundos o minutos, para ver lo que el tráfico del cliente realmente hace (por ejemplo, si el puerto de un juego es uno que el CGNAT puede mantener). `capture <A.B.C.D> [packets <n>] [seconds <n>] [port <n>] [proto udp|tcp|icmp] [snaplen <n>] [file <ruta>]`: la dirección es la **interna** del suscriptor, un host y nunca una red. También está en la API (`StartCapture`, `GetCapture`, `StreamCapture`, `AnalyzeCapture`), para prisma-web.

```
prisma> capture 100.64.0.5 seconds 30
capture 1: running
  subscriber  100.64.0.5
  packets     0 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana
  capturing; Ctrl-C ends it early
capture 1: ended (its bounds were reached)
  subscriber  100.64.0.5
  packets     9 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana

  port         out     in  remotes  remote ports     reading
  udp/3074       6      3        1  30000            both-ways

  both-ways: it sends from the port and receives on it; inbound-first:
  the remote reached it before it sent; receive-only / send-only: one way.
```

Cada paquete se guarda de **los dos** lados del CGNAT: la subida antes de que cambie la dirección, la bajada después, de modo que lo que se lee es lo que ve la propia máquina del cliente. Termina en el número de paquetes (200.000 como máximo), en los segundos (120 como máximo) o con Ctrl-C, e imprime una fila por puerto: paquetes de salida y de entrada, cuántos remotos, sus puertos y una **lectura** - `both-ways`, `inbound-first` (el remoto llegó al puerto antes de que el cliente enviara por él), `receive-only` o `send-only`. Con `file <ruta>` escribe el pcap (`tcpdump -r`, Wireshark; modo 600).

Lo que **no** hace, a propósito: guarda **las cabeceras y los primeros 96 bytes** de cada paquete (hasta 256 con `snaplen`), nunca el resto del contenido; es solo para **administradores**, y cada inicio, parada y borrado queda en el log de la caja con quién lo pidió; **una captura a la vez**; se rechaza, o se detiene, si el worker más ocupado supera el 70%; y el plano de datos la termina en su plazo aunque el plano de control haya muerto. Captura solo IPv4 (el IPv6 se reenvía, no se traduce), y pedir por dirección pública y puerto o por nombre del cliente no está en ella.

# Ver también

* [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
