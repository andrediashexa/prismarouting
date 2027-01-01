# Interface: endereços e MTU

Esta página mostra como pôr e tirar endereços numa interface e qual MTU ela usa. É o primeiro passo para subir qualquer enlace.


:::info
**Em poucas palavras:** `ipv4 address` e `ipv6 address` podem se repetir, e `no ipv4 address <prefixo>` tira só aquele. Sem `mtu`, a interface fica em 1500 (desde a 0.152.1).

:::

# Endereços

```
interface enp3s0
 ipv4 address 200.150.0.1/24
 ipv4 address 200.150.1.1/24
 ipv6 address 2001:db8::1/64
 exit
```

Neste exemplo a interface fica com dois endereços IPv4 e um IPv6.

## A palavra e o prefixo têm de combinar

`ipv6 address 10.0.0.1/24` é recusado:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

Isso não é preciosismo. Sem essa checagem, o endereço seria aceito e configurado do jeito errado, sem aviso.

## A grafia do FRR é recusada

O **FRR** é o programa de roteamento da caixa (BGP, OSPF, IS-IS). A grafia dele, `ip address <prefixo>`, é recusada dentro do bloco, com a dica de usar `ipv4 address`. O motivo: é `ipv4 address` que põe o endereço no dataplane, e o roteamento enxerga o endereço pelo par Linux.

`no ip address` continua aceito, para limpar uma linha que já esteja no roteamento.

## Tirar um endereço

`no ipv4 address 200.150.1.1/24` remove **aquele** endereço. Os outros ficam.


:::info
Ao trocar um endereço por outro, o antigo sai antes de o novo entrar. Quem escreve as duas linhas no mesmo commit termina com um endereço, não com dois por um instante.

:::

# MTU

A **MTU** é o tamanho máximo de pacote que a interface aceita de uma vez.

Uma interface sem `mtu` fica em **1500**, o padrão da caixa desde a 0.152.1. `no mtu` volta para ele. Vale também para o que o `commit` cria: uma VLAN, um loopback, um bundle. Numa placa que não aguenta 1500, o padrão é o máximo da placa.

```
interface enp3s0
 mtu 9000
 exit
```

O `mtu` muda juntos a interface do dataplane e o par dela no Linux.

O `tcp-mss auto` de um pool é tirado da MTU das interfaces do CGNAT: em 1500, ele dá 1460.


:::warning
**Caixa instalada antes da 0.152.1:** as interfaces continuam em 9000. A atualização escreveu `mtu 9000` em cada uma que não tinha `mtu`, e a placa segue aceitando quadros de até 9000. Ali, `no mtu` também leva a interface para 1500.

:::

# Como saber se deu certo

* `show interface <nome>` mostra a linha `addresses` com cada endereço e a linha `mtu` com o valor em vigor.
* `show running-config` mostra o bloco da interface como o equipamento o lê de volta.

# Próximo passo

* [Interface: endereço por DHCP](/s/wiki/doc/interface-endereco-por-dhcp-YBlTOQGPcF) — quando o endereço vem do provedor
