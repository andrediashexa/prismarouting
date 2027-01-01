# NAT64: PREF64 y DNS64 para los suscriptores

Con el pool en marcha, el suscriptor todavía necesita descubrir cuál es el prefijo NAT64. Esta página muestra las dos formas: el anuncio de router del equipo (PREF64) y su resolvedor DNS64.


:::info
**En pocas palabras:** el equipo anuncia el prefijo a los CLAT con `ipv6 nd nat64`. El DNS64 está en **su** resolvedor, no en el equipo. Los dos deben usar el mismo prefijo que traduce el pool.

:::

# Paso a paso


1. **Anuncie el prefijo NAT64 a los CLAT (PREF64).** En 464XLAT, el CLAT del suscriptor necesita conocer el prefijo NAT64. En un equipo con más de un pool, o con un prefijo que no es el bien conocido, no tiene cómo adivinarlo. El equipo pone el prefijo en los **anuncios de router** (los mensajes IPv6 con que el router se presenta a la red), mediante la opción PREF64 (RFC 8781), en la interfaz de los suscriptores:

   ```
   configure
    interface enp2s0
     no ipv6 nd suppress-ra
     ipv6 nd nat64 64:ff9b:1::/48
     exit
    commit
   ```
   * `ipv6 nd nat64` sin prefijo anuncia `64:ff9b::/96`.
   * La línea se puede repetir, un prefijo por línea.
   * El `commit check` rechaza la línea en una interfaz que no envía anuncios.
   * También rechaza un prefijo que ningún pool NAT64 del equipo traduce. Un CLAT que aprendiera ese prefijo enviaría su IPv4 a un lugar donde el equipo lo descarta.
2. **Configure el DNS64 en su resolvedor, con el mismo prefijo.** El **DNS64** inventa una respuesta IPv6 (AAAA) para un nombre que solo tiene IPv4, escribiendo el IPv4 dentro del prefijo NAT64. El equipo no es el resolvedor del suscriptor: no sintetiza AAAA ni responde `ipv4only.arpa` (RFC 7050).

   El resolvedor DNS64 que usted opera debe sintetizar con el mismo prefijo que traduce el pool y que anuncia el equipo.


:::warning
**Prefijos distintos en el DNS64 y en el PREF64 confunden al suscriptor.** Los dos métodos de descubrimiento no coinciden, y algunos CLAT prefieren la respuesta del DNS.

:::

# Cómo saber si salió bien

Del lado del suscriptor:

* un CLAT que escucha los anuncios de la interfaz debe aprender el prefijo NAT64 por la opción PREF64;
* una consulta AAAA de un nombre solo IPv4 a su resolvedor debe volver dentro del mismo prefijo.

# Próximo paso

[NAT64: registros y consultas](/s/wiki-es/doc/nat64-registros-y-consultas-xKvwLrBcnq), para verificar la traducción de un suscriptor.
