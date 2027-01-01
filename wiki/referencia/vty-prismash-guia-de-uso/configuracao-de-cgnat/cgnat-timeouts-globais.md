# CGNAT: timeouts globais

Esta página mostra os timeouts globais do CGNAT, que valem para todo pool que não tem timeout próprio.

# Exemplo

```
prisma# [edit nat / cgnat] timeout udp 300
prisma# [edit nat / cgnat] commit
```

Uma sessão UDP parada há 300 segundos sai da tabela, em todo pool que não sobrescreve esse valor.

# Os tipos

Um **timeout** é quanto tempo uma sessão parada fica na tabela antes de ser apagada. `timeout <tipo> <segundos>`, dentro de `cgnat`:

| Tipo | O que expira |
|------|--------------|
| `udp` | sessões UDP  |
| `icmp` | sessões ICMP |
| `tcp-transitory` | TCP em transição |
| `tcp-established` | TCP estabelecido |

* Um pool pode sobrescrever esses valores ([Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6)). Um pool sem timeout próprio herda o global.
* Um nome de timeout que não é um dos quatro é recusado no prompt, com a lista dos que existem.
* Um valor abaixo do piso que a RFC daquele protocolo estabelece é **aplicado** e avisado no `commit`. A decisão é sua; o aviso existe para que você decida sabendo. Os pisos, e o que quebra abaixo de cada um, estão em [Timeouts e os pisos das RFCs](/s/wiki/doc/timeouts-e-os-pisos-das-rfcs-GvPsvW3hLf).

# Próximo passo

* [CGNAT: empréstimo de blocos entre workers (rebalance)](/s/wiki/doc/cgnat-emprestimo-de-blocos-entre-workers-rebalance-WLUAGBp4MT)
