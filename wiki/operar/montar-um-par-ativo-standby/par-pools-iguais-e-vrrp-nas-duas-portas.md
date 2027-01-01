# Par: pools iguais e VRRP nas duas portas

Esta página cobre os dois primeiros passos do par: deixar os pools iguais nas duas caixas e declarar os roteadores virtuais nas portas de dentro e de fora.

# 1. Os mesmos pools nas duas caixas

Configure os pools de CGNAT **exatamente iguais** nas duas caixas nestes campos:

* prefixos de dentro e de fora (digitados ou vindos de uma `prefix-list`);
* `block-size`, `ports`, `policy`, `mode`, `reserve` e as VRFs;
* num pool NAT64, também `subscriber-length` e `nat64-prefix`.

São os campos que decidem onde cada assinante cai.


:::warning
**Duas caixas que discordam nesses campos falham em silêncio.** A troca põe os assinantes em blocos que a outra nunca usou, e nenhuma das duas registra nada de anormal.

:::

O que não mexe no mapeamento pode diferir sem problema: timeouts, ALGs, clamp de TCP, listas de bypass, limites de sessão e de taxa, encaminhamentos de porta, `block-stride`, alarme de utilização.

Como configurar cada campo está em [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

# 2. `vrrp` nas portas de dentro e de fora

Em cada porta que os vizinhos usam como gateway, declare um roteador virtual (RFC 5798). Dê a ele um endereço de serviço que **nenhuma das duas caixas** tem como endereço próprio. Cada caixa mantém o próprio endereço na porta; o endereço de serviço é o que se move.

**Na caixa A:** prioridade maior, e cada porta acompanhando (`track`) a outra.

```
configure
 interface enp1s0
  ipv4 address 100.64.3.252/22
  vrrp 1 address 100.64.3.254
  vrrp 1 priority 200
  vrrp 1 track enp2s0 decrement 150
  exit
 interface enp2s0
  ipv4 address 198.51.100.2/29
  vrrp 2 address 198.51.100.1
  vrrp 2 priority 200
  vrrp 2 track enp1s0 decrement 150
  exit
```

**Na caixa B:** os **mesmos números de roteador virtual e os mesmos endereços de serviço**, com o endereço próprio de cada porta e uma prioridade **diferente**. A padrão, 100, serve.

```
configure
 interface enp1s0
  ipv4 address 100.64.3.253/22
  vrrp 1 address 100.64.3.254
  vrrp 1 track enp2s0 decrement 150
  exit
 interface enp2s0
  ipv4 address 198.51.100.3/29
  vrrp 2 address 198.51.100.1
  vrrp 2 track enp1s0 decrement 150
  exit
```

| Linha | Faixa | O que faz por você |
|-------|-------|--------------------|
| `vrrp <id> address <A.B.C.D>` | id de 1 a 255 | o endereço que os assinantes (ou o upstream) usam como gateway. Responde ARP com o MAC virtual `00:00:5e:00:01:<id>`, que muda de caixa junto com ele |
| `vrrp <id> priority <n>` | 1 a 254, padrão 100 | quem fica com o serviço: vence a maior |
| `vrrp <id> track <interface> decrement <n>` | 1 a 254 | se a interface acompanhada cai, a caixa anuncia a prioridade menos `n`. Com 200 e `decrement 150`, a caixa A cai para 50 e perde para os 100 da B |

# Três regras do VRRP

* **Sem** `**track**`**, o par sobrevive a uma caixa morta e não a uma caixa surda.** Uma caixa que perdeu o upstream e continua viva seguiria com o endereço de dentro, recebendo os assinantes e sem ter para onde mandá-los.
* **Use prioridades diferentes.** Prioridades iguais funcionam, mas quem decide é o endereçamento, não você: a RFC desempata pelo maior endereço.
* **O intervalo de anúncio não é configurável.** É o padrão da RFC, um segundo, e precisa ser igual nas duas caixas. A tomada leva por volta de três segundos e meio.

# Pool NAT64 no par: o gateway IPv6

Um [pool NAT64](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) no par precisa do gateway IPv6 também. Um endereço IPv6 em `vrrp <id> address` cria, ao lado do roteador IPv4, o roteador virtual IPv6 do mesmo id, com a mesma prioridade, o mesmo `track` e o mesmo `preempt`.

* O primeiro endereço IPv6 tem de ser um link-local (por exemplo `vrrp 1 address fe80::1`, antes do global). O `commit check` recusa um roteador IPv6 sem ele.
* É para esse link-local que os assinantes IPv6, ou o BNG na frente deles, apontam o gateway.
* O MAC virtual dele é `00:00:5e:00:02:<id>`.
* O `track` é por família: um roteador IPv4 que acompanha uma interface sem endereço IPv4 nunca a vê de pé, e o `commit check` avisa nomeando a interface.


:::info
**O endereço virtual não responde ping.** A caixa não liga o modo *accept*, e a RFC 5798 manda não responder ICMP nesse caso. O encaminhamento **através** dele funciona normalmente. A sua monitoração deve pingar o endereço próprio de cada caixa, que é o que diz se ela está viva.

:::

# Próximo passo

[Par: commit, save e a cópia do peer.conf](/s/wiki/doc/par-commit-save-e-a-copia-do-peerconf-PcoR7vlYmx)
