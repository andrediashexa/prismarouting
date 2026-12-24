# Par ativo/standby com VRRP

Duas caixas sustentando o mesmo endereço de serviço: a caixa A fica com os assinantes e o upstream, a B espera. Se a A morre, ou perde o upstream, a B assume o endereço em cerca de três segundos e meio.

## O que você vai montar

```mermaid
flowchart LR
    S["Assinantes<br/>gateway 100.64.3.254"] --> A["Caixa A · prioridade 200<br/>enp1s0 100.64.3.252<br/>enp2s0 198.51.100.2"]
    S --> B["Caixa B · prioridade 100<br/>enp1s0 100.64.3.253<br/>enp2s0 198.51.100.3"]
    A --> U["Upstream<br/>gateway 198.51.100.1"]
    B --> U
```

Os endereços `100.64.3.254` (dentro) e `198.51.100.1` (fora) são os de serviço, e se movem entre as caixas; cada caixa mantém o próprio endereço na porta. O par preserva **endereço**, não conexão: as sessões em curso caem na troca. Num pool determinístico o assinante volta no mesmo endereço público e no mesmo bloco de portas.

## A configuração completa

As duas caixas levam **o mesmo pool**, campo a campo: duas caixas que discordam nele falham em silêncio, e a troca põe os assinantes em blocos que a outra nunca usou. Só mudam o endereço próprio de cada porta e a prioridade.

### Caixa A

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

### Caixa B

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

O roteamento (a rota default e o anúncio do pool, como no [exemplo determinístico](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq)) vai igual nas duas caixas, com o próximo salto no endereço de serviço do upstream.

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `vrrp 1`, `vrrp 2` | o número do roteador virtual de cada porta | tem de ser o **mesmo** nas duas caixas; o par é casado pelo número e pelo endereço, nunca pelo nome da placa |
| `100.64.3.254`, `198.51.100.1` | os endereços de serviço | nenhuma das duas caixas pode tê-los como endereço próprio |
| `priority 200` | a prioridade da caixa que deve ficar com o serviço | a B fica com a padrão, 100; **prioridades diferentes**, senão decide o endereçamento |
| `decrement 150` | quanto cai a prioridade se a outra porta cair | com 200 e 150, a A anuncia 50 e perde para os 100 da B |


:::warning
**Sem** `**track**`**, o par sobrevive a uma caixa morta e não a uma caixa surda.** Uma caixa que perdeu o upstream e continua viva ficaria com o endereço de dentro, recebendo os assinantes sem ter para onde mandá-los.

:::


:::info
**O endereço virtual não responde ping.** Monitore o endereço próprio de cada caixa. O encaminhamento através dele funciona normalmente.

:::

## Como aplicar


1. `configure` e cole o bloco de cada caixa na sua.
2. `commit check`, depois `commit`, nas duas.
3. `save` nas duas.
4. Copie o arquivo que o `save` da A gravou para `/etc/prisma-routing/peer.conf` da B, e o da B para a A. Sem isso uma caixa não confere a outra.

# Como conferir

```
prisma> show cgnat ha
prisma> show interface enp1s0
```

* Na caixa A, cada roteador virtual diz `master, holding the address`; na B, `backup`.
* Na seção do par, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`.
* No fim, `the two boxes map every subscriber to the same public address and the same port block`.


:::success
Uma caixa em `master`, a outra em `backup`, o par casado e os pools iguais. Antes de precisar do par, prove a troca numa janela: tire o cabo do upstream da caixa A e veja a B assumir.

:::

# Ver também

* [Montar um par ativo/standby](/s/wiki/doc/) — o passo a passo, com a troca testada, `commit diverge` e o `preempt`
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — por que o par é assim
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos que as duas caixas têm de ter iguais
