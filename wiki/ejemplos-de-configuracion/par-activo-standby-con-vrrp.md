# Par activo/standby con VRRP

Este ejemplo monta dos equipos que sostienen la misma dirección de servicio. El equipo A se queda con los suscriptores y el upstream; el B espera. Si el A muere, o pierde el upstream, el B asume la dirección en unos tres segundos y medio.


:::info
**En pocas palabras:** los dos equipos tienen **el mismo pool**, campo por campo, y un enrutador virtual **VRRP** en cada puerto. Solo cambian la dirección propia de cada puerto y la prioridad. El par preserva la **dirección**, no la conexión.

:::

# El escenario

**VRRP** es el protocolo con el que dos equipos acuerdan cuál de ellos responde por una dirección de gateway. Esa dirección "de servicio" (o virtual) pasa de un equipo al otro; cada equipo mantiene además su propia dirección en el puerto.

Observe que los suscriptores y el upstream solo conocen las direcciones de servicio (`100.64.3.254` adentro, `198.51.100.1` afuera). Esas direcciones se mueven entre los equipos.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        S["Suscriptores<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Par activo/standby"]
        A(["<b>Equipo A · prioridad 200</b><br/><small>enp1s0 100.64.3.252<br/>enp2s0 198.51.100.2</small>"])
        B["Equipo B · prioridad 100<br/><small>enp1s0 100.64.3.253<br/>enp2s0 198.51.100.3</small>"]
    end
    subgraph inet["Internet"]
        U["Upstream<br/><small>envía el pool a 198.51.100.1</small>"]
    end
    S -- "usa el gateway de servicio" --> A
    A -- "tráfico traducido" --> U
    S -. "si A cae, B asume<br/>el mismo gateway" .-> B
    B -. "y la dirección de servicio<br/>del lado de afuera" .-> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class A prisma
```

El par preserva la **dirección**, no la conexión: las sesiones en curso se caen en la conmutación. En un pool determinístico, el suscriptor vuelve en la misma dirección pública y en el mismo bloque de puertos.

# La configuración completa

Los dos equipos llevan **el mismo pool**, campo por campo. Dos equipos que no concuerdan en él fallan en silencio, y la conmutación pone a los suscriptores en bloques que el otro nunca usó. Solo cambian la dirección propia de cada puerto y la prioridad.

## Equipo A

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

## Equipo B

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

El enrutamiento (la ruta default y el anuncio del pool, como en el [ejemplo determinístico](/s/wiki-es/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE)) va igual en los dos equipos, con el próximo salto en la dirección de servicio del upstream.

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` | Lado de los suscriptores (`cgnat inside`). `vrrp 1 address 100.64.3.254` es el gateway de servicio. `vrrp 1 track enp2s0 decrement 150` baja la prioridad si el upstream cae |
| `interface enp2s0` | Lado del upstream (`cgnat outside`). `vrrp 2 address 198.51.100.1` es la dirección de servicio de afuera. `track enp1s0` vigila el lado de adentro |
| `vrrp ... priority 200` | Solo en el equipo A: es el que debe quedarse con el servicio. El B se queda con la prioridad predeterminada, 100 |
| `nat` > `cgnat` > `pool residencial` | El pool determinístico, **idéntico** en los dos equipos: es lo que hace que el B le dé a cada suscriptor la misma dirección y el mismo bloque |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `vrrp 1`, `vrrp 2` | El número del enrutador virtual de cada puerto | Tiene que ser el **mismo** en los dos equipos; el par se empareja por el número y por la dirección, nunca por el nombre de la placa |
| `100.64.3.254`, `198.51.100.1` | Las direcciones de servicio | Ninguno de los dos equipos puede tenerlas como dirección propia |
| `priority 200` | La prioridad del equipo que debe quedarse con el servicio | El B se queda con la predeterminada, 100; **prioridades diferentes**, si no decide el direccionamiento |
| `decrement 150` | Cuánto baja la prioridad si el otro puerto cae | Con 200 y 150, el A anuncia 50 y pierde contra los 100 del B |


:::warning
**Sin** `**track**`**, el par sobrevive a un equipo muerto y no a un equipo sordo.** Un equipo que perdió el upstream y sigue vivo se quedaría con la dirección de adentro, recibiendo a los suscriptores sin tener adónde enviarlos.

:::


:::info
**La dirección virtual no responde ping.** Monitoree la dirección propia de cada equipo. El reenvío a través de ella funciona normalmente.

:::

# Cómo aplicar


1. Entre en `configure` y pegue el bloque de cada equipo en el suyo.
2. Ejecute `commit check`, después `commit`, en los dos.
3. Ejecute `save` en los dos.
4. Copie el archivo que grabó el `save` del A a `/etc/prisma-routing/peer.conf` del B, y el del B al A. Sin eso un equipo no verifica al otro.

# Cómo saber si salió bien

```
prisma> show cgnat ha
prisma> show interface enp1s0
```

* En el equipo A, cada enrutador virtual dice `master, holding the address`; en el B, `backup`.
* En la sección del par, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`.
* Al final, `the two boxes map every subscriber to the same public address and the same port block`.


:::success
Un equipo en `master`, el otro en `backup`, el par emparejado y los pools iguales. Antes de necesitar el par, pruebe la conmutación en una ventana: desconecte el cable del upstream del equipo A y vea al B asumir.

:::

# Ver también

* [Montar un par activo/standby](/s/wiki-es/doc/montar-un-par-activostandby-RHAskyjrZc) — el paso a paso, con la conmutación probada, `commit diverge` y el `preempt`
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — por qué el par es así
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — los campos que los dos equipos tienen que tener iguales
