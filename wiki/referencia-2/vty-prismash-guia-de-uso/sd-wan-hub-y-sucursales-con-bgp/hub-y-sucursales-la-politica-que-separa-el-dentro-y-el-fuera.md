# Hub y sucursales: la política que separa el dentro y el fuera

Esta página trae la política de enrutamiento que usted escribe en todo equipo Prisma del SD-WAN. Impide que la red de dentro de los túneles y la red de los proveedores intercambien rutas.


:::info
**En pocas palabras:** cuatro políticas, dos para las sesiones de los túneles y dos para la sesión del proveedor. Todas terminan con `default-action reject`: lo que nadie previó se descarta.

:::

# Dentro y fuera: overlay y underlay

* El **overlay** es lo que va dentro de los túneles: las LANs de los sitios.
* El **underlay** es lo que está fuera: las direcciones de WAN, la ruta por defecto del proveedor, internet.

Ninguno de los dos puede llegar al otro. Dos ejemplos de lo que sale mal:

* una ruta hacia el propio extremo remoto de un túnel, aprendida por el túnel, hace que el túnel enrute hacia sí mismo;
* una ruta por defecto aprendida de una sucursal arrastra el tráfico de internet del hub hacia un túnel.

# La política

Escriba la misma política en cada equipo Prisma:

```
configure
 policy-options
  as-path LOCAL ^$
  prefix-list UNDERLAY
   0.0.0.0/0
   192.0.2.0/24
   exit
  policy-statement OVERLAY-IN
   term underlay
    from prefix-list UNDERLAY
    then reject
    exit
   term tunnels
    from route-filter 10.255.0.0/16 orlonger
    then reject
    exit
   term lans
    from route-filter 10.0.0.0/8 upto /24
    then accept
    exit
   default-action reject
   exit
  policy-statement OVERLAY-OUT
   term tunnels
    from route-filter 10.255.0.0/16 orlonger
    then reject
    exit
   term lans
    from route-filter 10.0.0.0/8 upto /24
    then accept
    exit
   default-action reject
   exit
  policy-statement UNDERLAY-IN
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action accept
   exit
  policy-statement UNDERLAY-OUT
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action reject
   exit
  exit
 commit
```

| Política | Aplicada | Qué garantiza |
|----------|----------|---------------|
| `OVERLAY-IN` | en las sesiones de los túneles, a la entrada | de un túnel, solo las LANs de los sitios: nunca una ruta por defecto, un prefijo de WAN ni una subred de túnel |
| `OVERLAY-OUT` | en las sesiones de los túneles, a la salida | hacia un túnel, el mismo conjunto y nada más |
| `UNDERLAY-IN` | en la sesión del proveedor, a la entrada | nada del espacio del overlay se toma de fuera |
| `UNDERLAY-OUT` | en la sesión del proveedor, a la salida | ningún prefijo del overlay se anuncia al proveedor |

`default-action reject` es lo que convierte esto en una garantía, y no en una lista de las fugas que alguien recordó: un prefijo que nadie previó se descarta.

**Ajústela a su red:**

* cambie `192.0.2.0/24` por sus prefijos de WAN y `10.0.0.0/8` por el espacio de su overlay;
* un hub que anuncia un prefijo público propio agrega al `UNDERLAY-OUT` un término que acepta exactamente ese prefijo.

# Qué cambia según el sitio

| Sitio | Término | Qué agregar | Por qué |
|-------|---------|-------------|---------|
| sucursal | `lans` de `OVERLAY-OUT` | `from as-path LOCAL` | la sucursal anuncia solo lo que ella origina (`^$` es un AS path vacío). Sin esto, una sucursal pasa las rutas de un hub al otro y se vuelve un camino entre los hubs, el camino por donde un túnel roto mandaría el tráfico |
| hub B | `lans` de `OVERLAY-OUT` | `set as-path-prepend 4200000002` | es lo que lo convierte en respaldo |


:::warning
**Escriba la política en todo equipo, de todos modos.** Donde la WAN está en una VRF propia (`tunnel underlay vrf`), las dos tablas ya están separadas y la política es una segunda guarda. Donde no puede estar (un túnel WireGuard no tiene VRF de underlay, y un hub con sesión BGP con el proveedor en la tabla principal), **la política es la única guarda**.

:::

# Próximo paso

[Hub y sucursales: configurar el hub y las sucursales](/s/wiki-es/doc/hub-y-sucursales-configurar-el-hub-y-las-sucursales-xvzAWyqg0Z)
