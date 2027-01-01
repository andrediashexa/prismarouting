# Alta disponibilidade

Esta página explica o que acontece quando a caixa cai, como funciona o par ativo/standby, o que a troca preserva e o que ela derruba. Para quem está desenhando redundância.


:::info
**Ativo/standby está implementado.** Duas caixas sustentam um endereço de serviço entre elas com **VRRP** (RFC 5798) **na interface do dataplane**. VRRP é o protocolo em que duas caixas combinam qual delas responde por um endereço de gateway; se a ativa some, a outra assume o endereço. A verificação de aceitação (duas instâncias, três formas de perder a ativa) passa inteira.

**O que continua não existindo é sincronismo de sessão.** Conexões em curso caem no failover, como caem em qualquer NAT. O que não muda é o endereço público e o bloco de portas do assinante.

:::

# O par em um desenho

Observe que os assinantes e o trânsito apontam para endereços **virtuais**, que nenhuma das duas caixas tem como endereço próprio. Quem está ativa responde por eles; a outra espera.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        SUB["Assinantes<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Par ativo/standby"]
        A(["<b>Prisma A</b><br/><small>ativa, prioridade 200</small>"])
        B["Prisma B<br/><small>standby, prioridade 100</small>"]
    end
    subgraph inet["Internet"]
        T["Trânsito"]
    end
    SUB -- "manda para o endereço virtual" --> A
    A -- "tráfego traduzido" --> T
    T -- "volta pelo endereço virtual público" --> A
    A -. "anúncio VRRP a cada segundo" .-> B
    B -. "se A cair, assume os endereços virtuais<br/>com o mesmo endereço público e bloco" .-> SUB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class A prisma
```

# O que o modo determinístico dá de graça

Num CGNAT convencional, o mapeamento assinante → (IP público, porta) é resultado de alocação dinâmica. Ele existe **apenas** na tabela da caixa que o criou. Um standby não sabe de nada, e um failover muda o endereço público de todo mundo.

No determinístico, o mapeamento sai de uma fórmula sobre a configuração do pool. A caixa standby, com a mesma configuração, chega ao mesmo resultado sem trocar nenhuma mensagem com a ativa.

| Depois do failover | NAT convencional | CGNAT determinístico |
|--------------------|------------------|----------------------|
| IP público do assinante | Muda             | **Não muda**         |
| Bloco de portas    | Muda             | **Não muda**         |
| Conexões em curso  | Caem             | Caem                 |
| Conexões novas     | Precisam de alocação nova | Funcionam de imediato |
| Estado a sincronizar para o acima | A tabela inteira | **Nenhum**           |

A linha que importa: conexões em curso caem nos dois casos, mas no determinístico elas se restabelecem **no mesmo endereço público**. Para o assinante, "caiu e voltou" é bem diferente de "caiu, voltou e agora meu IP é outro". A segunda quebra tudo que dependia do endereço.

Isso não é HA. É o piso de onde a HA parte, e ele já é mais alto que o usual.


:::warning
**Isso vale para pools determinísticos.** Um pool BPA (`mode bpa`) aloca blocos sob demanda, e a caixa que assume não sabe o que a outra alocou. Nele, a troca se comporta como a coluna do NAT convencional: o assinante volta com outro bloco, e possivelmente outro endereço público.

:::

# O que ainda falta

Preservar conexões em curso exige sincronizar a tabela de sessões, porque o caminho de volta precisa da **porta privada**, e nenhuma fórmula produz isso.

| Desenho | Custo | O que preserva |
|---------|-------|----------------|
| Ativo/standby sem sincronismo (o que existe) | \~zero | Endereço público e bloco; conexões caem |
| Sincronismo de sessão por multicast | Alto: cada criação e remoção de sessão vira mensagem | Conexões em curso |
| Ativo/ativo com particionamento de assinantes | Médio | Metade do tráfego não afetada por uma falha |

O sincronismo de sessão é o único que preserva conexões, e o mais caro. Numa caixa de 200 mil assinantes com centenas de sessões cada, replicar toda criação e remoção é um fluxo de plano de controle comparável ao próprio log.

O **modo dinâmico (BPA)** acrescenta um requisito: a alocação de blocos teria de ser coordenada, ou as duas caixas alocariam blocos diferentes ao mesmo assinante. Nada disso existe hoje.


:::warning
**A igualdade de configuração não pode ser pulada.** No modo determinístico, duas caixas com configuração diferente falham **em silêncio**: o failover começa a mapear assinantes para blocos errados sem erro visível, e os logs das duas caixas parecem perfeitamente saudáveis. Igualdade de configuração é requisito, não conveniência.

:::

# Páginas desta parte

| Página | Responde |
|--------|----------|
| [Par VRRP: como o roteador virtual funciona](/s/wiki/doc/par-vrrp-como-o-roteador-virtual-funciona-GnyDlW3fdG) | A configuração do par, por que o VRRP roda no dataplane e o MAC virtual |
| [Par VRRP: IPv6, track, ping e mudanças](/s/wiki/doc/par-vrrp-ipv6-track-ping-e-mudancas-tP0TlKFw8e) | IPv6/NAT64, `track`, por que o endereço virtual não responde ping, preempção e o custo de mudar um roteador |
| [O que o teste de aceitação mede](/s/wiki/doc/o-que-o-teste-de-aceitacao-mede-EvOmKd42oO) | As falhas testadas, quanto tempo a troca leva e o que não foi medido |
| [Conferir se as duas caixas concordam](/s/wiki/doc/conferir-se-as-duas-caixas-concordam-Q5ulzq8qlE) | O `peer.conf`, o `show cgnat ha` e a recusa `commit diverge` |
| [Quais campos precisam ser iguais nas duas caixas](/s/wiki/doc/quais-campos-precisam-ser-iguais-nas-duas-caixas-qlM2daMS5H) | Os campos de mapeamento, os que podem diferir e o que a conferência nunca afirma |
| [Operar o par no dia a dia](/s/wiki/doc/operar-o-par-no-dia-a-dia-t82sb0gWWo) | Os cuidados de rotina: copiar o `peer.conf`, conferir, monitorar o endereço certo |

# Ver também

* [Montar um par ativo/standby](/s/wiki/doc/montar-um-par-ativostandby-CkNb7AvtnG) — os passos, na ordem, com o que conferir em cada um
* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) — por que a fórmula dispensa sincronismo
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) — o outro lugar onde configuração idêntica importa
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — *Fazer manutenção numa caixa que faz par*
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — a recusa `commit diverge` por inteiro
* [Prisma Routing — visão geral](/s/wiki/doc/prisma-routing-visao-geral-cNtWoccoy5) — o estado de cada componente
