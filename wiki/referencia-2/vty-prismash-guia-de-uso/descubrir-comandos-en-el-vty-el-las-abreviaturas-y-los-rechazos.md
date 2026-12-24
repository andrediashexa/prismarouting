# Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos

Cómo el VTY ayuda a encontrar el comando correcto, y qué rechaza en el momento. Esta página forma parte de [VTY prismash — guía de uso](/s/wiki/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC).

## Descubrir comandos

Dos herramientas, siempre disponibles:

* **TAB** completa el comando o lista las opciones posibles en el punto en que usted está.
* `**?**` muestra las opciones válidas en ese punto, cada una con su descripción.

Y donde el árbol espera un **nombre**, ambos completan con lo que el equipo realmente tiene:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Debajo de la sugerencia aparece una nota que indica qué nombres **crean** una interfaz: `<padre>.<tag>` crea una subinterfaz VLAN, `loop<n>` un loopback y `ae<n>` un bundle LACP. Cualquier otro nombre que el equipo no tenga se rechaza en el `commit`.

Las interfaces vienen del dataplane, con su estado. El `local0` y el TAP de cada par con Linux quedan fuera de la lista: no son interfaces que se configuren. Los pools, las cuentas y los usuarios SNMP vienen de la **candidata** — por lo tanto completan lo que usted está editando, no solo lo que ya se hizo commit.

Una fuente que no puede responder simplemente no ofrece nada y deja la sugerencia en su lugar: una VTY que se vuelve inútil cuando el dataplane cae es una VTY que no sirve para repararlo.

Ambas son contextuales: dentro de un pool, `?` lista los campos del pool, no los comandos globales.

### Quitar lo que está configurado: `no` + TAB

Después del `no`, el TAB completa **lo que está configurado ahí**, palabra por palabra, y el valor viene completo — quitar es escribir exactamente lo que existe, y es ahí donde la completación más ayuda:

* dentro de una interfaz, `no ipv4 address <TAB>` inserta la dirección que tiene;
* en `router bgp`, `no neighbor <TAB>` ofrece la sesión configurada; `no neighbor X` quita el vecino y todas sus líneas, incluidas las de las address-families (un peer-group que todavía tiene miembros se rechaza, con los miembros nombrados);
* en un pool, `no prefix-outside <TAB>` ofrece su prefijo;
* `no user <TAB>` lista las cuentas.

Lo que el equipo se niega a quitar no se ofrece: un puerto físico, la cuenta `root`, la VRF del backplane, y el `no hostname` nunca lleva el nombre.

### Palabras opcionales y el fin del comando: `<Enter>`

Después de un argumento posicional, las palabras opcionales se completan una a una. En una ruta estática, una vez escrito el next-hop, aparecen `distance`, `tag` y `description` (`d<TAB>` completa); la que ya está en la línea desaparece de la lista; después de la palabra clave viene la sugerencia de su valor (`<1-255>`). Lo mismo vale para BGP (`network`, `aggregate-address`, `maximum-prefix`), OSPF, IS-IS, route-map y para el `logging` del CGNAT.

Cuando el comando ya está completo, el `?` y el TAB doble muestran una línea `<Enter>` — junto con las opcionales, si las hay:

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

El mensaje "(no known options here; the command is passed to FRR)" queda solo para lo que la VTY de verdad no conoce.

### Direcciones

El next-hop de una ruta estática se completa con los vecinos que el dataplane resolvió, los vecinos BGP y los next-hops que otras rutas ya usan — solo los que están en una red de alguna interfaz — además de `blackhole`, `reject` y `Null0`. El `listen-address` de `ssh`, `snmp` y `api` se completa con las direcciones del propio equipo. Donde no hay nada que ofrecer, la sugerencia muestra el formato: `<A.B.C.D/M>`, `<X:X::X:X/M>`, `<A.B.C.D|X:X::X:X>`.

## Abreviaturas

No es necesario escribir la palabra completa. **Cualquier abreviatura que corresponda a una única declaración vale por la declaración completa** — el equipo completa por usted antes de leer la línea:

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

es exactamente lo mismo que `interface enp1s0`, `no shutdown`, `description uplink da transito` y `mtu 9000`. Las palabras válidas son las mismas que el `?` y el TAB ofrecen en ese punto, así que lo que el equipo acepta y lo que ofrece nunca discrepan.

**Lo que se guarda es siempre la forma completa.** `show this`, `show configuration` y el archivo que graba `save` nunca muestran `no shut`: `mt 9000` aparece como `mtu 9000`, y una interfaz encendida con `no shut` simplemente deja de tener la línea `shutdown` - el equipo solo escribe `shutdown` cuando la interfaz está apagada. La abreviatura existe para sus dedos, no para el archivo.

### Una abreviatura ambigua se rechaza, con los candidatos

```
prisma# [edit interface enp1s0] i 1
error: an ambiguous abbreviation
    'i' begins 4 statements here: ip, ipv4, ipv6, isis
    type enough of one to tell them apart, or '?' to read what each does
```

El equipo no elige por usted. `ipv address 10.0.0.1/24` también se rechaza: son dos familias de direcciones, y adivinar pondría la dirección en la equivocada.

### Lo que **no** se abrevia

* **Nombres que son suyos**, y no del equipo: el nombre de una interfaz, de un pool, de una cuenta. `show interface Te` busca una interfaz llamada `Te`; no se convierte en `show interface terse`.
* **Las declaraciones de FRR** dentro de un bloque de enrutamiento (`router bgp`, `route-map`, `router ospf`). Ahí vale la sintaxis completa de FRR, y esta VTY modela solo una parte de ella — abreviar contra un modelo parcial cambiaría una declaración que el enrutamiento iba a ejecutar por otra. Dentro de `interface`, en cambio, la abreviatura vale: `no shut` es `no shutdown`, y `bandwidth`, `link-detect` y las demás palabras de FRR siguen intactas hacia él.
* **Las declaraciones dentro de un pool, de una cuenta (**`**user**`**) y de un usuario SNMP (**`**snmp-user**`**).** En esos tres bloques la palabra va completa.
* **Un archivo de configuración** editado a mano. El archivo se lee en cada arranque, sin nadie mirando, y una abreviatura ahí se rechaza con la lista de lo que la interfaz entiende. Grabe siempre la palabra completa — es lo que hace `save`.

## Un nombre de interfaz que no existe se rechaza

```
error: interface enp2s1: this box has no such interface
    it has: enp1s0, enp2s0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

`interface enp2s1` — un error de tipeo de `enp2s0` — pasaría el commit limpio, aparecería en la configuración vigente y no haría nada. El rechazo sale en el `commit` y en el `commit check`, y **lista lo que el equipo tiene**, porque ya lo sabe: es la misma fuente de donde viene la completación, y quien recibe solo un "no" tiene que ir a buscar.

Vale para **cualquier** bloque `interface` con cualquier declaración adentro — dirección, MTU, descripción, lado del CGNAT, VRRP, una línea de OSPF — y para el `interface <nombre> inside|outside` que el nivel `cgnat` todavía acepta.

Una placa que Linux tiene y el dataplane todavía no tomó recibe otro rechazo, porque el motivo es otro: `the dataplane does not hold this card`. La placa aparece en `show hardware`, y el dataplane solo toma placas cuando inicia — `system dataplane restart` es lo que se la entrega, sin reiniciar el equipo.

Las excepciones son los nombres que **crean** una interfaz: `interface loop<n>`, `interface ae<n>` e `interface <padre>.<tag>`, cuyo padre debe existir. Están en la página de configuración de interfaz.


:::info
Una interfaz de `linux_cp` responde a **más de un nombre** cuando el `linux-name` es otro — el del dataplane (`enp1s0`) y el de Linux (`vppwan0`). Ambos se aceptan, porque ambos son reales y FRR usa el segundo. Una placa sin `linux-name` se llama `enp1s0` en ambos lados.

:::


:::warning
En el arranque es diferente: una placa que el archivo guardado nombra y que el dataplane no tiene **no** tira el archivo. El equipo aplica todo lo que no depende de ella y deja esperando solo lo que depende — el bloque de la placa, las subinterfaces, las líneas de enrutamiento que la nombran —, avisa en la consola y lista lo que quedó afuera en `show configuration pending`. Una línea que la VTY no logra leer, esa sí, hace que el archivo se rechace **completo**: aplicar la mitad de un archivo deja al equipo sosteniendo la mitad de él.

Con el dataplane inalcanzable, la verificación de nombres se **omite, no se reprueba**: una VTY que no puede hacer commit mientras el dataplane está caído es una VTY que no sirve para repararlo.

:::

## Una línea de FRR se verifica en el momento en que se escribe

Dentro de un bloque de enrutamiento, y en la raíz para las líneas que van a FRR, la línea se entrega al propio FRR para su verificación **antes** de ir a la candidata. Una línea que él no acepta se rechaza en el prompt, con su respuesta, y no se guarda nada:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

Es la gramática completa de FRR, y funciona incluso con el daemon del protocolo detenido. Un bloque que FRR rechaza no se abre. Si no se pudo consultar a FRR, la línea se guarda y el prompt indica que no fue verificada; el `commit` la verifica de nuevo.

## Lo que ofrece el `?`

Dentro de un bloque, solo lo que vale ahí:

```
prisma# [edit interface enp1s0] ?
  cgnat        this interface's side of the CGNAT
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

Seis de esas líneas no son declaraciones: `top`, `up`, `ping`, `traceroute`, `mtr` y `replace` son **palabras que tiene todo nivel del modo de configuración**, y aparecen en todos ellos. `rename` aparece solo donde hay algo que renombrar a partir de ahí — en la raíz, en `nat`, en `cgnat` y `nat64`, dentro de `router bgp`. En la raíz del modo de configuración, `top` y `up` quedan fuera de la lista — no hay nivel superior, y el equipo rechaza ambas ahí.

En un puerto, `member`, `lacp` y `load-balance` no aparecen: son declaraciones de un bundle `ae<n>`, y es solo ahí donde el `?` las ofrece.

Los bloques de enrutamiento que modela esta VTY — `router bgp` y su familia de direcciones, `router ospf`, `router ospf6`, `router isis`, `route-map`, `rpki` y `router static` — ofrecen las declaraciones modeladas, con sus argumentos. Un bloque de FRR que ella no modela (`vrf`, `key chain` y otros) ofrece `exit` y las palabras de todo nivel; ahí vale la sintaxis de FRR, verificada por él en el momento en que usted escribe.

Donde el árbol espera un **nombre**, quien responde es el equipo: las interfaces vienen del dataplane con su estado, y los pools, las cuentas, los usuarios SNMP, las prefix-lists, las route-maps, los vecinos y los peer groups vienen de la **candidata** — completan lo que se está editando, no solo lo que ya se hizo commit.

La completación **ignora mayúsculas y minúsculas** e inserta siempre la forma de la máquina: `ENS19` y `Ens19` se completan como `enp2s0`.


:::info
Una fuente que no responde — el dataplane caído, por ejemplo — no ofrece nada y deja la sugerencia `<interface>` en su lugar. Una VTY que queda inutilizable cuando el dataplane cae es una VTY que no sirve para repararlo.

:::

El prompt nombra dónde está usted, incluso en qué pool o en qué interfaz: `[edit interface enp2s0]`. Sin eso, una declaración escrita un bloque después del pretendido cae en la interfaz equivocada, sin advertencia.

# Ver también

* [VTY prismash — guía de uso](/s/wiki/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC) — la página que reúne este tema
