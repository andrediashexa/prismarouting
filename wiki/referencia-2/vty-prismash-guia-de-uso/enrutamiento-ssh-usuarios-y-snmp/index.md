# Enrutamiento, SSH, usuarios y SNMP

Todo lo que no es CGNAT: rutas estáticas, OSPF e IS-IS, política de enrutamiento, la placa del dataplane, DNS, SSH, cuentas y SNMP — cada declaración con su argumento y su efecto. Todos estos cambios exigen la capacidad de **administrador** (`prisma-admin` o root).

# Enrutamiento (FRR)

```
router static
router bgp <AS>
router ospf [vrf <nombre>]
router ospf6
router isis <nombre>
```

Todo lo que enruta queda debajo de `router`: los protocolos, y también las rutas que nadie aprende — las estáticas. Los protocolos son de FRR. Dentro de cada bloque, `?` y TAB ofrecen las declaraciones que esta VTY modela (las tablas de abajo); el resto de la sintaxis de FRR también se acepta, y cada línea la verifica el propio FRR en el momento en que se escribe — una línea que él no acepta se rechaza en el prompt, con la respuesta de FRR, y no se guarda nada. BGP tiene página propia: [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx).

`router ospf` y `router ospf6` son **instancias separadas**, no dos mitades de lo mismo: la primera lleva IPv4, la segunda lleva IPv6, y un equipo puede correr las dos al mismo tiempo. Además, no activan la interfaz de la misma forma. OSPFv2 acepta `network <prefijo> area <área>` dentro del bloque; OSPFv3 no tiene ningún `network` - quien coloca la interfaz en el área es `ipv6 ospf6 area <área>` dentro del bloque `interface`:

```
configure
 router ospf6
  ospf6 router-id 10.0.0.1
  exit
 interface enp1s0
  ipv6 ospf6 area 0
  exit
 commit
```

Si usted escribe solo `router ospf6` y espera que encuentre las interfaces por sí mismo, la configuración se acepta y ninguna adyacencia se levanta: falta la línea en la interfaz.

## Lo que ofrece el bloque `router ospf`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ospf router-id` | `<A.B.C.D>` | el identificador de este equipo en OSPF |
| `network` | `<A.B.C.D/M> area <área>` | corre OSPF en las interfaces que cubre ese prefijo |
| `area`  | `<área> ...` | ajustes de un área, en la sintaxis de FRR |
| `passive-interface` | `<interfaz>` | corre OSPF en la interfaz sin enviar hello — lo que debe ser todo puerto orientado a suscriptores. FRR lo guarda como `ip ospf passive` en el bloque de la interfaz |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nombre>\|policy <política>]` | anuncia `0.0.0.0/0`; con `policy`, mientras haya una ruta que la política acepta ([Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN)) |
| `export` | `<política>` | exporta a OSPF lo que acepte una política de `policy-options`; lo que ningún término acepta **no** se exporta |
| `redistribute connected\|static\|bgp\|isis` | `[metric <n>] [metric-type 1\|2] [route-map <nombre>]` | inyecta rutas de otro origen. `bgp` en un equipo de borde es una tabla completa dentro del IGP: asígnele una route-map |
| `auto-cost reference-bandwidth` | `<1-4294967>` | en Mbit/s. Sin esto, todo enlace de 100 Mbit/s en adelante cuesta 1, y en un equipo de 10G no hay elección de camino |
| `maximum-paths` | `<1-256>` | cuántos caminos de igual costo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada cambio de adyacencia |
| `timers throttle spf` | `<retardo> <espera-inicial> <espera-máxima>` | en milisegundos |
| `distance` | `<1-255>` | distancia administrativa |
| `neighbor` | `<A.B.C.D> [poll-interval <n>] [priority <n>]` | un vecino en una red no broadcast |

## Lo que ofrece el bloque `router ospf6`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ospf6 router-id` | `<A.B.C.D>` | el identificador de este equipo en OSPFv3; tiene forma de dirección IPv4 y no es una dirección |
| `area`  | `<área> ...` | ajustes de un área |
| `redistribute connected\|static\|bgp\|isis` | `[route-map <nombre>]` | inyecta rutas de otro origen |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nombre>]` | anuncia `::/0` |
| `auto-cost reference-bandwidth` | `<1-4294967>` | como en OSPF |
| `maximum-paths` | `<1-256>` | cuántos caminos de igual costo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada cambio de adyacencia |
| `timers throttle spf` | `<retardo> <espera-inicial> <espera-máxima>` | en milisegundos |
| `distance` | `<1-255>` | distancia administrativa |

No hay `network` ni `export` en OSPFv3: la interfaz entra por la línea `ipv6 ospf6 area` en su bloque.

## Lo que ofrece el bloque `router isis <nombre>`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `net`   | `<49.xxxx.xxxx.xxxx.xxxx.00>` | la dirección NSAP de este equipo; sin ella la instancia no se levanta |
| `is-type` | `level-1\|level-2-only\|level-1-2` | en qué niveles participa el equipo; el núcleo de un proveedor suele correr `level-2-only` |
| `metric-style` | `wide\|narrow\|transition` | `narrow` se detiene en 63 y no expresa una topología de 10G en adelante; `transition` envía los dos durante una migración |
| `topology ipv6-unicast` |           | un SPF separado para IPv6 (RFC 5120) |
| `set-overload-bit` | `[on-startup <0-86400>]` | les dice a todos que no transiten por este equipo; vea el drenaje más abajo |
| `export` | `<política>` | exporta a IS-IS lo que acepte una política; lo que ningún término acepta no se exporta |
| `redistribute ipv4\|ipv6` | `<origen> level-1\|level-2 [metric <n>] [route-map <nombre>]` | inyecta rutas de otro origen |
| `default-information originate` | `ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] [route-map <nombre>\|policy <política>]` | anuncia una ruta default |
| `domain-password` | `[clear\|md5] <contraseña>` | autenticación de nivel 2; nunca se muestra de vuelta |
| `area-password` | `[clear\|md5] <contraseña>` | autenticación de nivel 1; nunca se muestra de vuelta |
| `log-adjacency-changes` |           | registra cada cambio de adyacencia |
| `lsp-mtu` | `<128-4352>` | el mayor LSP que genera el equipo; si es mayor que la menor MTU de las interfaces, no salen |
| `lsp-gen-interval` | `<1-120>` | segundos entre regeneraciones de LSP |
| `spf-interval` | `<1-120>` | segundos entre ejecuciones del SPF |
| `max-lsp-lifetime` | `<350-65535>` | segundos que vale un LSP |

Las declaraciones de OSPF e IS-IS que van **en la interfaz** (`ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...`) están en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).

`export <política>` rechaza una política que dependa de lo que solo lleva una ruta BGP — comunidad, AS-path, local-preference, prepend, próximo salto —, en lugar de ignorarlo en silencio. Las políticas se escriben en `policy-options`, descrito en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN); `test policy <política> <prefijo>` dice qué hace con una ruta antes de aplicarla.

## Rutas estáticas: el bloque `router static`

Una ruta estática no necesita ningún protocolo y es lo primero que se configura en un equipo nuevo:

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  192.168.0.0/24 next-hop 172.16.0.1 distance 200 tag 100 description link para o POP-2
  2001:db8::/32 next-hop 2001:db8:0:1::1
  exit
 commit
```

Dentro del bloque:

| Comando | Qué hace |
|---------|----------|
| `<prefijo> next-hop <próximo-salto\|interfaz\|blackhole\|Null0\|reject>` | una ruta estática |
| `... distance <1-255>` | la distancia administrativa; sin ella vale la del enrutamiento |
| `... tag <1-4294967295>` | una marca numérica, con la que una política de redistribución puede coincidir |
| `... bfd [multi-hop] [source <dirección>] [profile <nombre>]` | la ruta sale de la tabla mientras la sesión BFD hacia el próximo salto esté caída (vea la sección BFD, más abajo) |
| `... description <texto>` | un texto suyo sobre la ruta, de hasta 63 caracteres; va siempre al final |
| `no <prefijo> next-hop <próximo-salto>` | elimina la ruta, con la distancia, tag y descripción que tenga |
| `exit`  | sale del bloque |

`distance` y `tag` pueden ir en cualquier orden. **Una ruta es el prefijo y el próximo salto:** escribir el mismo par otra vez cambia esa ruta, no crea una segunda al lado. Para cambiar solo la descripción, escriba la ruta completa otra vez con la descripción nueva.

**La familia sale del prefijo.** Un prefijo con dos puntos es IPv6 y no puede ser otra cosa, así que no existe un comando para cada familia. Pedir la familia otra vez sería darle al operador la oportunidad de contradecirse.

**La descripción queda guardada en el propio equipo**, porque el enrutamiento no tiene dónde guardarla. Aparece en `show configuration` y `show running-config` junto a la ruta, entra en el `commit` y en el `rollback` como cualquier otro cambio, y desaparece sola si la ruta deja de existir.


:::warning
**La forma** `**route <prefijo> <próximo-salto>**` **dentro del bloque ya no existe.** Se rechaza en el prompt y también en un archivo guardado. Un equipo cuyo archivo guardado todavía tiene esa forma rechaza el archivo completo en el arranque y se levanta sin ninguna configuración. En un equipo que tiene rutas estáticas, ejecute `save` después de actualizar y antes de reiniciar: graba las rutas vigentes ya en la forma nueva. [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) lo explica.

:::

`commit check` rechaza un próximo salto que no está en ninguna red conectada:

```
error: this next hop is on no connected network: 172.31.99.1
    router static / 10.55.0.0/16 next-hop 172.31.99.1
    the route would be accepted and never reach the forwarding table
```

Si se aceptara, esa ruta quedaría en FRR y nunca llegaría a la tabla de reenvío.

Observe que el rechazo nombra la ruta **en el bloque en que está** - `router static / 10.55.0.0/16 next-hop ...` - y no como una línea suelta. Es así incluso cuando la ruta se escribió en el nivel superior, en la grafía del enrutamiento, `ip route ...`: el equipo muestra dónde vive la ruta en la configuración, que es donde usted la va a editar. Una estática dentro de una VRF no tiene ninguna grafía de nivel superior que buscar, y por eso aparece el bloque.

`**router static**` **es la tabla principal.** Las rutas estáticas de una VRF van en el bloque `vrf <nombre>` del enrutamiento, en su propia grafía - `ip route <prefijo> <próximo-salto>` o `ipv6 route ...` -, y el bloque se cierra con `exit` o `exit-vrf`:

```
configure
 vrf red
  ip route 10.55.0.0/16 172.31.99.1
  exit-vrf
 commit
```

`commit check` verifica el próximo salto en la tabla **de esa VRF**, no en la principal: un próximo salto que solo existe en la principal se rechaza allí, y uno que solo existe en la VRF se acepta. Una VRF que el enrutamiento todavía no tiene activa - sin el `vrf <nombre> table <n>` que crea su dispositivo en Linux - no tiene tabla contra la cual verificar; el equipo dice que esas rutas no se verificaron, y no rechaza.

## BFD: la caída del vecino en milisegundos

BGP solo percibe que el vecino murió cuando se agota el hold time - 90 segundos por defecto - y una ruta estática nunca lo percibe: sigue apuntando a un próximo salto que dejó de reenviar. El caso que importa es el vecino que **deja de responder con el enlace arriba** - un switch en el medio que perdió la VLAN, una placa trabada -, porque entonces ninguna interfaz cae para avisarle a nadie. BFD intercambia paquetes pequeños con el vecino a intervalos de milisegundos y tira la sesión cuando dejan de llegar.

```
configure
 bfd
  profile rapido
   receive-interval 100
   transmit-interval 100
   detect-multiplier 3
  exit
  peer 10.0.0.2 interface enp1s0
   profile rapido
  exit
 exit
 router bgp 65000
  neighbor 10.0.0.2 bfd profile rapido
 exit
 router static
  203.0.113.0/24 next-hop 10.0.0.2 bfd profile rapido
 exit
 commit
```

Con 100 ms y multiplicador 3, la sesión cae después de 300 ms sin paquetes. Medido en el laboratorio, con el vecino mudo y el enlace arriba: BFD vio la caída en 252 ms, la ruta estática salió de la tabla de reenvío en 252 ms y la ruta aprendida por BGP en 325 ms - con el hold time de BGP en 30 segundos. Sin BFD, ninguna de las dos salió en 12 segundos.

Dentro de `bfd`:

| Comando | Qué hace |
|---------|----------|
| `peer <dirección> [multihop] [local-address <dirección>] [interface <interfaz>] [vrf <nombre>]` | una sesión con un vecino; entra en su bloque |
| `profile <nombre>` | un conjunto de tiempos con nombre, que usan sesiones y protocolos; entra en su bloque |
| `exit`  | sale del bloque |

Dentro de un `peer` o de un `profile`:

| Comando | Qué hace |
|---------|----------|
| `detect-multiplier <2-255>` | cuántos paquetes perdidos hasta que la sesión cae (por defecto 3) |
| `receive-interval <10-4294967>` | el intervalo más lento en que este equipo quiere recibir, en ms (por defecto 300) |
| `transmit-interval <10-4294967>` | el intervalo más rápido en que este equipo envía, en ms (por defecto 300) |
| `echo-mode` | envía paquetes de eco que el vecino devuelve; solo IPv4, a menos que el vecino también sea FRR |
| `echo receive-interval` y `echo transmit-interval` | los intervalos del eco, en ms (por defecto 50) |
| `passive-mode` | espera que el vecino hable primero |
| `minimum-ttl <1-254>` | solo multihop: el menor TTL aceptado (por defecto 254) |
| `shutdown` | mantiene la sesión caída, conservando la configuración |
| `profile <nombre>` | solo dentro de un `peer`: la sesión usa los tiempos de ese perfil; lo que se configure en la propia sesión prevalece |

El mismo `profile <nombre>` significa dos cosas: en el nivel de `bfd` **crea** el perfil, dentro de un `peer` **usa** el perfil. El prompt muestra dónde está usted.

Quien pide la sesión es el protocolo: `neighbor <dirección> bfd [profile <nombre>]` en BGP ([Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx)), y `bfd` después del próximo salto en una ruta estática. Un `peer` en el bloque `bfd` sirve para darle a la sesión tiempos propios, y para que exista aunque ningún protocolo la pida.

Para ver:

* `show bfd peers` - dos líneas por sesión: dónde corre (salto único o multihop, la interfaz, el origen, el perfil, y si la pidió un protocolo), y luego el estado, desde hace cuánto, el intervalo, en cuánto tiempo cae, el diagnóstico cuando lo hay y cuántas veces cayó.
* `show bfd peer <dirección>` - cada sesión con ese vecino en detalle: los tiempos de este equipo y los del vecino, el tiempo de detección, el eco, los paquetes que entraron y salieron, y cuántas veces subió y cayó.

En OSPF, OSPFv3 e IS-IS, BFD va en la interfaz, con o sin perfil: `ip ospf bfd`, `ip ospf bfd profile <nombre>` (y `ipv6 ospf6 bfd ...`, `isis bfd ...`). El equipo escribe la línea `bfd` sola antes de la del perfil, porque FRR rechaza el perfil sin ella.

Las sesiones también salen por la API, campo a campo y con una advertencia en cada cambio de estado, y por SNMP, en la BFD-STD-MIB (RFC 7331), que responde el agente del propio equipo. Una sesión que cae o vuelve genera las advertencias `bfdSessDown` y `bfdSessUp` de la propia MIB (desde la 0.152.3), para cada `snmp trap-host` configurado; vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).

La configuración de BFD también se lee y se escribe campo a campo por la API: las sesiones y los perfiles del bloque `bfd`, el perfil de BFD de un vecino BGP y el BFD de una ruta estática. Una sesión se identifica por la dirección, el multihop, la dirección local, la interfaz y la VRF, como la identifica FRR; eliminar una sesión, un perfil o el bloque completo elimina todo lo que está dentro de ellos.


:::warning
**En un equipo actualizado por una versión de corrección, BFD solo funciona después del reboot.** Quien corre las sesiones es `bfdd`, y lo activa el contenedor de enrutamiento cuando ese contenedor se levanta en la versión nueva - lo que, en una actualización de corrección, ocurre en el próximo reboot. Hasta entonces, `commit` rechaza cualquier configuración con `bfd`, diciendo que `bfdd` no está corriendo y que el reboot lo activa. Es a propósito: sin `bfdd`, BGP y la ruta estática aceptan la palabra `bfd` y no se crea ninguna sesión - el vecino no quedaría vigilado por nadie.

:::

## Ver la tabla: `show route`, no `show ip route`

Tres tablas guardan rutas en este equipo y solo una reenvía paquetes:

```mermaid
flowchart LR
    RIB["RIB de FRR<br/>lo que FRR decidió"] --> K["FIB del kernel<br/>lo que FRR instaló"]
    K -->|"netlink / linux_nl"| VFIB["FIB de VPP<br/>lo que reenvía"]
```

| Comando | Responde a partir de | Úselo cuando |
|---------|----------------------|--------------|
| `show route` | **FIB de VPP**       | es la pregunta normal: qué reenvía este equipo |
| `show route verbose` | las dos, comparadas  | el tráfico no pasa y la ruta "está ahí" |
| `show route <prefijo>` | las dos, para un destino | investigar un destino específico |
| `show ip route` | RIB de FRR (pasado a `vtysh`) | verificar lo que decidió FRR, no lo que hace el equipo |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected
  203.0.113.0/24 200.150.0.1 enp2s0    forward

  3 entries carrying traffic
```

Las columnas tienen el ancho de lo que el equipo tiene de hecho. Cuando una ruta no cabe en la consola — un prefijo IPv6 largo, por ejemplo —, cada ruta se convierte en un pequeño bloque, con `via:`, `on:` y `kind:` en líneas propias, en lugar de una tabla que la terminal partiría por la mitad.


:::warning
`show ip route` responde con la tabla de FRR. En un equipo que está descartando el tráfico, la ruta aparece **presente y correcta** ahí — porque quien reenvía es la FIB de VPP, y la respuesta de FRR no dice nada sobre si la ruta llegó allí.

Cuando el tráfico no pasa y la ruta parece correcta, use `show route verbose`: compara las dos y marca dónde discrepan.

:::

La columna VPP dice lo que VPP **tiene** — `forward`, `connected`, `local`, `neighbour`, `drop` o `absent` — y no sí/no. Un prefijo que VPP descarta a propósito y uno del que nunca oyó hablar son situaciones distintas, con causas distintas.

Las direcciones locales y las rutas por interfaces que VPP no posee — la de gestión, por ejemplo — **no** se marcan como discrepancia. Están en FRR y ausentes de la FIB correctamente y para siempre.

## Qué daemons corren

`zebra`, `mgmtd` y `staticd` se levantan siempre. `bgpd`, `ospfd`, `ospf6d` e `isisd` los habilita el instalador - el paquete de Debian los trae desactivados, y un equipo instalado sin esto ofrecía los protocolos en la VTY sin correr ninguno. `bfdd`, que corre las sesiones BFD, lo activa el propio contenedor de enrutamiento al levantarse, y por eso llega también por una actualización de corrección - pero solo a partir del próximo reboot.

`commit check` rechaza un `router <protocolo>` cuyo daemon no está arriba:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

El autotest de arranque informa cuáles están respondiendo.

## Drenar el equipo para mantenimiento: el bit de sobrecarga

Es el drenaje de IS-IS. Con él activado, el equipo les dice a todos que **no transiten por él**: lo que termina en él sigue siendo alcanzable, pero deja de ser camino de paso — que es lo que usted quiere antes de tocar un equipo en producción.

```
configure
 router isis HEXA
  set-overload-bit
  exit
 commit
```

`no set-overload-bit` lo quita. También acepta `set-overload-bit on-startup <0-86400>`, que lleva el bit durante esa cantidad de segundos después de que el protocolo se levanta — para que el equipo que acaba de reiniciar no atraiga tráfico de paso antes de haber convergido.

El modo de falla de esta función no es activarla: es **olvidarla activada**. Un equipo drenado funciona, atiende, responde a todo lo que usted pregunte, y no lleva el tráfico que debería — durante semanas, si nadie mira.

Por eso la verificación:

```
show isis adjacency
```

Si está activado, la pantalla dice `overload bit set`.


:::info
Esa línea se lee del **LSP que este equipo está inundando**, no de la configuración que pidió el bit. La diferencia es el punto: un drenaje reportado por las palabras que lo pidieron es reportado por una línea que puede no haber surtido efecto. Lo que afirma la pantalla es lo que están recibiendo los vecinos.

Del lado del vecino, el mismo hecho aparece en `show isis database`, en la última columna `ATT/P/OL` de la línea del LSP de este equipo: `OL` es el tercero de los tres, y vale `0/0/1` cuando el bit está activado.

:::

# Tres trampas de enrutamiento

## 1. La MTU heredada traba OSPF

El TAP de `linux_cp` viene con la MTU de la interfaz del dataplane: 1500, el valor por defecto del equipo desde la 0.152.1, o 9000 en un equipo instalado antes de ella. Una interfaz que hereda ese valor sin que el otro lado esté de acuerdo deja la adyacencia OSPF detenida en Exchange. Ajústela con `mtu` dentro del bloque `interface` — cambia la interfaz del dataplane **y** su TAP, juntos.

Vale igual para OSPFv3: también compara la MTU antes de cerrar la adyacencia, y se traba de la misma forma, sin ningún log que diga por qué. `commit check` avisa cuando las dos mitades de la interfaz discrepan; `ipv6 ospf6 mtu-ignore` es la salida cuando no se pueden igualar los dos lados.

## 2. IS-IS no va sobre IP

IS-IS corre directamente sobre el enlace, no sobre IP. Eso cambia lo que debe estar bien para que la adyacencia se levante, y un diagnóstico hecho por dirección IP no ve el problema.

## 3. El CGNAT comiéndose su propio plano de control


:::warning
**Si un pool público contiene una dirección de peering, la sesión BGP cae de forma intermitente sin nada obvio en ningún lugar.**

Las sesiones BGP y las adyacencias OSPF/IS-IS terminan en las direcciones **del propio equipo**. `bpa-out2in` corre en el arco `ip4-unicast`, antes de `ip4-lookup` y por lo tanto antes de que `ip4-local` decida que el paquete es local — es decir, ve primero el paquete de BGP.

:::

Dos defensas, ambas obligatorias en el producto:


1. La creación del pool **se rechaza** cuando el conjunto público contiene una dirección configurada en una interfaz local. El error nombra la dirección y la interfaz.
2. Una dirección configurada **después** del pool no hay forma de rechazarla, así que se reporta con nivel de error en `show logging` — el operador lee eso, no el stderr del proceso de VPP.

En la práctica, las direcciones de pool normalmente **no** son direcciones de interfaz: llegan al equipo por una ruta del upstream, no por configuración local.

# Interfaces

Las declaraciones de interfaz que importan para el enrutamiento — `mtu`, que cambia la interfaz del dataplane **y** su TAP juntos, `urpf strict|loose|off`, y las líneas de OSPF e IS-IS en el puerto — están con el resto del bloque en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg). uRPF en una interfaz interna es lo que impide que un origen falsificado sea traducido.


:::info
**Toda interfaz con un bloque** `**interface**` **existe para el enrutamiento con su propio nombre.** No hay línea que escribir: el par que ve el enrutamiento se crea solo. `linux-name` solo sirve para dar **otro** nombre. Un puerto que "está configurado y no habla con nadie" es otro asunto; el autotest de arranque dice qué puertos quedaron sin par, si alguno quedó.

:::

El resto de lo que reunía esta página tiene página propia:

| Página | Qué trae |
|--------|----------|
| [Sistema, SSH, hostname, DNS y cuentas de usuario](/s/wiki/doc/sistema-ssh-hostname-dns-y-cuentas-de-usuario-sABItp0rY8) | el sistema, el SSH, el nombre del equipo, el DNS y las cuentas de usuario |
| [SNMP y API de gestión en prismash](/s/wiki/doc/snmp-y-api-de-gestion-en-prismash-NRJVSns9ES) | el agente SNMP, la API gRPC y los certificados de cliente |
| [Listas de AS-path, de comunidad y route-maps](/s/wiki/doc/listas-de-as-path-de-comunidad-y-route-maps-qdetwbTrCg) | las listas de AS-path y de comunidad, y los route-maps |

# Vea también

* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) — lo que puede cambiar cada grupo
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — OSPF e IS-IS en el puerto, MTU, uRPF
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, `policy-options` y RPKI
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — lo que responde el agente SNMP
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — lo que la API ofrece a quien integra: roles, servicios, límites y health check
* [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC) — los modos y el árbol de comandos
