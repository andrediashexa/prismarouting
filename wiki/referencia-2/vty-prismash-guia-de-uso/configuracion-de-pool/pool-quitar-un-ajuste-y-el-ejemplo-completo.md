# Pool: quitar un ajuste y el ejemplo completo

Esta página muestra cómo quitar un ajuste de un pool con `no`, qué hace cada eliminación, y trae un pool completo de ejemplo. Forma parte de [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).


:::info
**En pocas palabras:** `no <ajuste>`, dentro del pool, quita el ajuste y el pool vuelve a **heredar** el valor por defecto. Tres campos (`block-size`, `policy`, `mode`) no se pueden quitar, solo cambiar. El pool NAT64 tiene página propia: [Pool NAT64: suscriptores solo IPv6](/s/wiki-es/doc/pool-nat64-suscriptores-solo-ipv6-r5b3kEqjN4).

:::

# Quitar un ajuste: `no`

Dentro del bloque del pool, `no <ajuste>` quita el ajuste. `no ?` lista lo que se puede quitar, y `?` después de la palabra sigue ofreciendo el argumento:

```
prisma# [edit nat / cgnat / pool residencial] no ?
  alg                  stop choosing for one ALG; the pool takes the device default again
  block-stride         let the pool place a subscriber's extra blocks wherever it has one free
  bypass               stop excluding a prefix from translation
  filter               go back to endpoint-independent filtering
  forward              remove one inbound port forward
  initial-allocation   a new subscriber starts with one block again
  max-blocks           go back to one block per subscriber
  max-session-rate     no per-subscriber session rate cap
  max-sessions         no per-subscriber session cap
  nat64-prefix         go back to the well-known 64:ff9b::/96
  outside-vrf          leave translated traffic where it was
  ports                go back to the device's own port range
  prefix-inside        remove one subscriber prefix
  prefix-list-inside   stop taking the subscribers from a prefix-list
  prefix-list-outside  stop taking the public addresses from a prefix-list
  prefix-outside       remove one public prefix
  reserve              give the reserved blocks back to the formula; this too re-maps subscribers
  subscriber-length    no subscriber length; an IPv6 inside needs one
  tcp-mss              stop clamping the MSS
  timeout              stop overriding one timeout; the pool inherits the global again
  utilisation-alarm    stop alarming on block utilisation
  vrf                  serve every VRF again
```

**Quitar no es lo mismo que fijar el valor por defecto.** Quitar un timeout, un ALG o un límite hace que el pool vuelva a **heredar** el global, y la línea desaparece de la configuración en lugar de aparecer en ella con un número. Ejemplo: después de `no timeout udp`, un `timeout udp 300` global cambiado más tarde vuelve a valer para el pool.

# Tres ajustes no se pueden quitar

`block-size`, `policy` y `mode` **siempre tienen un valor**. No existe pool sin tamaño de bloque, sin política y sin modo. Por eso `no block-size 512` no tendría significado: quitar la línea no quitaría el ajuste, solo haría que la configuración dejara de decir lo que el pool sigue haciendo.

Escribir `no block-size 512` dentro del pool se rechaza, y el rechazo dice qué hacer en su lugar:

```
error: block-size cannot be removed
    every pool has one, so there is no state without it
    set the value you want instead: block-size <64-32768>
```

`policy` y `mode` responden igual, cambiando el nombre del campo y lo que hay que escribir en su lugar: `policy interleaved|blocked` y `mode deterministic|bpa`.

Para cambiar cualquiera de los tres, escriba el valor que desea. Son campos de mapeo: el cambio reconstruye el pool y exige `commit remap`.

# `ports`, `vrf` y `outside-vrf` vuelven a un estado "no dicho"

Estos tres aceptan `no`. El estado al que vuelven no es un valor: es la **ausencia** de valor, que significa otra cosa.

| Comando | A dónde vuelve |
|---------|----------------|
| `no ports` | al rango de puertos del propio equipo |
| `no vrf` | atiende **todas** las VRF, que no es la misma respuesta que `vrf 0` |
| `no outside-vrf` | deja el tráfico traducido donde ya estaba |

Los tres también son campos de mapeo: quitarlos reconstruye el pool.

# Quitar algo que no está

`no prefix-inside 10.0.0.0/8` en un pool que no tiene ese prefijo se rechaza, y el rechazo repite el prefijo. El pool sigue con el prefijo que usted quería; casi siempre lo que pasó fue un error de tipeo:

```
error: the pool has no prefix-inside 10.0.0.0/8
```

En cambio, `no timeout udp` en un pool que no sobrescribe el timeout de UDP se acepta en silencio. El estado posterior es exactamente el pedido: este pool no sobrescribe nada.

# Ejemplo completo

Un pool desde cero hasta guardar, con las interfaces y la verificación antes de aplicar:

```
configure
 nat
  cgnat
   pool residencial
    prefix-inside 100.64.0.0/10
    prefix-outside 203.0.113.0/24
    block-size 512
    ports 1024 65535
    policy interleaved
    mode deterministic
    timeout udp 300
    timeout tcp-established 7440
    max-sessions 2000
    max-session-rate 200
    utilisation-alarm 85
    tcp-mss auto
    alg ftp on
    alg pptp on
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 interface enp1s0
  cgnat inside
  exit
 interface enp2s0
  cgnat outside
  exit
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```


1. `nat` > `cgnat` > `pool residencial` crea el pool, y las líneas siguientes definen los campos.
2. Los bloques `interface` marcan el puerto de los suscriptores (`cgnat inside`) y el de salida (`cgnat outside`).
3. `show configuration compare` muestra lo que va a cambiar.
4. `commit check` valida sin aplicar.
5. `commit comment` aplica y deja una nota en la revisión.
6. `save` graba en el disco, para sobrevivir al reinicio.

El ejemplo usa `mode deterministic`, el valor por defecto. Para BPA, cambie la línea por `mode bpa` y configure la exportación del registro ([Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5)).


:::warning
**La ruta hasta el pool cambió.** La forma de una sola línea (`nat cgnat pool residencial`, o la más antigua `cgnat pool residencial`) **ya no se acepta**, ni escrita ni en un archivo guardado. Después de actualizar un equipo, ejecute `save` antes de reiniciar: reescribe el archivo ya en el bloque `nat` > `cgnat`, y el siguiente arranque lee el archivo completo.

:::

# Cómo saber si salió bien

`show configuration compare` responde `no differences` después del `commit`, y `show cgnat pool residencial` muestra el pool con los campos que usted escribió.

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la página que reúne este tema
