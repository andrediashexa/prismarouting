# Dos upstreams en BGP, uno primario y uno de reserva

Un proveedor con dos enlaces de tránsito: el tráfico de los suscriptores sale por el primario y, si este se cae, pasa solo al de reserva. El pool público se anuncia a los dos, con el camino por el de reserva más largo para que internet prefiera el primario en el retorno.

## Lo que usted va a armar

```mermaid
flowchart LR
    S["Suscriptores<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>AS 65000<br/>pool 203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| A["Upstream A · AS 64500<br/>primario"]
    B -->|"enp3s0 · outside<br/>192.0.2.2/30"| R["Upstream B · AS 64501<br/>reserva"]
    A --> I["Internet"]
    R --> I
```

La salida elige el camino por la preferencia local: lo que viene del upstream A entra con 200, lo que viene del B con 100, y gana el mayor. La entrada elige por la longitud del camino: al upstream B el pool se anuncia con el AS 65000 repetido tres veces, e internet solo pasa a usarlo si el camino por el A deja de existir.

## La configuración completa

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream-a
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
interface enp3s0
 description upstream-b
 ipv4 address 192.0.2.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   policy interleaved
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
ip prefix-list POOL seq 10 permit 203.0.113.0/28
route-map A-ENTRADA permit 10
 set local-preference 200
 exit
route-map B-ENTRADA permit 10
 set local-preference 100
 exit
route-map A-SAIDA permit 10
 match ip address prefix-list POOL
 exit
route-map B-SAIDA permit 10
 match ip address prefix-list POOL
 set as-path prepend 65000 65000 65000
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 192.0.2.1 remote-as 64501
 address-family ipv4 unicast
  network 203.0.113.0/28
  neighbor 198.51.100.1 route-map A-ENTRADA in
  neighbor 198.51.100.1 route-map A-SAIDA out
  neighbor 198.51.100.1 maximum-prefix 10000
  neighbor 192.0.2.1 route-map B-ENTRADA in
  neighbor 192.0.2.1 route-map B-SAIDA out
  neighbor 192.0.2.1 maximum-prefix 10000
 exit-address-family
 exit
```

No hay ruta default estática: viene de los dos vecinos, y gana la de preferencia local 200. Si su upstream no envía la default, pídala, o agregue `0.0.0.0/0 next-hop <dirección del upstream>` en `router static`.

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp2s0`, `enp3s0` | las placas de los dos enlaces | las dos llevan `cgnat outside`; la placa de gestión nunca entra en el CGNAT |
| `198.51.100.0/30`, `192.0.2.0/30` | la dirección de cada enlace | `.1` es el upstream y `.2` es el equipo |
| `65000`, `64500`, `64501` | su AS y el de cada upstream |         |
| `203.0.113.0/28` | su prefijo público | una dirección de documentación no sale a internet |
| `local-preference 200` / `100` | cuál enlace es el primario | gana el mayor |
| tres repeticiones del AS | cuánto más largo el camino por el de reserva | tres suelen bastar; más que eso solo arriesga el filtro del upstream |


:::warning
**Quien manda en lo que sale es el upstream, no su equipo.** El prefijo anunciado tiene que ser suyo y de un tamaño que el upstream acepte (un `/24` o mayor suele pasar; un `/28`, casi nunca, en la internet pública). En producción anuncie el bloque agregado que usted tiene registrado, y no solo el pedazo del pool.

:::

## Cómo aplicar


1. `configure` y pegue el bloque entero.
2. `commit check`, después `commit`. Con acceso remoto, `commit confirmed 5`.
3. `save` graba en disco.

# Cómo comprobar

```
prisma> show interface terse
prisma> show cgnat pool
```

* `show interface terse` muestra las tres placas `up`, con las direcciones.
* `show cgnat pool` lista el pool `residencial`, en modo determinístico.
* El estado de las dos sesiones BGP y la tabla de rutas están en [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx), con los comandos `show` de enrutamiento.


:::success
Las dos sesiones BGP están establecidas, la ruta default usada es la del upstream A, y al tumbar el enlace A el tráfico de los suscriptores pasa al B.

:::

# Ver también

* [CGNAT determinístico con un upstream en BGP](/s/wiki/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE) — el mismo escenario con un solo enlace
* [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, políticas y filtros
* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool
