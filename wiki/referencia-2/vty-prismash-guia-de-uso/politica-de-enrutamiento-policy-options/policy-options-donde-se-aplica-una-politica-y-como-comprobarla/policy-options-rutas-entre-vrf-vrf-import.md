# policy-options: rutas entre VRF (vrf-import)

Esta página muestra cómo una VRF recibe rutas de otra VRF, o de la tabla default, filtradas por una política. Una **VRF** es una tabla de rutas separada dentro del mismo equipo, como un enrutador virtual para un cliente o un servicio.


:::info
**En pocas palabras:** `vrf-import <vrf> policy <política>` dentro del `router bgp ... vrf <nombre>`. Solo entra lo que un term aceptó. Una política por familia de direcciones; para tratar cada origen de una forma distinta, use `from source-vrf`.

:::

# Un ejemplo comentado

Dentro del `router bgp <asn> vrf <vrf>` (o del `router bgp <asn>`, que es la tabla default), en la familia de direcciones:

```
router bgp 65000 vrf red
 address-family ipv4 unicast
  vrf-import svc policy LEAK
  vrf-import default policy LEAK
 exit-address-family
 exit
```

La VRF `red` pasa a recibir las rutas BGP de la VRF `svc` y de la tabla default que la política `LEAK` acepta, con sus `set`.

# Los comandos

| Comando | Qué hace |
|---------|----------|
| `vrf-import <vrf>\|default policy <política>` | La VRF recibe las rutas que la política acepta, con sus `set`. Lo que ningún term aceptó queda fuera. |
| `vrf-import <vrf>\|default` | Importa todo, sin política, en una familia que todavía no tiene política. |
| `no vrf-import <vrf>\|default` | Deshace. La política sale junto con la última importación de la familia. |

# Reglas

**Una política por familia de direcciones.** El enrutamiento aplica la misma política a todas las VRF que importa una familia. Por eso se rechaza una segunda política en la misma familia, y también una importación sin política en una familia que ya tiene una. Para tratar cada origen de una forma distinta, use `from source-vrf` en los terms. Vale para IPv4 e IPv6, cada familia con la suya.

**Qué puede cambiar la política.**

* Acepta: `set local-preference`, `set community`, `set large-community`, `set med`, `set metric`, `set origin` y `set weight`.
* Rechaza `set next-hop`: el siguiente salto es el de la VRF de origen, y es por él que va el tráfico.
* Rechaza `set extended-community`: los route targets son lo que el propio enrutamiento usa para importar.
* Rechaza `from neighbor`: la ruta importada viene de una VRF, no de un vecino; quien dice cuál es la VRF es `from source-vrf`.

**Nada de** `**rd**` **ni** `**route-target**`**.** El enrutamiento los elige por sí solo para este tipo de importación.

**La VRF de Linux viene de** `**vrf <nombre> table <n>**`**.** La VRF del enrutamiento necesita una VRF de Linux con el mismo nombre. Declárela con `vrf red table 10`, en la misma tabla del `vrf 10` de sus interfaces (vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)).

**Las VRF del propio equipo.** La `prisma-bp`, y cualquier VRF cuyo nombre empiece por `prisma-`, es del propio equipo: ninguna ruta entra ni sale de ella, ni por `vrf-import` ni por el `import vrf` del enrutamiento escrito a mano.

# La subred conectada también cruza

Cuando la VRF de origen tiene `redistribute connected` y la otra la importa, el enrutamiento instala esa ruta en Linux apuntando a la propia VRF de origen, sin siguiente salto. Desde la 0.149.0, el equipo lleva esa ruta al dataplane por su cuenta: la VRF que importa pasa a buscar el destino en la tabla de la VRF de origen.

No hay nada que configurar. Cada ruta llevada aparece una vez en el journal, con el nombre de las VRF:

```
prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed
```

Sale sola cuando se deshace la importación, y vuelve sola después de un reinicio del dataplane.


:::info
Hasta la 0.148.16, la ruta existía en BGP y en Linux, pero no en el dataplane, y un host de la subred conectada no era alcanzable desde la otra VRF.

:::

# Cómo saber si salió bien

* `show policy` muestra `vrf-import` en la línea `applied:` de la política.
* `test policy <política> rib <prefijo> vrf <origen> at vrf-import` simula la importación de una ruta que tiene el equipo (vea [policy-options: simular con test policy](/s/wiki-es/doc/policy-options-simular-con-test-policy-QTZFaGnKQ4)).

# Ver también

* [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) — la página que reúne este tema
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — BGP en una VRF
