# BNG PPPoE con RADIUS y CGNAT

Prisma Routing en lugar del concentrador PPPoE: el suscriptor marca en la VLAN 100, se autentica en su RADIUS, recibe el plan de ancho de banda y sale a internet traducido por el CGNAT.

## Lo que usted va a armar

```mermaid
flowchart LR
    C["CPE del suscriptor<br/>marca PPPoE"] -->|"enp1s0.100 · acceso<br/>VLAN 100"| B["Prisma Routing<br/>BNG + CGNAT<br/>pool 203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    B -.->|"Access-Request<br/>Accounting"| R[("RADIUS<br/>192.0.2.10 y .11")]
    U --> I["Internet"]
```

El puerto de acceso no lleva dirección IP ni `cgnat inside`: cada sesión PPPoE se vuelve una interfaz y se conecta sola al CGNAT, por el pool cuyo `prefix-inside` contiene la dirección que recibió.

## La configuración completa

```
interface enp1s0
 description acesso-olt
 no shutdown
 exit
interface enp1s0.100
 vlan 100
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool assinantes-pppoe
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
aaa
 radius
  server 192.0.2.10 secret troque-este-segredo priority 1
  server 192.0.2.11 secret troque-este-segredo priority 2
  mode failover
  nas-identifier bng-centro
  exit
 exit
pppoe
 interface enp1s0.100
 gateway 100.64.0.1
 address-pool 100.64.0.10-100.64.3.250
 dns 192.0.2.53
 dns 192.0.2.54
 tcp-mss 1452
 rate-limit default 20M/10M
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool assinantes-pppoe
 exit
```

El pool público todavía necesita llegar a internet: anuncie `203.0.113.0/28` en BGP como en el [ejemplo determinístico](/s/wiki/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE), o pida al upstream una ruta estática para él.

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp1s0`, `vlan 100` | la placa orientada hacia la OLT y la etiqueta que envían los CPE | todas las interfaces de acceso quedan en la **misma** placa; sin etiqueta, use la propia `enp1s0` en `pppoe` |
| `100.64.0.1` y el rango `address-pool` | una dirección del equipo y el rango para quien el RADIUS no envía `Framed-IP-Address` | todo eso tiene que estar dentro de un `prefix-inside`, o el `commit` lo rechaza |
| `192.0.2.10`, `.11` y el secreto | sus servidores RADIUS y el secreto verdadero | el equipo tiene que estar registrado en el RADIUS como cliente (NAS) con el mismo secreto |
| `20M/10M`     | el plan de quien el RADIUS no envía plan | el plan de cada uno viene del RADIUS, en `Prisma-Rate-Limit-Down` y `-Up`, en kbit/s |
| `dns`         | sus resolvedores | hasta dos |


:::warning
**Todo cambio en el bloque** `**pppoe**` **tumba todas las sesiones**: el plano de control se reinicia y los CPE marcan de nuevo. En producción, toque ese bloque en una ventana. Cambiar solo el `aaa` no tumba a nadie, excepto el primer servidor configurado.

:::


:::warning
**Sin un colector de syslog, el historial de sesiones, que dice quién tenía cada dirección interna, queda solo dentro del equipo.** Configure el colector antes de poner suscriptores reales.

:::

## Cómo aplicar


1. `configure` y pegue el bloque entero. Solo una cuenta `prisma-admin` (o `root`) modifica `pppoe` y `aaa`.
2. `commit check` dice qué rechazaría el `commit`, antes de aplicar nada; después `commit`.
3. `save` graba en disco.

# Cómo comprobar

```
prisma> show pppoe summary
prisma> show pppoe sessions
prisma> show cgnat subscriber 100.64.0.10
```

* `show pppoe summary` muestra `control plane` `running`, la interfaz de acceso y cada servidor RADIUS, ninguno `failed`.
* `show pppoe sessions` lista una sesión por línea, con usuario, dirección y plan. La que todavía se autentica muestra `start`.
* `show cgnat subscriber` con la dirección de la sesión muestra el bloque de puertos después de que el suscriptor navega.


:::success
Un CPE de prueba marca, aparece en `show pppoe sessions` con dirección y plan, navega por la dirección pública del pool, y el RADIUS recibe el Accounting-Start.

:::

# Ver también

* [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB) — este escenario en pasos, con IPv6, CoA y el historial de sesiones
* [Configuración de PPPoE](/s/wiki/doc/configuracion-de-pppoe-vICaYDQz0M) — cada línea del bloque `pppoe`
* [Logging IPFIX y pista de auditoría](/s/wiki/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — quién tenía la dirección, y cómo probarlo
