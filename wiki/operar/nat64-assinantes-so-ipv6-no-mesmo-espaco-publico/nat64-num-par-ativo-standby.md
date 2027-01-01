# NAT64 num par ativo/standby

Esta página mostra o que um pool NAT64 precisa a mais quando roda num par de caixas ativo/standby: um gateway IPv6 que acompanha a caixa mestre.


:::info
**Em poucas palavras:** o par funciona como no IPv4. Nada é sincronizado entre as caixas. A diferença é que você precisa de um roteador virtual IPv6 no VRRP, com o link-local primeiro.

:::

# O que já funciona igual ao IPv4

Nada é sincronizado entre as caixas. Num pool determinístico, as duas põem o mesmo prefixo no mesmo endereço público e no mesmo bloco, porque o bloco é calculado a partir da configuração.

`subscriber-length` e `nat64-prefix` entram na comparação de mapeamento do par. Assim, `show cgnat ha` e a recusa de commit num par divergente enxergam os dois.

# O gateway IPv6 que acompanha o mestre

**VRRP** é o protocolo em que duas caixas dividem um endereço de gateway "virtual": quem é mestre responde por ele. Um endereço IPv6 sob um `vrrp <vrid>` na interface dos assinantes cria o roteador virtual IPv6 daquele id. Ele usa a prioridade, o rastreio e o preempt do IPv4:

```
interface enp2s0
 ipv6 address 2001:db8:ffff::2/64
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:ffff::1
 vrrp 1 priority 200
 vrrp 1 track enp1s0 decrement 150
 exit
```

Cuidados:

* **O link-local primeiro** (RFC 5798). É para ele que os assinantes, ou o BNG na frente deles, apontam a rota. O `commit check` recusa um roteador IPv6 sem link-local.
* **Os anúncios de roteador da caixa não são do roteador virtual.** Um assinante que tira a rota padrão de um anúncio aponta para o link-local da própria caixa, que não muda de lugar numa troca. Aponte para o link-local virtual.
* **O rastreio é por família.** Um roteador IPv4 que rastreia um lado de assinante só IPv6 nunca o vê de pé, e o `commit check` avisa. Dê um endereço IPv4 a esse lado ou rastreie outra coisa.
* Num par em que todos os roteadores virtuais são IPv4, o `commit check` avisa sobre cada pool NAT64: o gateway dos assinantes IPv6 não acompanharia o mestre.

# O que acontece numa troca

Medido em laboratório com um assinante só IPv6: o tráfego traduzido voltou entre 2,8 e 4,0 segundos depois de um cabo de uplink puxado, de um dataplane parado e de um dataplane morto. Ele voltou sempre no mesmo endereço público e numa porta do mesmo bloco.

As conexões abertas caem, como no IPv4: um fluxo UDP volta numa porta nova do mesmo bloco; uma conexão TCP é reiniciada.


:::info
**Um pool NAT64** `**mode bpa**` **num par não tem essa medida.** Como num pool BPA IPv4, o mestre novo aloca do zero. Então o bloco do assinante, e talvez o endereço, muda numa troca.

:::

# Ver também

* [Montar um par ativo/standby](/s/wiki/doc/montar-um-par-ativostandby-CkNb7AvtnG): o passo a passo do par
* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd)
