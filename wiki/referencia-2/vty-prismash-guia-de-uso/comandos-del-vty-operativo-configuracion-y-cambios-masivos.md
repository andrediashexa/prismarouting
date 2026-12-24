# Comandos del VTY: operativo, configuración y cambios masivos

Los comandos del modo operativo y del modo de configuración, y cómo cambiar muchas líneas a la vez. Esta página forma parte de [VTY prismash — guía de uso](/s/wiki/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC).

## Comandos del modo operacional

| Comando | Qué hace |
|---------|----------|
| `configure` | entra en el modo de configuración |
| `show ...` | muestra información (vea la página de comandos `show`) |
| `start shell` | abre un shell como proceso hijo; `exit` vuelve a la VTY. **Solo administradores** — un shell en este equipo es toda la capacidad de una vez |
| `ping <host>` | envía echo requests y muestra lo que volvió. Acepta `count <n>` y `source <dirección>` |
| `traceroute <host>` | el camino hasta un host, una línea por salto. Acepta `count <n>` (tope de saltos) y `source <dirección>` |
| `mtr <host>` | hace ping a todos los saltos del camino e imprime un reporte. Acepta `count <n>` (ciclos) y `source <dirección>` |
| `monitor interface [<nombre>] [interval <segundos>]` | el tráfico de cada interfaz como gráfico en vivo, hasta `q` (vea la página de comandos `show`) |
| `monitor log [...]` | el registro de eventos del equipo a medida que se escribe, hasta Ctrl-C, con los filtros de `show log` |
| `monitor cgnat logging [...]` | cada evento de bloque que exporta el CGNAT, en palabras, a medida que sale; filtra por `subscriber`, `public`, `event`, `pool`, y `raw` muestra también la forma que va en el cable |
| `test policy <política> [route\|rib] <prefijo>` | pasa una ruta para ese prefijo por los términos de una política de `policy-options` e indica qué término la decide, antes de que la política se aplique en algún lugar; con `route`, una ruta descrita con sus atributos; con `rib`, una ruta que el equipo tiene |
| `clear bgp <vecino> [soft [in\|out]]` | reinicia una sesión BGP; `soft` reaplica la política sin tirar la sesión. Solo administradores |
| `clear ospf process` / `clear ospf neighbor <A.B.C.D>` | rehace el proceso OSPF completo (todas las adyacencias caen juntas) o una adyacencia |
| `clear isis adjacency [<system-id>]` | rehace las adyacencias IS-IS, todas o una |
| `clear interface counters [<interface>]` | pone en cero los contadores de una interfaz, o de todas, en el dataplane. Solo administradores |
| `clear cgnat subscriber <A.B.C.D>` | cierra todas las sesiones de un suscriptor. Su bloque de puertos no vuelve de inmediato: queda reservado por el hold-down y se libera después, con el registro de liberación en el log, como en una expiración. Los operadores de CGNAT también pueden |
| `clear nat64 subscriber <dirección-IPv6>` | lo mismo, para un suscriptor NAT64, por cualquier dirección de su prefijo |
| `clear pppoe session <id>` / `user <nombre>` / `address <A.B.C.D>` / `all` | cierra una sesión PPPoE, las de un usuario, la de una dirección, o todas; los suscriptores vuelven a marcar |
| `clear configuration pending` | renuncia a lo que el arranque dejó esperando una placa que el equipo no tiene, para que `save` vuelva a grabar (vea *commit, rollback y save*) |
| `rollback <0-19>` | carga una revisión con commit en la candidata |
| `save`  | graba en disco la configuración vigente |
| `system upgrade [<versión>]` | sin versión, indica qué versión ejecuta el equipo y cuál es la más nueva publicada, sin cambiar nada; con versión, descarga el paquete, lo rechaza si el `sha256` no coincide y ejecuta la actualización mostrando lo que ella dice. La versión en uso y las anteriores se rechazan. Solo `root` o una cuenta con `operator`, como `system reboot` |
| `system dataplane restart` | detiene y vuelve a levantar el dataplane: **deja de reenviar y descarta el bloque de puertos de todos los suscriptores**. Es lo que lleva a DPDK una placa agregada con el equipo en funcionamiento. Indica lo que cuesta antes de actuar. Solo `root` o una cuenta con `operator`, como `system reboot` |
| `system reboot` | reinicia el equipo. **Solo** `**root**` **o una cuenta con** `**operator**` (el grupo `prisma-operator`, desde la 0.149.26). Ser `administrator` no basta: quien no tiene `operator` es rechazado antes de que ocurra cualquier cosa. Antes de actuar, advierte lo que cuesta: todas las sesiones en este equipo terminan; el dataplane se detiene; **si hay algo vigente que el arranque no repone y no se guardó, eso se pierde en el arranque** (`save` lo conserva; las cuentas, SSH y SNMP quedan en el equipo y no cuentan, así que un appliance recién instalado, sin nada guardado, no recibe la advertencia); **si hay un** `**commit confirmed**` **sin confirmar, el equipo vuelve revertido** (`commit` lo confirma). Los dos últimos se miden en el momento y solo aparecen cuando son verdaderos. Después, el equipo vuelve solo tomando su placa — no hace falta escribir nada en su consola |
| `system shutdown` | apaga el equipo. **Solo** `**root**` **o una cuenta con** `**operator**`, como `system reboot`, y con las mismas advertencias — sesiones, dataplane, lo que no se guardó, lo que no se confirmó. Una diferencia: queda apagado hasta que alguien lo vuelva a encender, y solo entonces vuelve tomando la placa por sí solo |
| `install` | instala Prisma Routing en un disco de esta máquina — **solo existe al ejecutarse desde la ISO** |
| `exit`  | cierra la sesión |

### Alcanzabilidad: `ping`, `traceroute` y `mtr`

La primera pregunta que alguien le hace a un router es si alcanza algo. Los tres responden eso **desde dentro de la VTY**, y **cualquier cuenta puede ejecutarlos**, incluso una cuenta de solo lectura: no cambian nada en el equipo, y quien es llamado para decir si el equipo alcanza un destino no siempre es quien puede configurarlo. Antes de esta versión el único camino era `start shell`, que es solo para administradores y entrega toda la capacidad de una vez para responder una pregunta sobre un paquete.

```
prisma> ping 8.8.8.8
PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=8.44 ms
...
--- 8.8.8.8 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4006ms

prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

**Toda sonda termina sola.** El valor predeterminado son 5 paquetes, el máximo que acepta `count` es 100, y existe un plazo de 300 segundos que interrumpe la herramienta que se cuelgue. Esto es deliberado: una sonda que solo se detiene cuando alguien la interrumpe, escrita en la consola serial de un equipo en el rack por alguien que después se fue, deja esa consola inutilizable hasta que alguien vuelva. Ctrl-C también vuelve al prompt, sin cerrar la sesión.

El `mtr` se ejecuta en **modo reporte**, no en pantalla completa: una pantalla curses en una consola serial a 115200 es ilegible.

**Lo que se rechaza en el prompt:**

| Usted escribió | El equipo dice |
|----------------|----------------|
| `ping`         | `ping: no host`, con la forma de uso |
| `ping 1.1.1.1 count` | `not an option of this statement` — la opción vino sin valor |
| `ping x;rm`    | `not a host` — un nombre es letra, dígito y guion en etiquetas separadas por punto |
| `ping 1.1.1.1 count 0` | `count out of range` — es un entero de 1 a 100 |
| `traceroute 1.1.1.1 source nome` | `not a source address` — el origen es una dirección, no un nombre |
| `mtr ...` en un equipo sin `mtr` | `this box has no mtr`, indicando el paquete que lo trae |

Nada de lo que usted escribe llega a un shell: el equipo arma la lista de argumentos y ejecuta el programa directamente, sin ningún shell en el camino.

## Comandos del modo de configuración

| Comando | Qué hace |
|---------|----------|
| `nat`   | entra en la jerarquía de NAT; dentro de ella, `cgnat` contiene pools, logging, timeouts y la memoria del CGNAT, y `nat64` contiene los pools NAT64 |
| `interface <nombre>` | entra en la configuración de una interfaz, o crea una subinterfaz, un loopback o un bundle LACP |
| `interface tun<n>` — túneles GRE e IPIP: modo, extremos, tabla de abajo | [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) |
| `interface tun<n>` con `tunnel mode wireguard` — túnel cifrado: claves, peer, keepalive | [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0) |
| `interface tun<n>` con `tunnel mode ipsec` — túnel IKEv2 para otros fabricantes: claves, certificados, propuestas | [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc) |
| `router bgp` con `bgp listen range` — hub y sucursales del SD-WAN, BFD, dos hubs y la política contra fugas | [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) |
| `quality` en `interface tun<n>` — mide pérdida, latencia y jitter y degrada el camino malo en BGP | [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) |
| `traffic-steering` — envía por un túnel elegido el tráfico de un prefijo o de una marca DSCP, y vuelve a la tabla de enrutamiento cuando el túnel no puede llevarlo | [SD-WAN: desvío de tráfico por prefijo y DSCP](/s/wiki-es/doc/sd-wan-desvio-de-trafico-por-prefijo-y-dscp-IIaxExzg6U) |
| `router static` | entra en el bloque de rutas estáticas |
| `router bgp <AS>` / `router ospf [vrf <nombre>]` / `router ospf6` / `router isis <nombre>` | protocolos de enrutamiento (FRR) |
| `rpki`  | validación de origen: las cachés que consulta este equipo |
| `bfd`   | detección de fallas en fracciones de segundo: sesiones y perfiles; quien lo usa dice `bfd` en su propia declaración (un vecino BGP, una ruta estática) |
| `fib-policy bgp\|ospf\|isis\|static <política>` | qué rutas de un protocolo van a la tabla de reenvío, por una `policy-statement` |
| `policy-options` | política de enrutamiento en el formato de Junos: listas de prefijos, comunidades, AS-path y `policy-statement` |
| `ip prefix-list <nombre> ...` / `ipv6 prefix-list <nombre> ...` | una lista de prefijos, en la sintaxis de FRR, para hacer match en route-map |
| `bgp as-path access-list` / `bgp community-list` / `bgp large-community-list` | las listas que consulta una route-map |
| `system` | la máquina: `dataplane` (la placa entregada al dataplane), `cpu` (núcleos por rol), `memory` (memoria por rol), `hardware` (ajustes de los drivers de las placas), `logging` (adónde va el registro de eventos) y `management` (la VRF de gestión) |
| `pppoe` | suscriptores PPPoE: interfaces de acceso, direcciones, límites |
| `aaa`   | autenticación y contabilización: los servidores RADIUS, en `radius` |
| `hostname <nombre>` / `no hostname` | el nombre del equipo: el de Linux, el de FRR y el `sysName` de SNMP — y lo que muestra el prompt |
| `dns server <dirección>` / `no dns server <dirección>` | los resolvedores que consulta el equipo, hasta tres |
| `ssh ...` | daemon SSH |
| `user <nombre>` | una cuenta que puede iniciar sesión |
| `snmp ...` | agente SNMP, de solo lectura por construcción |
| `snmp-user <nombre>` | un usuario SNMPv3 |
| `api ...` | la API de gestión (gRPC, TLS mutuo), desactivada por defecto |
| `commit ...` | aplica la candidata; vale en cualquier nivel |
| `rollback <0-19>` | carga una revisión con commit en la candidata |
| `show ...` | muestra información |
| `ping` / `traceroute` / `mtr <host>` | las mismas sondas del modo operacional, en cualquier nivel |
| `top` / `up [<n>]` | se mueve en la jerarquía sin salir del modo de configuración |
| `replace pattern <regex> with <sustituto> [upto <n>] [\| compare]` | reemplaza una expresión regular en toda la candidata, o solo en el nivel en que usted está; vea más abajo |
| `rename <ruta> <nombre> to <nombre-nuevo>` | renombra un pool, una prefix-list, una route-map, un peer-group o una interfaz creada por la configuración, y todo lo que apunta a él |
| `exit`  | sale del nivel actual; en la raíz, sale del modo de configuración |


:::info
**Algunas declaraciones cambiaron de lugar.** El CGNAT pasó a los niveles `nat` > `cgnat`, en los que se entra (`nat`, `cgnat`, `pool residencial`); las rutas estáticas pasaron a un bloque debajo de `router` (`router static`, con `<prefijo> next-hop <siguiente-salto>` adentro); la placa del dataplane pasó a `system` > `dataplane`; y el lado del CGNAT de una interfaz se escribe en su bloque (`cgnat inside` o `cgnat outside`). Es donde el operador las busca.

La forma de una sola línea del CGNAT (`nat cgnat pool ...`, `cgnat ...`) se rechaza, ya sea escrita o leída de un archivo guardado: después de actualizar, ejecute `save` antes de reiniciar. `dataplane interface` en la raíz se rechaza en el prompt, indicando a dónde se movió; un archivo guardado con él todavía se lee, y el próximo `save` lo reescribe. `interface <nombre> inside` dentro de `cgnat` todavía se acepta, con una nota que indica que aparecerá en el bloque de la interfaz. `ip route ...` en la raíz sigue yendo al enrutamiento. Dentro de `router static`, la única forma es `<prefijo> next-hop ...`: la forma `route ...` dentro del bloque fue retirada, y un archivo guardado que todavía la tenga se rechaza completo.

Un pool NAT64 se escribe en `nat` > `nat64`, al lado de `cgnat`; dentro de `cgnat` se rechaza, ya sea escrito o leído de un archivo guardado, sin cambio automático. `mode dynamic` pasó a ser `mode bpa`: escrito se rechaza con la palabra nueva, y un archivo guardado con la antigua se lee y se vuelve a grabar con la nueva. `radius` dentro de `pppoe` pasó a `aaa` > `radius`: escrito se rechaza indicando a dónde se movió, y un archivo guardado en la forma antigua se lee y se vuelve a grabar.

:::

## Cambiar muchas líneas de una vez: `replace pattern` y `rename`

Las dos palabras de Junos para el cambio que toca muchas líneas — un /30 que cambia, una VLAN renumerada, un pool o una lista que cambia de nombre —, que de otro modo implica borrar y volver a escribir cada línea que lo menciona. Ambas cambian **solo la candidata**: nada llega al equipo antes del `commit`, así que `show configuration compare`, `commit check`, `commit confirmed` y `rollback` funcionan sobre el resultado como sobre líneas escritas.

### `replace pattern`

```
replace pattern <regex> with <sustituto> [upto <n>] [| compare]
```

En la raíz, vale para la candidata completa; dentro de un nivel — `nat` > `cgnat`, un pool, `router bgp 65000`, una interfaz — vale solo para las declaraciones **dentro** de él, nunca para el encabezado del propio nivel. `upto <n>` reemplaza solo las `n` primeras ocurrencias, en el orden en que las muestra `show configuration`. El equipo indica cuántos reemplazos hizo.

`| compare` al final es el ensayo: muestra la diferencia y el veredicto y **no guarda nada**:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
```

Sin el `| compare`, el resultado va a la candidata:

```
prisma# [edit nat / cgnat / pool lab] replace pattern 4096 with 2048
1 substitution(s) in 1 statement(s)
staged in the candidate; 'show configuration compare' reviews it
```

La expresión es la de Python, con `\1` en el sustituto. Un patrón con espacio, o con una `|` que no es el pipe, va entre comillas. Tres decisiones, tomadas del lado conservador:

* **Un patrón nunca atraviesa una declaración.** Cada declaración se compara por separado, sin la sangría que la posiciona — `^` es el comienzo de la declaración. Un patrón que coincide con el vacío (`a*`) y un sustituto que divide la declaración en dos se rechazan.
* `**!**` **no entra en el patrón:** en esta VTY comienza un comentario.
* **El nivel no se renombra a sí mismo.** Dentro de `pool lab`, el `replace` no cambia el nombre `lab`; quien renombra es `rename`, que sigue las referencias.

### `rename`

```
rename <ruta> <nombre> to <nombre-nuevo>
```

Renombra el nombre donde se declara **y en todo lugar que apunta a él**. La ruta es relativa al nivel en que usted está, como en Junos: en la raíz, `rename nat cgnat pool lab to lab-a`; dentro de `nat` > `cgnat`, `rename pool lab to lab-a`.

| En la raíz | Lo que sigue |
|------------|--------------|
| `rename nat cgnat pool <nombre> to <nuevo>` / `rename nat nat64 pool ...` | el pool; un nombre único entre `cgnat` y `nat64`, como en el dataplane |
| `rename ip prefix-list <nombre> to <nuevo>` / `rename ipv6 prefix-list ...` | las entradas (con la descripción de cada una), el `prefix-list-inside`/`-outside` de un pool, el `match ip address prefix-list` de una route-map, el `neighbor ... prefix-list` de BGP, el `area ... filter-list prefix` de OSPF |
| `rename route-map <nombre> to <nuevo>` | las entradas y cada `route-map <nombre>` que la usa: BGP, `redistribute`, `ip protocol`, `call` |
| `rename router bgp <AS> peer-group <nombre> to <nuevo>` | la declaración y cada `neighbor` de esa instancia que lo nombra; desde dentro de `router bgp`, `rename peer-group <nombre> to <nuevo>` |
| `rename interface <nombre> to <nuevo>` | una subinterfaz (el padre queda igual), un loopback o un bundle: el bloque, la estrofa de FRR, la ruta estática, el `passive-interface`, el `track` de VRRP |

```
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

Lo que queda fuera, por ahora: los nombres de `policy-options` (el compilador deriva de ellos las route-maps `PO-`), VRFs y cuentas. Un puerto físico también — su nombre es el de la placa, no el de la configuración. Renombrar un pool lo **recrea** en el dataplane con el nombre nuevo: el mapeo es el mismo, y las sesiones en curso en él caen, como en cualquier cambio que recrea un pool.

### Qué se rechaza, y cómo

El resultado pasa por las mismas verificaciones que una línea escrita: cada declaración modificada se verifica en su nivel por el propio prompt (FRR incluido, para las líneas de enrutamiento) y después viene el `commit check`. Si algo se rechaza, **nada** queda en la candidata, y el rechazo indica la primera línea que falla y por qué:

```
error: line 34 of the result is refused; nothing staged
    route-map UPSTREAM-OUT allow 10
    not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: route-map UPSTREAM-OUT allow 10
    '?' lists what this level takes
```

Un reemplazo que deja una referencia colgada — la lista de un pool renombrada a mano con `replace`, por ejemplo — es rechazado por el `commit check`, que indica qué quedó colgado:

```
error: the result fails the commit check; nothing staged
error: pool 'lab-a': prefix-list-outside CGN-OUT does not exist
    the pool's addresses come from an 'ip prefix-list' with at least one
    permit; write it, or name another
```

El `commit check` solo rechaza por lo que **este** reemplazo causó: si la candidata ya no pasaba antes — un daemon detenido, un pool a medias —, quien lo indica es el `commit`.

`rename` también rechaza un nombre que ya existe, y una línea de enrutamiento que menciona el nombre antiguo en un lugar que la VTY no sabe leer — en lugar de renombrar el resto y dejar esa apuntando a la nada:

```
error: rename: that name is taken; nothing renamed
    'CGN-OUT' is already a prefix-list here, or a name it would collide with
error: rename: a reference this VTY cannot follow; nothing renamed
    distribute-list prefix CGN-INSIDE out
    change that statement by hand first, or take the reference out
```

Por la API nada cambia: `ConfigService.Edit` acepta las dos líneas como el prompt, y `SetConfig` ya recibe la candidata completa.

# Ver también

* [VTY prismash — guía de uso](/s/wiki/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC) — la página que reúne este tema
