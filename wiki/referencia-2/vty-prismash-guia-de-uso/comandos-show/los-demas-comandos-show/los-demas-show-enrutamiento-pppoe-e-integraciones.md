# Los demás show: enrutamiento, PPPoE e integraciones

Esta página lista los `show` de enrutamiento, de PPPoE y los que entregan archivos a otros sistemas (RADIUS, NMS, Zabbix). Úsela para verificar sesiones y rutas, y para obtener el diccionario, la MIB o la plantilla.


:::info
**En pocas palabras:** `show route`, `show bgp summary`, `show ospf` y `show isis` responden por lo que **reenvía**. `show ip ...` y el resto de `show bgp ...` se transmiten a FRR. Los `show pppoe` muestran las sesiones de los suscriptores y el registro de quién tuvo qué dirección.

:::

# Ejemplo

```
prisma> show bfd peers
```

Muestra cada sesión BFD en dos líneas: dónde corre, el estado, desde hace cuánto, el intervalo, el tiempo de detección, el diagnóstico y cuántas veces cayó. Es el comando para "¿se cayó la sesión BFD?".

**BFD** es una prueba rápida de enlace entre dos routers: baja la sesión de enrutamiento en fracciones de segundo cuando el camino falla.

# Rutas y protocolos

| Comando | Muestra |
|---------|---------|
| `show route [verbose] [<prefijo>]` | La tabla que reenvía. Vea [show route](/s/wiki-es/doc/show-route-la-tabla-que-reenvia-v36RQy6civ) |
| `show bgp summary` | Una línea por sesión BGP, con lo que llegó a la tabla que reenvía |
| `show bgp neighbor <vecino>` | Una sesión en detalle; con `received-routes`, lo que envió el vecino antes de la política de entrada |
| `show bgp ...` | El resto de BGP (transmitido a FRR) |
| `show ospf neighbor`, `show ospf interface` | Las adyacencias OSPF y lo que cree cada interfaz; `show ip ospf ...` llega al mismo lugar |
| `show isis adjacency`, `show isis interface` | Lo mismo para IS-IS |
| `show bfd peers` | Cada sesión BFD en dos líneas: dónde corre, el estado, desde hace cuánto, el intervalo, el tiempo de detección, el diagnóstico y cuántas veces cayó |
| `show bfd peer <dirección>` | Las sesiones con ese vecino en detalle: los timers de los dos lados, el eco, los paquetes y los conteos de subidas y caídas |
| `show policy [<política> \| route <prefijo> [vrf <nombre>]]` | Las políticas de enrutamiento, los terms de cada una y dónde están aplicadas. Con el nombre, la política entera y cuántas rutas coincidió cada term en cada lugar donde está aplicada. Con `route`, qué política decidió una ruta en cada lugar por donde pasó |
| `show ip ...` | Información de IP (transmitido a FRR) |
| `show ip interface` | Las interfaces como las ve FRR |

BGP, OSPF e IS-IS están explicados en [show bgp, ospf e isis](/s/wiki-es/doc/show-bgp-ospf-e-isis-la-adyacencia-y-lo-que-llego-a-reenviarse-qxq0644ARW).

# NAT64

| Comando | Muestra |
|---------|---------|
| `show nat64 pool`, `show nat64 subscriber <dirección-IPv6>`, `show nat64 translation <dirección-pública> <puerto>` | Las preguntas de `show cgnat`, solo para NAT64. Vea [show cgnat](/s/wiki-es/doc/show-cgnat-las-preguntas-del-cgnat-LA41z4ngE8) |

# PPPoE

| Comando | Muestra |
|---------|---------|
| `show pppoe sessions` | Una línea por sesión PPPoE: id, usuario, dirección, límite de ancho de banda, desde hace cuánto |
| `show pppoe session <id>` | Una sesión completa: MAC, tráfico, límite y los contadores de los policers |
| `show pppoe summary` | El plano de control PPPoE, los conteos de sesiones, el registro de sesiones y el estado de cada servidor RADIUS |
| `show pppoe history [user <nombre>] [address <dirección>] [session <id>] [at <tiempo> \| since <tiempo>] [last <n>]` | El registro de sesiones: quién tuvo qué dirección interna, desde cuándo hasta cuándo. `show pppoe history verify` verifica su encadenamiento de hashes |

# Archivos para otros sistemas

| Comando | Muestra |
|---------|---------|
| `show aaa radius dictionary` | El diccionario RADIUS de Prisma Routing (vendor 67033), para instalar en el servidor RADIUS |
| `show snmp mib` | La PRISMA-ROUTING-MIB, con el número de empresa que sirve este equipo, para cargar en el NMS |
| `show snmp zabbix-template` | La plantilla de Zabbix 7.0 para este equipo, con el número de empresa completado, para importar |

# Registro de eventos

| Comando | Muestra |
|---------|---------|
| `show log [last <n>] [since <tiempo>] [severity <nivel>] [source <origen>] [kind <tipo>]` | **Lo que pasó en el equipo**, el más nuevo al final: commits, rollbacks, `commit confirmed` vencido, actualización, reboot y reinicio pedidos (por quién y desde dónde), cada arranque del dataplane y del enrutamiento con la causa, y lo que el equipo ve pasar: enlaces, módulos, sesiones BGP y BFD, pool agotado, colector de log, logins. Vea [show log](/s/wiki-es/doc/show-log-que-paso-en-el-equipo-Q8eKCE3ces) |
| `show logging` | La configuración de log de cada daemon de enrutamiento, tal como la informa FRR. No es lo que pasó; eso es `show log` |

# Ver también

* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — la guía de estas páginas
