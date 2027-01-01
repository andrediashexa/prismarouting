# NAT64: registros e consultas

Esta página mostra como um assinante NAT64 aparece nos registros e quais comandos respondem "quem estava atrás deste endereço e porta".


:::info
**Em poucas palavras:** o logging é o mesmo do CGNAT. A diferença é que o assinante é **sempre** nomeado pelo prefixo delegado. Para consultar, use `show nat64`; para a caixa inteira, `show cgnat`.

:::

# Como os registros ficam

O logging é configurado em `cgnat` e segue as mesmas regras do CGNAT. O resto está em [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq).

O assinante aparece **sempre pelo prefixo delegado**, nunca pelo índice interno que a conta do pool usa. Esse índice, lido como endereço IPv4, apontaria um cliente que não tem nada a ver.

| Onde | Como o assinante NAT64 aparece |
|------|--------------------------------|
| IPFIX | um template próprio: `sourceIPv6Address` (o endereço de rede do prefixo) e `sourceIPv6PrefixLength` (o `subscriber-length`) no lugar do endereço IPv4 de origem, com o endereço público, o início e o fim do bloco e o pool |
| Syslog | `subscriber="2001:db8:1200:ab00::/56"` |
| RADIUS | o Delegated-IPv6-Prefix é o que liga o prefixo a uma pessoa |
| Trilha de configuração (`show cgnat history`) | o pool registrado pelo prefixo interno IPv6, pelo `subscriber-length` e pelo `nat64-prefix`; isso permite recalcular o mapeamento de qualquer instante |

Os eventos são os mesmos do IPv4: alocação, liberação e bloco esgotado. O bloco esgotado é registrado uma vez por intervalo, por mais pacotes que sejam recusados.


:::info
**Pool determinístico não gera evento de bloco**, como no IPv4. O mapeamento é a fórmula mais a configuração datada na trilha. Para responder a uma ordem judicial sobre um pool determinístico, a prova é a trilha; num pool `mode bpa`, é o registro exportado.

:::

# Consultar e limpar

Os comandos `show nat64` respondem só por NAT64. Se você pergunta por um assinante IPv4, ou por um endereço público de um pool CGNAT, eles recusam e dizem qual `show cgnat` responde.

O `show cgnat` continua mostrando a caixa inteira: NAT44 e NAT64 dividem a tabela de sessões, os blocos e o espaço público.

| Comando | O que responde |
|---------|----------------|
| `show nat64 pool` | os pools NAT64 como o dataplane os tem, os que trazem uma linha `inside6`. Sem nenhum, a resposta é `no NAT64 pools configured` |
| `show nat64 subscriber <endereço IPv6>` | tudo sobre um assinante, por **qualquer** endereço dentro do prefixo dele: o endereço público e o bloco |
| `show nat64 translation <endereço público> <porta>` | quem estava atrás daquele endereço e porta: o prefixo do assinante, o pool e o bloco. Num pool determinístico, vale para qualquer instante (é a fórmula). Num pool `mode bpa`, só para agora; para o passado, a resposta é o registro |
| `clear nat64 subscriber <endereço IPv6>` | encerra todas as sessões de um assinante, por qualquer endereço do prefixo. Num pool `mode bpa`, o bloco volta a ficar livre depois do hold-down |
| `show cgnat top`, `blocks`, `forward`, `alg`, `drops`, `memory` | os dois tipos de pool juntos; o `top` nomeia o assinante NAT64 pelo prefixo |

# Como saber se deu certo


1. Confira que o pool chegou ao dataplane:

   ```
   show nat64 pool
   ```

   O pool aparece com a linha `inside6`.
2. Consulte um assinante por qualquer endereço do /56 dele:

   ```
   show nat64 subscriber 2001:db8:1200:ab00::10
   ```

   A resposta traz o endereço público e o bloco dele.
3. Gere tráfego desse assinante para um destino IPv4 e confira o caminho de volta, com um endereço público e uma porta que estejam no bloco dele:

   ```
   show nat64 translation 203.0.113.3 44100
   ```

   A resposta é o prefixo do assinante. O `show cgnat top` mostra o assinante pelo prefixo, com as portas em uso.
4. No coletor, o registro de um pool `mode bpa` traz o prefixo: `sourceIPv6Address` e `sourceIPv6PrefixLength` no IPFIX, `subscriber="…/56"` no syslog.


:::success
Pool listado em `show nat64 pool`, o assinante com o bloco certo em `show nat64 subscriber`, a tradução respondendo pelo prefixo dele e o coletor recebendo o registro com o prefixo: seus assinantes só IPv6 estão saindo pelo mesmo espaço público do CGNAT, e cada porta continua respondível.

:::

# Ver também

* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd)
