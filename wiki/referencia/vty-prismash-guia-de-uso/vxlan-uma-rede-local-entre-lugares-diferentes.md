# VXLAN: uma rede local entre lugares diferentes

Um segmento VXLAN junta portas de lugares diferentes na mesma rede local, por cima de uma rede IP. Para quem precisa entregar uma LAN entre dois ou mais pontos. Precisa da versão 0.163.3 ou mais nova.

## Antes de começar

* **O VXLAN não criptografa.** Se o caminho passa por uma rede que não é sua, coloque-o dentro de IPsec ou WireGuard.
* **A rede de baixo precisa de um MTU maior**: 50 bytes a mais que o da rede local, ou 70 se ela for IPv6. Com menos, o tráfego passa em fragmentos, com o dobro de pacotes. O `commit` avisa.
* **O CGNAT não traduz** o que passa dentro de um segmento.

## Configurar

```
interface enp2s0.7
 vlan 7
 no shutdown
 exit
segment escritorio vni 100
segment escritorio source 10.0.0.1
segment escritorio remote 10.0.0.2
segment escritorio remote 10.0.0.3
segment escritorio interface enp2s0.7
commit
```

| Linha | O que é |
|-------|---------|
| `vni` | O número do segmento. Tem de ser o mesmo nas duas pontas. |
| `source` | O endereço desta caixa de onde saem os túneis. |
| `remote` | O endereço de cada ponta remota. Uma linha por ponta. |
| `interface` | A porta que entra na rede local: uma placa inteira ou uma VLAN. |
| `mac-limit` | Quantos MACs o segmento aprende. Sem a linha, 4096. |

A VLAN não precisa ser a mesma nas pontas. A etiqueta sai na entrada e volta na saída.

Cada ponta precisa listar **todas** as outras. O que chega de uma ponta remota nunca é repassado para outra.

## Conferir

```
prisma> show segment
  segment escritorio: vni 100, source 10.0.0.1, NOT ENCRYPTED
    port   enp2s0.7                 in the dataplane
    remote 10.0.0.2                 rx 4 packets, tx 5
    remote 10.0.0.3                 rx 1 packets, tx 2
```

`NOT IN THE DATAPLANE` quer dizer que aquela porta ou ponta está configurada e não está funcionando. A tela não diz se a ponta remota responde: o VXLAN não tem como saber. Se o `rx` não sobe, comece pela rota até ela e pela porta UDP 4789.

```
prisma> show segment escritorio mac
  mac                behind
  3e:82:23:f8:29:7d  remote 10.0.0.2
  ea:23:fb:cf:8f:de  enp2s0.7
```

`behind` diz atrás de que porta, ou de que ponta remota, cada MAC foi ouvido. Um MAC calado por 5 minutos sai da lista.

## Se o commit recusar

| A recusa diz | O que fazer |
|--------------|-------------|
| `it has an address` | Tire o endereço da porta. Uma porta faz parte do segmento ou é roteada. |
| `it is in a VRF` | Tire a VRF da porta. |
| `it has a side of the CGNAT` | Use outra porta, ou tire o `cgnat` dela. |
| `a remote needs a source` | Falta a linha `source`. |

## Cuidado com laços

O segmento não tem spanning tree. Se duas caixas ligam a mesma LAN ao mesmo segmento, o tráfego dá voltas sem parar.

## Limites

São 256 segmentos por caixa, com até 64 pontas remotas e 32 portas cada um. As pontas são digitadas à mão: o EVPN, que as descobre sozinho, ainda não existe. Foi testado contra Linux, e não contra equipamento de outro fabricante.

Para apagar: `no segment escritorio`.
