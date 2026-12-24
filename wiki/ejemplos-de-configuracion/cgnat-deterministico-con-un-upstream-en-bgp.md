# CGNAT determinístico con un upstream en BGP

Un proveedor pequeño con suscriptores en `100.64.0.0/22`, un bloque público `/28` y un upstream que habla BGP. El bloque de cada suscriptor sale de una fórmula, así que el equipo no necesita grabar ningún registro de asignación.

## Lo que usted va a armar

```mermaid
flowchart LR
    S["Suscriptores<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>pool residencial<br/>203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream · AS 64500<br/>198.51.100.1"]
    U --> I["Internet"]
```

El equipo tiene dos placas: una orientada hacia los suscriptores y otra hacia el upstream. La ruta default apunta al upstream, y el propio equipo anuncia el pool `203.0.113.0/28` en BGP, para que la respuesta sepa volver.

## La configuración completa

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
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
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/28
 exit-address-family
 exit
```

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp1s0`, `enp2s0` | los nombres de sus placas (`show interface terse`) | **la placa de gestión nunca entra en el CGNAT**, ni como `inside` ni como `outside` |
| `100.64.0.0/22`, `100.64.0.1/22` | la red que su BNG u OLT entrega a los suscriptores, y el gateway de ellos | `100.64.0.0/10` es el espacio reservado para eso |
| `203.0.113.0/28` | su prefijo público, que **no** puede estar configurado en ninguna placa | `203.0.113.0/28` es una dirección de documentación: no sale a internet |
| `198.51.100.0/30` | el enlace con su upstream | `.1` es el upstream y `.2` es el equipo |
| `65000`, `64500` | su AS y el del upstream | el `maximum-prefix` protege al equipo de un vecino que filtra la tabla completa |
| `block-size 512` | puertos por suscriptor, potencia de dos | 512 atiende el uso residencial común; la cuenta de cuántas direcciones necesita está en [¿Cuánta máquina y cuánta IP necesito?](/s/wiki/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg) |

Si el upstream no habla BGP y prefiere una ruta estática para el pool, quite el bloque `router bgp` y la ruta `blackhole`: pídale una ruta para `203.0.113.0/28` con próximo salto `198.51.100.2`.

## Cómo aplicar


1. Entre en modo de configuración con `configure` y pegue el bloque entero. Las líneas que empiezan con `!` son comentario.
2. `commit check` valida sin aplicar y dice qué cambiaría.
3. `commit` aplica. Si está trabajando a distancia, `commit confirmed 5` se deshace solo en 5 minutos si usted no confirma.
4. `save` graba en disco. Sin él, la configuración desaparece en el próximo arranque.

# Cómo comprobar

```
prisma> show cgnat pool
prisma> show cgnat subscriber 100.64.0.5
prisma> show interface terse
```

* `show cgnat pool` lista el pool `residencial`, en modo determinístico.
* `show cgnat subscriber 100.64.0.5` devuelve la dirección pública y el rango de puertos de ese suscriptor. Si responde `not inside any configured pool`, ningún `inside` cubre esa dirección.
* `show interface terse` muestra `up` y `up` en las dos placas, con las direcciones.


:::success
El suscriptor de prueba recibe una dirección pública dentro de `203.0.113.0/28` y un rango de 512 puertos, y la sesión BGP con el upstream está establecida.

:::

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — este ejemplo, paso a paso, con la pantalla que muestra el equipo en cada uno
* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool
* [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, políticas y qué más acepta BGP
