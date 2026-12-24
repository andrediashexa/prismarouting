# policy-options: dónde se aplica una política y cómo comprobarla

Dónde se aplica una política, y cómo comprobarla con `show policy` y `test policy`. Esta página forma parte de [Política de enrutamiento (policy-options)](/s/wiki/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).

# Dónde se aplica una política

## En un vecino BGP: `import` y `export`

Dentro del `router bgp`, en la familia de direcciones, por vecino o por peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

| Comando | Qué hace |
|---------|----------|
| `neighbor <vecino> import <política>` | la política filtra y modifica lo que llega de ese vecino |
| `neighbor <vecino> export <política>` | la política filtra y modifica lo que se le anuncia |

### Una cadena de políticas

En lugar de una política, una lista entre corchetes: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`. La ruta pasa por las políticas en orden; la primera que acepta o rechaza decide, y `then next policy` pasa la ruta adelante con lo que el term cambió. Lo mismo vale para `export [ ... ]` en OSPF e IS-IS. Una política no puede aparecer dos veces en la misma cadena.

La política tiene que existir: `import` o `export` de un nombre que ningún `policy-statement` tiene se rechaza en el prompt. En un vecino BGP las rutas son de BGP, así que un term con `from protocol` que no incluya `bgp` no se aplica allí.

En la configuración vigente el vecino aparece con la `route-map` a la que se tradujo la política: `neighbor 10.0.0.2 route-map PO-SAIDA-OUT out`, o `PO-BOGONS+CLIENTES-IN` para una cadena. Todos los nombres que empiezan por `PO-` son de esa traducción, y una `route-map` o lista escrita a mano con ese inicio se rechaza.

## En un IGP: `export <política>`

Dentro del `router ospf` o del `router isis <nombre>`, `export <política>` redistribuye al protocolo lo que la política acepta, y solo eso:

```
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

| Comando | Dónde | Qué hace |
|---------|-------|----------|
| `export <política>` | `router ospf` | redistribuye a OSPF lo que la política acepta, proveniente de `bgp`, `direct`, `kernel`, `static` o `isis` |
| `export <política>` | `router isis <nombre>` | lo mismo para IS-IS, proveniente de `bgp`, `direct`, `kernel`, `static` u `ospf`, en IPv4 e IPv6 y en los dos niveles |
| `no export <política>` | en ambos | deshace la exportación |

`from protocol` es lo que elige de dónde vino la ruta; un term sin `from protocol` vale para cualquier origen. La exportación cubre todos los orígenes desde el principio, así que un term agregado después vale sin escribir el `export` de nuevo.

El `router ospf6` no tiene `export`.

## En BGP, además del vecino

Dentro del `router bgp`, en la familia de direcciones:

| Comando | Qué hace |
|---------|----------|
| `neighbor <vecino> default-originate policy <política>` | anuncia la ruta default al vecino mientras haya en la tabla de BGP una ruta que la política acepte. Los `set` de la política van en la default |
| `network <prefijo> policy <política>` | origina el prefijo con los `set` de la política; si ella rechaza, el prefijo no se anuncia |
| `aggregate-address <prefijo> [summary-only] [policy <política>] [suppress-policy <política>]` | origina el agregado. `policy` da los `set` del agregado; `suppress-policy` retiene las rutas más específicas que ella acepta y deja pasar las demás. `summary-only` retiene todas, y por eso no va junto con `suppress-policy` |
| `neighbor <vecino> advertise <política> exist <condición>` | anuncia lo que la primera política acepta solo mientras exista en la tabla una ruta que la condición acepte |
| `neighbor <vecino> advertise <política> non-exist <condición>` | lo contrario: anuncia solo mientras **no** exista. Es el anuncio de respaldo |
| `table-policy <política>` | decide cuáles de las mejores rutas de BGP van a la tabla de enrutamiento y al reenvío. La ruta rechazada sigue en BGP y se sigue anunciando; solo no se instala. Acepta `set metric` y `set next-hop` |

BGP verifica la condición del `advertise` cada 60 segundos. Para menos, `bgp conditional-advertisement timer <segundos>` en el `router bgp`.

## En la tabla de enrutamiento: `fib-policy`

En `[edit]`, una política por protocolo decide lo que entra en la tabla de reenvío, después de que el protocolo eligió la ruta:

```
prisma# [edit] fib-policy ospf SO-O-QUE-SERVE
```

| Comando | Qué hace |
|---------|----------|
| `fib-policy bgp\|ospf\|isis\|static <política>` | la ruta que la política rechaza no se instala: el protocolo la conserva, pero el tráfico no la sigue. `set src <dirección>` le da a la ruta instalada la dirección de origen |
| `no fib-policy <protocolo> <política>` | deshace  |

Así se filtra lo que OSPF e IS-IS instalan: el enrutamiento no tiene filtro de entrada dentro de esos protocolos. Vale para IPv4 e IPv6. Una `fib-policy` solo acepta `set src`, y nada que solo tenga BGP.

## El default de OSPF e IS-IS

| Comando | Dónde | Qué hace |
|---------|-------|----------|
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <política>` | `router ospf` | sin `always`, origina la default mientras haya una ruta que la política acepte, entre las que OSPF redistribuye. Con `always`, siempre, con los `set` de la política |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <política>` | `router isis <nombre>` | la política se aplica a la propia ruta default: si la acepta, la default se origina con sus `set`; si la rechaza, no |

Aquí el protocolo elige las rutas que mira, y `from protocol` se rechaza.

## Entre VRF: `vrf-import`

Dentro del `router bgp <asn> vrf <vrf>` (o del `router bgp <asn>`, que es la tabla default), en la familia de direcciones, la VRF importa las rutas de BGP de otra VRF, o de la tabla default, mediante la política:

```
router bgp 65000 vrf red
 address-family ipv4 unicast
  vrf-import svc policy LEAK
  vrf-import default policy LEAK
 exit-address-family
 exit
```

| Comando | Qué hace |
|---------|----------|
| `vrf-import <vrf>\|default policy <política>` | la VRF recibe las rutas que la política acepta, con sus `set`. Lo que ningún term aceptó queda fuera |
| `vrf-import <vrf>\|default` | importa todo, sin política, en una familia que todavía no tiene política |
| `no vrf-import <vrf>\|default` | deshace; la política sale junto con la última importación de la familia |

**Una política por familia de direcciones.** El enrutamiento aplica la misma política a todas las VRF que importa una familia, así que una segunda política en la misma familia se rechaza, y también una importación sin política en una familia que ya tiene una. Para tratar cada origen de una forma distinta, use `from source-vrf` en los terms. Vale para IPv4 e IPv6, cada familia con la suya.

En una importación la política acepta `set local-preference`, `set community`, `set large-community`, `set med`, `set metric`, `set origin` y `set weight`. El siguiente salto es el de la VRF de origen, y es por él que va el tráfico: `set next-hop` se rechaza, y también `set extended-community`, porque los route targets son lo que el propio enrutamiento usa para importar. `from neighbor` se rechaza: la ruta importada viene de una VRF, no de un vecino, y quien dice cuál es la VRF es `from source-vrf`.

No hay `rd` ni `route-target` que configurar: el enrutamiento los elige por sí solo para este tipo de importación.

**La VRF de Linux viene de** `**vrf <nombre> table <n>**`**.** La VRF del enrutamiento necesita una VRF de Linux con el mismo nombre; declárela con `vrf red table 10`, en la misma tabla del `vrf 10` de sus interfaces (vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)).

**La subred conectada de una VRF también cruza.** Cuando la VRF de origen tiene `redistribute connected` y la otra la importa, el enrutamiento instala esa ruta en Linux apuntando a la propia VRF de origen, sin siguiente salto. Desde la 0.149.0 el equipo lleva esa ruta al dataplane por su cuenta: la VRF que importa pasa a buscar el destino en la tabla de la VRF de origen. No hay nada que configurar; cada ruta llevada aparece una vez en el journal, con el nombre de las VRF:

```
prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed
```

Sale sola cuando se deshace la importación, y vuelve sola después de un reinicio del dataplane. Hasta la 0.148.16 la ruta existía en BGP y en Linux, pero no en el dataplane, y un host de la subred conectada no era alcanzable desde la otra VRF.

La `prisma-bp`, y cualquier VRF cuyo nombre empiece por `prisma-`, es del propio equipo: ninguna ruta entra ni sale de ella, ni por `vrf-import` ni por el `import vrf` del enrutamiento escrito a mano.

Una ruta estática puede llevar tag: `<prefijo> next-hop <destino> tag <n>` en el `router static`, y `from tag <n>` coincide con ella. Es la forma de marcar una estática para un `export` o para una condición.

# Verificar: `show policy` y `test policy`

| Comando | Modo | Qué muestra |
|---------|------|-------------|
| `show policy` | operativo y configuración | cada política, cuántos terms tiene y dónde la aplica el enrutamiento vigente |
| `show policy <política>` | operativo y configuración | lo mismo, con los terms tal como se escribieron y, en cada lugar donde se aplica, cuántas rutas coincidieron con cada term |
| `test policy <política> <prefijo>` | operativo | qué hace la política con una ruta para ese prefijo, term por term |
| `test policy <política> route <prefijo> ... [at <uso>]` | operativo | lo mismo para una ruta que usted describe (communities, AS-path, vecino, MED y el resto), en el lugar donde se usa la política, con la ruta después de los `set` |
| `test policy <política> rib <prefijo> ... [at <uso>]` | operativo | lo mismo para la ruta que tiene el equipo |
| `show policy route <prefijo> [vrf <nombre>]` | operativo y configuración | qué política decidió una ruta que tiene el equipo, en cada lugar por donde pasó, junto a lo que hizo el enrutamiento |

En el modo operativo ambos leen la política aplicada. En modo de configuración, `show policy` lee la candidata, lo que usted está escribiendo y todavía no aplicó.

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

Los demás lugares aparecen de la misma forma: `neighbor 10.0.0.2 default-originate`, `network 10.40.0.0/24`, `aggregate-address 10.30.0.0/16 policy` o `suppress-policy`, `neighbor 10.0.0.2 advertise` y, para la condición, `neighbor 10.0.0.2 advertise non-exist`, `table-policy`, `fib-policy static`, `ospf default-information`, `vrf-import`.

Una política escrita y todavía no usada en ningún lugar dice `applied: nowhere in the running routing`. Una política en una cadena aparece con la cadena completa: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`. El `default-action`, cuando existe, aparece antes de los terms.

`test policy` recorre los terms en orden y se detiene en el que decide:

```
prisma> test policy SAIDA 203.0.113.0/24
  term 10: accept (set as-path-prepend 65000 65000)
      matches
result: accept (set as-path-prepend 65000 65000), by term 10
```

La prueba parte solo del prefijo. `from family` lo responde por el prefijo. Una condición que el prefijo solo no responde (community, large o extended community, as-path, protocolo, tag, métrica, vecino, origin, preferencia local, siguiente salto, validación RPKI, VRF de origen, política llamada) no se adivina: el term aparece como "decide, si la ruta tiene eso", y la prueba sigue como si no lo tuviera, para que usted vea los dos caminos. Un term con `then next policy` termina la prueba con `result: next policy, by term <term>`. Una política con `default-action` termina con `result: reject, by the policy's default-action` (o `accept`). Cuando ningún term decide y no hay `default-action`, la respuesta da los dos comportamientos por defecto:

```
prisma> test policy SAIDA 198.51.100.0/24
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: if the route's community match: reject
      the prefix alone does not say
result: no term decided it
    on a BGP neighbor that is accepted; exported into OSPF or IS-IS it is not
    as a network, aggregate-address, table or FIB policy it is accepted; as the
    routes an origination, a suppression or a conditional advertisement waits
    for, it is not
    imported into a VRF, by vrf-import, it is not
```

# Ver también

* [Política de enrutamiento (policy-options)](/s/wiki/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — la página que reúne este tema
