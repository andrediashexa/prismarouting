# O backplane: a rede interna 128.0.0.0/8

Esta página explica a rede interna pela qual os contêineres falam com o sistema, e por que ela fica isolada numa VRF.


:::info
**Em poucas palavras:** o **backplane** é a rede interna da caixa, em 128.0.0.0/8, numa VRF própria (`prisma-bp`, tabela 128) que termina numa rota inalcançável. Assim ela não esconde endereços reais da internet nem deixa pacotes internos vazarem.

:::

# O que é

Os contêineres que precisam de rede própria falam com o sistema por uma rede interna, o **backplane**, em 128.0.0.0/8. É o mesmo prefixo que a Juniper usa entre o motor de roteamento e as placas de linha.

|     |     |
|-----|-----|
| Onde fica | Na VRF `prisma-bp` (tabela 128), **nunca** na tabela principal |
| O sistema | 128\.0.0.1/8 |
| O plano de gerência | 128\.0.0.2 |
| A tabela 128 termina em | Uma rota padrão inalcançável |

# Por que numa VRF

128\.0.0.0/8 é espaço público de verdade. Na tabela principal, a própria caixa perderia os servidores reais nesse prefixo: medido, um servidor em 128.66.0.10 deixou de responder à caixa.

Numa VRF (uma tabela de rotas separada), a caixa e os assinantes continuam alcançando esses endereços normalmente.

# Por que a rota inalcançável

Sem ela, o que a VRF não sabe responder cai na tabela principal, e pacotes com origem no backplane saem da caixa. Medido: sem a rota, dois pacotes de 128.0.0.2 chegaram ao outro lado; com ela, nenhum.

# Como saber se está certo

O autoteste de boot confere o backplane. Quando está certo, diz:

```
  [ ok ] backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table
```

Quando não está, a linha é um `[FAIL]` que nomeia o vazamento:

* uma rota pela bridge do backplane na tabela principal;
* a bridge fora da VRF;
* ou a tabela sem a rota inalcançável.

# Próximo passo

* [O serviço de portas do sistema](/s/wiki/doc/o-servico-de-portas-do-sistema-oL9bqmlWc2)
