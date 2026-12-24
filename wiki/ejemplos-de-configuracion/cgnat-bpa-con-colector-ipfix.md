# CGNAT BPA con colector IPFIX

Un proveedor con más suscriptores que direcciones públicas: el pool entrega bloques de puertos bajo demanda y cada asignación se exporta a un colector, que es la prueba de quién usaba qué puerto.

## Lo que usted va a armar

```mermaid
flowchart LR
    S["Suscriptores<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>pool dinámico<br/>203.0.113.0/29"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    B -.->|"IPFIX · UDP"| C["Colector<br/>192.0.2.50"]
    U --> I["Internet"]
```

Cada suscriptor empieza con 64 puertos y recibe otro bloque solo cuando llena el que tiene, hasta 8 bloques (512 puertos). Los bloques libres vuelven al pool, y por eso 8 direcciones públicas atienden 1.022 suscriptores.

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
  logging udp 192.0.2.50 src 198.51.100.2
  logging enable
  pool dinamico
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/29
   block-size 64
   max-blocks 8
   ports 1024 65535
   policy interleaved
   mode bpa
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/29 next-hop blackhole description pool dinamico
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/29
 exit-address-family
 exit
```

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `192.0.2.50`  | la dirección de su colector IPFIX | tiene que ser alcanzable desde el equipo; `src` es la dirección del equipo que el colector ve, y es obligatoria |
| `203.0.113.0/29` | su prefijo público | `203.0.113.0/29` es una dirección de documentación |
| `block-size 64`, `max-blocks 8` | el piso y el techo de puertos por suscriptor | el suscriptor va de 64 a 512 puertos; por debajo de 256 puertos fijos, las aplicaciones con muchas conexiones empiezan a toparse con el límite |
| `interface`, redes, AS | como en el [ejemplo determinístico](/s/wiki/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE) | la placa de gestión nunca entra en el CGNAT |


:::warning
**Sin colector, una orden judicial queda sin respuesta.** En el modo `bpa` el equipo decide en el momento qué bloque recibe cada suscriptor, y el registro exportado es la única prueba. El `commit` **no** avisa si la exportación no está configurada: un pool `bpa` sin ella se acepta en silencio.

:::

En lugar de UDP, el transporte TCP (`logging tcp <ip-del-colector>`, dentro de `cgnat`) evita perder registros cuando el colector se cae.

## Cómo aplicar


1. Entre en modo de configuración con `configure` y pegue el bloque entero.
2. `commit check`, después `commit`. Con acceso remoto, `commit confirmed 5`.
3. `save` graba en disco.

# Cómo comprobar

```
prisma> show cgnat pool
prisma> show cgnat logging
```

* `show cgnat pool` lista el pool `dinamico` en modo `bpa`, con el rango de puertos por suscriptor (de 64 a 512).
* `show cgnat logging` muestra el estado de la exportación y adónde va: `state enabled` y la dirección del colector. Si no está habilitada, es el primer lugar donde mirar.


:::success
`show cgnat logging` dice `state enabled` y el colector está recibiendo un registro por bloque asignado y liberado.

:::

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — la configuración en pasos, con la pantalla de cada uno y el modo dinámico
* [Logging IPFIX y pista de auditoría](/s/wiki/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — el formato de los registros
* [Adónde van los registros: colector, transporte y custodia](/s/wiki/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V) — el colector, el transporte y la custodia
