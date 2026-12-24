# Par activo/standby con VRRP

Dos equipos sosteniendo la misma dirección de servicio: el equipo A se queda con los suscriptores y el upstream, el B espera. Si el A muere, o pierde el upstream, el B asume la dirección en unos tres segundos y medio.

## Qué va a montar

```mermaid
flowchart LR
    S["Suscriptores<br/>gateway 100.64.3.254"] --> A["Equipo A · prioridad 200<br/>enp1s0 100.64.3.252<br/>enp2s0 198.51.100.2"]
    S --> B["Equipo B · prioridad 100<br/>enp1s0 100.64.3.253<br/>enp2s0 198.51.100.3"]
    A --> U["Upstream<br/>gateway 198.51.100.1"]
    B --> U
```

Las direcciones `100.64.3.254` (dentro) y `198.51.100.1` (fuera) son las de servicio, y se mueven entre los equipos; cada equipo mantiene su propia dirección en el puerto. El par preserva la **dirección**, no la conexión: las sesiones en curso se caen en el cambio. En un pool determinístico el suscriptor vuelve con la misma dirección pública y el mismo bloque de puertos.

## La configuración completa

Los dos equipos llevan **el mismo pool**, campo a campo: dos equipos que discrepan en él fallan en silencio, y el cambio pone a los suscriptores en bloques que el otro nunca usó. Solo cambian la dirección propia de cada puerto y la prioridad.

### Equipo A

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.3.252/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp2s0 decrement 150
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/29
 cgnat outside
 vrrp 2 address 198.51.100.1
 vrrp 2 priority 200
 vrrp 2 track enp1s0 decrement 150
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
```

### Equipo B

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.3.253/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 track enp2s0 decrement 150
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.3/29
 cgnat outside
 vrrp 2 address 198.51.100.1
 vrrp 2 track enp1s0 decrement 150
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
```

El enrutamiento (la ruta default y el anuncio del pool, como en el [ejemplo determinístico](/s/wiki/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE)) va igual en los dos equipos, con el próximo salto en la dirección de servicio del upstream.

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `vrrp 1`, `vrrp 2` | el número del router virtual de cada puerto | tiene que ser el **mismo** en los dos equipos; el par se empareja por el número y la dirección, nunca por el nombre de la interfaz |
| `100.64.3.254`, `198.51.100.1` | las direcciones de servicio | ninguno de los dos equipos puede tenerlas como dirección propia |
| `priority 200` | la prioridad del equipo que debe quedarse con el servicio | el B se queda con la predeterminada, 100; **prioridades distintas**, porque si no decide el direccionamiento |
| `decrement 150` | cuánto cae la prioridad si el otro puerto se cae | con 200 y 150, el A anuncia 50 y pierde contra los 100 del B |


:::warning
**Sin** `**track**`**, el par sobrevive a un equipo muerto y no a un equipo sordo.** Un equipo que perdió el upstream y sigue vivo se quedaría con la dirección de dentro, recibiendo a los suscriptores sin tener adónde enviarlos.

:::


:::info
**La dirección virtual no responde ping.** Monitoree la dirección propia de cada equipo. El reenvío a través de ella funciona normalmente.

:::

## Cómo aplicar


1. `configure` y pegue el bloque de cada equipo en el suyo.
2. `commit check`, después `commit`, en los dos.
3. `save` en los dos.
4. Copie el archivo que el `save` del A grabó a `/etc/prisma-routing/peer.conf` del B, y el del B al A. Sin eso un equipo no verifica al otro.

# Cómo comprobar

```
prisma> show cgnat ha
prisma> show interface enp1s0
```

* En el equipo A, cada router virtual dice `master, holding the address`; en el B, `backup`.
* En la sección del par, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`.
* Al final, `the two boxes map every subscriber to the same public address and the same port block`.


:::success
Un equipo en `master`, el otro en `backup`, el par emparejado y los pools iguales. Antes de necesitar el par, pruebe el cambio en una ventana: saque el cable del upstream del equipo A y vea al B asumir.

:::

# Véase también

* [Montar um par ativo/standby](/s/wiki/doc/) — el paso a paso, con el cambio probado, `commit diverge` y el `preempt`
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidad-bjNhRjSh49) — por qué el par es así
* [Configuração de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — los campos que los dos equipos tienen que tener iguales
