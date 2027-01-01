# NAT64: crear el pool

Esta página pone en marcha un pool NAT64, desde cero hasta el `save`. Los ejemplos usan direcciones de documentación: cámbielas por las suyas.


:::warning
**Antes de actualizar un equipo que tiene un pool NAT64 dentro de** `**cgnat**`**.** La forma antigua (pool NAT64 escrito dentro de `nat` > `cgnat`) se rechaza en el `commit check` y cuando se carga el archivo guardado. El rechazo indica la forma nueva, y nada mueve el pool por sí solo. Reescriba el pool en `nat` > `nat64` **antes** de la actualización, o el equipo arranca sin aceptar ese archivo.

:::

# Antes de empezar

Tenga tres cosas definidas:

| Qué | Ejemplo en esta página | Por qué |
|-----|------------------------|---------|
| Los prefijos IPv6 de los suscriptores y el tamaño que recibe cada uno | `2001:db8:1200::/48`, cada suscriptor un /56 | son el lado de adentro del pool |
| El prefijo público IPv4 | `203.0.113.0/29`       | es el lado de afuera, como en un pool IPv4 |
| El prefijo NAT64 (RFC 6052) | `64:ff9b:1::/48`       | es adonde el suscriptor envía el tráfico destinado a IPv4 |

El **prefijo NAT64** es un rango IPv6 que "representa" la internet IPv4: la dirección IPv4 de destino va escrita dentro de él. La longitud es 32, 40, 48, 56, 64 o 96.

Sin `nat64-prefix`, el pool usa el prefijo bien conocido `64:ff9b::/96`. Bajo ese prefijo, las direcciones IPv4 que no son globales (privadas, compartidas, loopback, documentación y similares) nunca se alcanzan, como indica la RFC 6052.

# Paso a paso


1. **Marque la interfaz de los suscriptores como lado de adentro.** Es la misma marca que en un pool IPv4. La traducción NAT64 funciona en las interfaces `cgnat inside`, y solo mientras exista un pool NAT64.

   ```
   configure
    interface enp2s0
     ipv6 address 2001:db8:ffff::1/64
     cgnat inside
     exit
   ```

   La interfaz pública sigue con `cgnat outside`, como en cualquier pool.
2. **Cree el pool en** `**nat**` **>** `**nat64**`**.** Lo que lo convierte en un pool NAT64 es un prefijo IPv6 en `prefix-inside`.

   ```
    nat
     nat64
      pool v6
       prefix-inside 2001:db8:1200::/48
       subscriber-length 56
       nat64-prefix 64:ff9b:1::/48
       prefix-outside 203.0.113.0/29
       block-size 1024
       exit
      exit
     exit
   ```

   La cuenta de capacidad es la misma que en un pool IPv4:
   * un /48 cortado en /56 da 256 suscriptores;
   * 8 direcciones públicas, cada una con 63 bloques de 1024 puertos (puertos 1024 a 65535), dan 504 lugares.

   Un pool acepta hasta 2^28 suscriptores. Con IPv6 este rechazo ocurre de verdad: `2001:db8::/32` en /56 cabe; en /64, no.
3. **Dé a la red las dos rutas que el pool necesita.** El prefijo NAT64 debe llegar a este equipo por el lado IPv6. Los prefijos de los suscriptores necesitan una ruta de vuelta, como los suscriptores IPv4 detrás de un BNG.

   ```
    router static
     64:ff9b:1::/48 next-hop blackhole
     2001:db8:1200::/48 next-hop 2001:db8:ffff::2
     exit
   ```

   La ruta `blackhole` no retiene el tráfico de ningún suscriptor: la traducción ocurre antes de la consulta de rutas. Solo le da al BGP algo que anunciar.

   Si el equipo tiene BGP, anuncie el prefijo NAT64 en la familia IPv6 (`network 64:ff9b:1::/48` bajo `address-family ipv6 unicast`). Cuando nada lo anuncia, el `commit check` avisa, y el aviso ya trae las dos líneas que lo resuelven. El prefijo público IPv4 se anuncia como el de cualquier pool.
4. **Verifique y aplique.**

   ```
    commit check
    commit
    exit
   save
   ```

   El `commit check` rechaza, por su nombre, lo que un pool NAT64 no acepta (vea [NAT64: límites](/s/wiki-es/doc/nat64-limites-ZLbYbL1A4q)). También rechaza el pool escrito en el lugar antiguo, dentro de `cgnat`.

# Cómo saber si salió bien

```
show nat64 pool
```

El pool debe aparecer con la línea `inside6`. Si la respuesta es `no NAT64 pools configured`, el pool no llegó al dataplane: vuelva al `commit check`.

# Próximo paso

[NAT64: PREF64 y DNS64 para los suscriptores](/s/wiki-es/doc/nat64-pref64-y-dns64-para-los-suscriptores-Zx4L9n94ym)
