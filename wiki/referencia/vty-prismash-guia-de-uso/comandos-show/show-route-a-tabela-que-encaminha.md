# show route: a tabela que encaminha

Esta página mostra como ver o que a caixa realmente faz com um pacote. Use quando a rota parece certa e o tráfego não passa.


:::info
**Em poucas palavras:** `show route` responde pela tabela do **dataplane** (a que encaminha). `show ip route` responde pela do **FRR** (o programa de roteamento). Quando as duas podem discordar, `show route verbose` compara as duas e aponta a diferença.

:::

# Exemplo

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```

| Coluna | O que significa |
|--------|-----------------|
| `Destination` | O destino (prefixo) |
| `Next hop` | Para quem o pacote vai; `-` numa rede conectada |
| `Interface` | Por onde o pacote sai |
| `Kind` | O tipo de entrada, por exemplo `forward` ou `connected` |

A última linha conta as entradas que carregam tráfego.

# Os comandos

| Comando | Mostra |
|---------|--------|
| `show route` | A tabela de encaminhamento do VPP: o que esta caixa realmente faz com um pacote |
| `show route verbose` | A FIB do VPP e a RIB do FRR lado a lado, **marcando onde discordam** |
| `show route <prefixo>` | O mesmo, para um destino |

A **FIB** é a tabela que encaminha, no dataplane. A **RIB** é a tabela que o roteamento calculou.


:::warning
`show ip route` responde pela tabela do **FRR**, não pela que encaminha. Numa caixa que está descartando o tráfego, a rota aparece presente e correta ali.

Quando o tráfego não passa e a rota parece certa, `show route verbose` é o comando: ele compara as duas tabelas e diz qual prefixo está numa e não na outra.

:::

# Ver também

* [show bgp, ospf e isis: a adjacência e o que chegou a encaminhar](/s/wiki/doc/show-bgp-ospf-e-isis-a-adjacencia-e-o-que-chegou-a-encaminhar-5i1cSGx8fh) — quantos prefixos de cada protocolo chegaram ao dataplane
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
