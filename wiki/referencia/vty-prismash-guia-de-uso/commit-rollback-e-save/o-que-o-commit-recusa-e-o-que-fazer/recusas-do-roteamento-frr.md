# Recusas do roteamento (FRR)

Estas recusas vêm do roteamento, que roda no **FRR** (o conjunto de programas de roteamento da caixa: BGP, OSPF, IS-IS, rotas estáticas). Atenção: duas delas são descobertas **depois** de aplicar, e nelas o resto do commit já está em vigor.

| Mensagem | Algo foi aplicado? |
|----------|--------------------|
| `routing is configured and FRR is not answering` | não                |
| `FRR accepted <n> statement(s) of this commit and did not keep them` | **sim, o resto do commit** |
| `the routing half of this commit reached FRR and changed nothing` | **sim, o CGNAT e a configuração da própria caixa** |

# `routing is configured and FRR is not answering`

**O que quer dizer:** há configuração de roteamento na candidata e o roteamento não responde. Aplicar agora significaria perder em silêncio tudo o que é de roteamento. A recusa vem em três linhas, e a segunda e a terceira dizem para onde **não** olhar:

```
error: routing is configured and FRR is not answering
    'systemctl status frr' and its journal say why; blaming the configuration
    for a daemon that is not running sends somebody to debug the wrong thing
```

**O que fazer:** veja `systemctl status frr` e o journal dele. A configuração não é o problema. Um daemon que não está de pé não recusa nada, não responde nada e não deixa log nenhum na candidata; quem for procurar o erro na configuração vai procurar muito tempo.

# `FRR accepted <n> statement(s) of this commit and did not keep them`

**Esta é a recusa diferente.** Ela não é decidida antes de aplicar. A caixa entregou a configuração ao roteamento, leu de volta o que ele guardou, e descobriu que parte não está lá. A descoberta só existe depois de aplicar.

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    router static / 203.0.113.0/24 next-hop blackhole
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```


:::warning
**Nada foi desfeito, e o resto do commit está em efeito.** Isso contradiz o que vale para todas as outras recusas. O CGNAT e a configuração da própria caixa estão aplicados. Quem sair daqui achando que a caixa está como estava vai diagnosticar a caixa errada.

:::

* As sentenças recusadas aparecem uma por linha, com o bloco a que pertencem.
* As marcadas com `<- not checked` são as que esta caixa repassou sem ler: não têm gramática aqui, foram para o roteamento palavra por palavra, e são as que o roteamento tem mais chance de ter descartado.

**O que fazer:**


1. `rollback 1` carrega a revisão anterior na candidata; você a aplica com `commit`, como qualquer outra.
2. Para comparar as duas configurações que divergiram: `show configuration` mostra a desta caixa; `start shell` e depois `vtysh -c "show running-config"` mostra a do FRR.

# `the routing half of this commit reached FRR and changed nothing`

A irmã da anterior, também descoberta **depois** de aplicar. O CGNAT e a configuração da própria caixa estão em efeito, e nenhuma das sentenças novas de roteamento pegou. A caixa lista até cinco delas e diz as duas causas prováveis:

```
error: the routing half of this commit reached FRR and changed nothing
    all 2 new statement(s) are still outstanding
```

**As causas:**

* A comum é um daemon de roteamento parado — `show version` diz quais estão de pé.
* A outra é inofensiva: sentenças que repetem o valor padrão do próprio roteamento, que ele não guarda.

Nos dois casos a caixa não escreve `commit complete`, porque essa é a frase sobre a qual se constrói todo diagnóstico seguinte.

# Ver também

* [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) — todas as mensagens
* [Política de roteamento: o que a VTY confere](/s/wiki/doc/politica-de-roteamento-o-que-a-vty-confere-yGZG5dl8ao) — o que `commit complete` passou a significar
