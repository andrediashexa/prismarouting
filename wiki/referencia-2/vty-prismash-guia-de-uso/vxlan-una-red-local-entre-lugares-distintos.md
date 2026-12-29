# VXLAN: una red local entre lugares distintos

Un segmento VXLAN une puertos de lugares distintos en la misma red local, por encima de una red IP. Para quien necesita entregar una LAN entre dos o más sitios. Necesita la versión 0.163.3 o más nueva.

## Antes de empezar

* **VXLAN no cifra.** Si el camino pasa por una red que no es suya, colóquelo dentro de IPsec o WireGuard.
* **La red de abajo necesita un MTU mayor**: 50 bytes más que el de la red local, o 70 si es IPv6. Con menos, el tráfico pasa en fragmentos, con el doble de paquetes. El `commit` avisa.
* **El CGNAT no traduce** lo que pasa dentro de un segmento.

## Configurar

```
interface enp2s0.7
 vlan 7
 no shutdown
 exit
segment oficina vni 100
segment oficina source 10.0.0.1
segment oficina remote 10.0.0.2
segment oficina remote 10.0.0.3
segment oficina interface enp2s0.7
commit
```

| Línea | Qué es |
|-------|--------|
| `vni` | El número del segmento. Tiene que ser el mismo en los dos extremos. |
| `source` | La dirección de este equipo de donde salen los túneles. |
| `remote` | La dirección de cada extremo remoto. Una línea por extremo. |
| `interface` | El puerto que entra en la red local: una placa entera o una VLAN. |
| `mac-limit` | Cuántas MAC aprende el segmento. Sin la línea, 4096. |

La VLAN no necesita ser la misma en los extremos. La etiqueta sale a la entrada y vuelve a la salida.

Cada extremo debe listar **todos** los demás. Lo que llega de un extremo remoto nunca se reenvía a otro.

## Comprobar

```
prisma> show segment
  segment oficina: vni 100, source 10.0.0.1, NOT ENCRYPTED
    port   enp2s0.7                 in the dataplane
    remote 10.0.0.2                 rx 4 packets, tx 5
    remote 10.0.0.3                 rx 1 packets, tx 2
```

`NOT IN THE DATAPLANE` quiere decir que ese puerto o extremo está configurado y no está funcionando. La pantalla no dice si el extremo remoto responde: VXLAN no tiene cómo saberlo. Si `rx` no sube, empiece por la ruta hasta él y por el puerto UDP 4789.

```
prisma> show segment oficina mac
  mac                behind
  3e:82:23:f8:29:7d  remote 10.0.0.2
  ea:23:fb:cf:8f:de  enp2s0.7
```

`behind` dice detrás de qué puerto, o de qué extremo remoto, se oyó cada MAC. Una MAC callada durante 5 minutos sale de la lista.

## Si el commit rechaza

| El rechazo dice | Qué hacer |
|-----------------|-----------|
| `it has an address` | Quite la dirección del puerto. Un puerto es parte del segmento o es enrutado. |
| `it is in a VRF` | Saque el puerto de la VRF. |
| `it has a side of the CGNAT` | Use otro puerto, o quítele `cgnat`. |
| `a remote needs a source` | Falta la línea `source`. |

## Cuidado con los bucles

El segmento no tiene spanning tree. Si dos equipos unen la misma LAN al mismo segmento, el tráfico da vueltas sin parar.

## Límites

Son 256 segmentos por equipo, con hasta 64 extremos remotos y 32 puertos cada uno. Los extremos se escriben a mano: EVPN, que los descubre solo, todavía no existe. Se probó contra Linux, y no contra equipos de otro fabricante.

Para borrarlo: `no segment oficina`.
