# Multi-tenant com VRF

Esta página mostra como atender dois clientes que usam a **mesma faixa de endereços privados** na mesma caixa. Para quem faz atacado, revenda ou opera CGNAT para mais de um cliente.


:::info
**Em poucas palavras:** cada cliente chega por uma interface sua, numa **VRF** sua (uma tabela de rotas separada, como um roteador dentro do roteador). Cada pool nomeia a VRF que atende. Endereços internos podem se repetir entre VRFs; endereços públicos, nunca.

:::

# O problema

Um provedor não escolhe quais endereços privados o CPE dos clientes dele entrega. Dois clientes na mesma caixa vão usar `100.64.0.0/22`.

Antes de um pool poder nomear uma VRF, não havia nada que dissesse a qual dos dois um pacote pertencia. A busca devolvia o **primeiro** pool que reivindicasse o endereço: um cliente era traduzido pelo pool do outro, e o segundo pool não traduzia nada.

# Como fica com VRF

Observe que os dois clientes têm o mesmo endereço interno, mas chegam por interfaces e VRFs diferentes, e saem por endereços públicos diferentes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ca["Cliente A · VRF 1"]
        A["Assinante<br/><small>100.64.0.5</small>"]
    end
    subgraph cb["Cliente B · VRF 2"]
        B["Assinante<br/><small>100.64.0.5</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool cliente-a: vrf 1<br/>pool cliente-b: vrf 2</small>"])
    I["Internet"]
    A -- "chega pela enp5s0" --> P
    B -- "chega pela enp6s0" --> P
    P -- "cliente A sai por 200.150.0.16/30<br/>cliente B sai por 200.150.0.32/30" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

# Como configurar


1. Ponha a interface de cada cliente na VRF dele e do lado de dentro do CGNAT, num `commit` próprio:

```
configure
 interface enp5s0
  vrf 1
  cgnat inside
  exit
 interface enp6s0
  vrf 2
  cgnat inside
  exit
 commit
```


2. Crie um pool por cliente, cada um nomeando a VRF que atende:

```
configure
 nat
  cgnat
   pool cliente-a
    prefix-inside 100.64.0.0/22
    prefix-outside 200.150.0.16/30
    vrf 1
    exit
   pool cliente-b
    prefix-inside 100.64.0.0/22
    prefix-outside 200.150.0.32/30
    vrf 2
    exit
   exit
  exit
 commit
```

| Campo | O que define |
|-------|--------------|
| `vrf <n>` | A VRF cujos assinantes este pool atende |
| `outside-vrf <n>` | A VRF por onde o tráfego traduzido sai, quando difere da do assinante |


:::info
**A VRF precisa existir antes do pool que a nomeia.** O dataplane recusa um pool com `vrf` ou `outside-vrf` de uma tabela que ele ainda não tem. Uma VRF passa a existir quando uma interface é colocada nela. Por isso a interface vem primeiro, num `commit` próprio.

:::


:::warning
`vrf` é campo de **mapeamento**: mudá-lo reconstrói o pool e derruba todas as sessões dele. Defina na criação, não depois.

:::


:::info
**Ausente, o pool atende todas as VRFs.** É isso que significa toda configuração escrita antes de o campo existir, e é uma resposta diferente de `vrf 0`.

:::

# Por onde a resposta volta

A sessão carrega a VRF em que o tráfego do assinante chegou, e a resposta é encaminhada nela.

Sem isso, a resposta seria consultada na **FIB** (a tabela de encaminhamento) da interface por onde chegou, a externa. Numa caixa em que interna e externa são VRFs diferentes, ela seria descartada por falta de rota. O sintoma se lê como "o CGNAT não traduziu", quando na verdade foi consulta na tabela errada.

O `outside-vrf` fica guardado **na sessão**, não é lido do pool a cada pacote: a resposta não pode mudar durante a vida de uma sessão.

# Sobreposição é recusada, não resolvida

Dois pools reivindicando o mesmo endereço interno não é algo que o caminho de dados consiga resolver. Então isso é **recusado na criação do pool**, nomeando o pool com que colide.

| O novo pool... | Resultado | Por quê |
|----------------|-----------|---------|
| Não colide com nenhum pool | Aceito    | —       |
| Colide no inside, com VRFs distintas | Aceito    | A VRF torna a sobreposição legítima |
| Colide no inside, na mesma VRF | **Recusado** | Os dois poderiam responder pelo mesmo pacote |
| Colide no inside, e um dos dois atende todas as VRFs | **Recusado** | Idem    |
| Colide no outside (endereço público) | **Recusado, independente de VRF** | O caminho de volta encontra o pool pelo endereço público e não tem VRF para separar duas respostas |

# Como saber se deu certo

```
show cgnat pool
```

Cada pool aparece com a linha `vrf` que o separa do outro. Depois, com tráfego dos dois clientes, pegue um endereço público e uma porta de cada pool e pergunte quem estava atrás:

```
show cgnat translation 200.150.0.16 1024
show cgnat translation 200.150.0.32 1024
```

Como endereços públicos nunca são compartilhados entre pools, cada resposta sai do pool certo.


:::info
`show cgnat subscriber <endereço>` recebe só o endereço interno, sem VRF. Com o mesmo endereço em duas VRFs, ele responde por **um** dos pools, não pelos dois. Não use essa tela para conferir a separação.

:::


:::success
Dois pools listados, cada um com a sua VRF, e as consultas pelo endereço público de cada pool chegando ao assinante do cliente certo: os clientes estão separados de verdade.

:::

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — `vrf` e `outside-vrf` entre os campos de mapeamento
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) — VRF resolve tenancy, não capacidade
* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) — por que o índice do assinante é por pool
