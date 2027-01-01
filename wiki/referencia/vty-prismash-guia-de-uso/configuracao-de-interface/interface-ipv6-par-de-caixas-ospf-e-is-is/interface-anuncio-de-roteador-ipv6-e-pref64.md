# Interface: anúncio de roteador IPv6 e PREF64

Esta página mostra quando a caixa se anuncia como roteador IPv6 numa porta e como ela informa ao assinante o prefixo NAT64. Use em uplinks, em portas voltadas para outros roteadores e em acessos só IPv6 com 464XLAT.


:::info
**Em poucas palavras:** por padrão a caixa **não** anuncia. `no ipv6 nd suppress-ra` liga o anúncio numa porta. `ipv6 nd nat64` põe nesse anúncio o prefixo NAT64, para o CLAT do assinante.

:::

# Anúncio de roteador IPv6

O **anúncio de roteador** (RA) é a mensagem IPv6 em que um roteador diz aos vizinhos "eu sou um gateway aqui".

Uma interface com endereço IPv6 **não anuncia** esta caixa como roteador. Esse é o padrão, e é deliberado: numa porta voltada para assinante, anunciar seria um segundo gateway para todo mundo que recebe prefixo por DHCPv6-PD, ao lado do roteador que o assinante já usa.

Nas portas em que o anúncio faz sentido (um uplink, um trânsito, uma porta voltada para outros roteadores), ligue por exceção:

```
interface enp3s0
 no ipv6 nd suppress-ra
 exit
```

* Ligado, o anúncio sai a cada 200 segundos, com validade de 600 segundos.
* Logo que é ligado, saem mais três anúncios iniciais.
* `show running-config` mostra a linha só nas interfaces onde ela foi escrita, porque nas outras ela é o padrão.


:::info
`ipv6 nd suppress-ra` também é aceito. Ele não muda nada: diz em voz alta o que já vale. Serve para deixar a intenção escrita na configuração, ou para desfazer a exceção numa interface onde ela foi ligada.

:::

# O prefixo NAT64 nos anúncios (PREF64, 464XLAT)

**O problema.** Num acesso só IPv6 atendido por um pool NAT64, o assinante ainda tem programa que só fala IPv4: um jogo, um cliente de VPN, um aplicativo que abre conexão para um endereço IPv4 escrito por extenso.

**A solução.** O 464XLAT (RFC 6877) resolve isso com um **CLAT** do lado do assinante, no roteador dele ou no celular. O CLAT traduz esse IPv4 para IPv6 endereçado ao prefixo NAT64, e o pool NAT64 desta caixa traduz de volta.

**O que falta.** O CLAT precisa saber **qual** é o prefixo. Numa rede com mais de um pool, ou com um prefixo que não é o `64:ff9b::/96`, ele não tem como adivinhar.

A caixa diz a ele, nos próprios anúncios de roteador (a opção **PREF64** da RFC 8781), na interface voltada para os assinantes:

```
interface enp4s0
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 exit
```

* O prefixo é o `nat64-prefix` de um pool NAT64 desta caixa (veja [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6)).
* Sem prefixo, `ipv6 nd nat64` anuncia o `64:ff9b::/96`.
* A linha pode repetir, um prefixo em cada.
* Os tamanhos aceitos são os da RFC 6052: `/32`, `/40`, `/48`, `/56`, `/64` ou `/96`.

## O que o commit recusa

O `commit check` recusa duas coisas, cada uma dizendo o que fazer:

* `ipv6 nd nat64` numa interface que **não anuncia**: sem `no ipv6 nd suppress-ra` não há anúncio para levar o prefixo;
* um prefixo que **nenhum pool NAT64 traduz**: o CLAT que aprendesse esse prefixo mandaria o IPv4 do assinante para um destino que a caixa descarta. A recusa lista os prefixos que os pools desta caixa usam.

## Quem manda o anúncio

**Quem manda esse anúncio é o FRR, não o dataplane.** O anúncio do VPP (o motor do dataplane) não tem a opção PREF64; o do FRR (o programa de roteamento) tem, e sai pela mesma porta.

* Numa interface com `ipv6 nd nat64`, a caixa passa o anúncio para o FRR e desliga o do dataplane. Assim o assinante ouve **um** roteador só, com o prefixo em todo anúncio.
* Tirando o `ipv6 nd nat64`, o anúncio volta para o dataplane.
* Você não precisa escrever nada no FRR. As linhas são da caixa: `show running-config` as mostra dentro do bloco da interface, e nunca na parte de roteamento.


:::info
O CLAT também pode aprender o prefixo perguntando `ipv4only.arpa` a um resolvedor DNS64 (RFC 7050). Esta caixa não é o resolvedor do assinante: o DNS64 que você opera precisa sintetizar com **o mesmo** prefixo que a caixa anuncia, ou os dois métodos discordam.

:::

# Ver também

* [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1) — a visão geral destes assuntos
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o `nat64-prefix` de um pool
