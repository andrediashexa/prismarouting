# Configurar timeouts e a retenção de bloco

Esta página mostra onde configurar cada timeout, global ou por pool, e o `block-holddown` dos pools BPA.


:::info
**Em poucas palavras:** os quatro timeouts com piso vão em `nat` > `cgnat` (global) ou dentro do pool (sobrescreve o global). Quatro timeouts só existem no pool. Todos são aplicados no lugar: não derrubam sessão.

:::

# Global

No nível `nat` > `cgnat`, só os quatro timeouts com piso:

```
configure
 nat
  cgnat
   timeout udp 300
   timeout icmp 60
   timeout tcp-transitory 240
   timeout tcp-established 7440
   exit
  exit
 commit
```

Esses globais valem também para os pools NAT64. Os pools NAT64 ficam em `nat` > `nat64`, mas os timeouts, as interfaces e o log são os de `nat` > `cgnat`, divididos pelos dois.

# Por pool

O valor do pool sobrescreve o global; ausente, herda. Um pool aceita os quatro timeouts globais e mais quatro que só existem nele:

```
configure
 nat
  cgnat
   pool residencial
    timeout udp 300
    timeout tcp-syn 60
    timeout gre 3600
    timeout port-holddown 8
    timeout alg-expect 30
    exit
   exit
  exit
 commit
```

| Timeout só de pool | Padrão | O que expira |
|--------------------|-------:|--------------|
| `tcp-syn`          | 20 s   | TCP meio-aberto, antes do handshake completar |
| `gre`              | 1800 s | O mapeamento GRE de uma chamada PPTP, ocioso |
| `port-holddown`    | 4 s    | Quanto tempo uma porta liberada espera antes de ser reusada |
| `alg-expect`       | 60 s   | Quanto tempo uma porta de mídia anunciada por um ALG espera pelo primeiro pacote |

O `port-holddown` existe para que um segmento atrasado da conexão que acabou não caia na conexão nova que pegou a mesma porta. O assinante veria isso como um reset que ninguém consegue reproduzir. A porta volta para o bloco do **mesmo** assinante, então isso não mexe em quem responde por ela.

# Retenção de bloco, em BPA

Num pool BPA (`mode bpa`), um bloco que ficou ocioso não volta para o pool na hora. Ele fica reservado ao assinante por `block-holddown` segundos, configurado globalmente em `nat` > `cgnat`. O padrão é 120 s.

```
configure
 nat
  cgnat
   block-holddown 120
   exit
  exit
 commit
```

* É a principal alavanca do volume de log. Cada liberação e cada nova alocação são um registro IPFIX. Com uma retenção curta demais, um assinante que pausa entre dois pacotes libera e realoca o bloco o tempo todo: dois registros a mais no coletor a cada pausa.
* O valor mínimo aceito é 1 s.
* Num pool determinístico, vale só para os blocos da `reserve`: o bloco que a fórmula dá a cada assinante nunca é liberado.

Todos esses ajustes são **aplicados no lugar**: não derrubam sessão.

# Como saber se deu certo

```
show this
```

* Dentro de `nat` > `cgnat`, ou dentro do pool, `show this` mostra os timeouts configurados naquele nível.
* O `commit` marca **todo valor abaixo do piso** no momento em que a mudança é aplicada, global e por pool, com as sobrescritas já resolvidas. Assim o estado fica visível a quem não sabia que devia perguntar.


:::success
Nenhum valor marcado abaixo do piso, e `show cgnat top` mostrando os assinantes longe do limite do bloco: o pool está dimensionado sem precisar apertar timeout.

:::

# Ver também

* [Timeouts e os pisos das RFCs](/s/wiki/doc/timeouts-e-os-pisos-das-rfcs-GvPsvW3hLf) — a visão geral e os pisos
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos por pool
