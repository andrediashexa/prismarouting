# Montar um par ativo/standby

Esta página mostra como pôr duas caixas Prisma Routing sustentando o mesmo endereço de serviço, uma ativa e outra de reserva, e como provar que a troca funciona antes de precisar dela. É para quem já tem as duas caixas instaladas e encaminhando. O porquê de cada escolha está em [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic).


:::info
**O par preserva endereço, não conexão.** Não existe sincronismo de sessão: as conexões em curso caem na troca, como em qualquer NAT.

* Num pool **determinístico**, o assinante volta no **mesmo endereço público e no mesmo bloco de portas**, porque o bloco é uma fórmula da configuração.
* Num pool **BPA** (alocação dinâmica), a caixa que assume não sabe que blocos a outra tinha entregue: o assinante recebe **um bloco novo**, alocado e registrado pela caixa que assumiu.

:::

# Como o par funciona

As duas caixas usam **VRRP**, um protocolo em que dois roteadores dividem um endereço de gateway "virtual". Quem tem a maior prioridade é o **mestre** e responde por esse endereço; a outra fica de reserva (**backup**) ouvindo os anúncios. Se os anúncios param, a reserva assume o endereço.

Observe no desenho que os assinantes e o upstream nunca mudam de gateway: quem muda é a caixa que responde por ele.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    S["Assinantes<br/><small>gateway 100.64.3.254</small>"]
    subgraph par["Par ativo/standby"]
        A(["<b>Caixa A</b><br/><small>prioridade 200, mestre</small>"])
        B(["<b>Caixa B</b><br/><small>prioridade 100, reserva</small>"])
    end
    U["Upstream<br/><small>aponta para 198.51.100.1</small>"]
    S -- "usa o endereço virtual" --> A
    S -. "se A falha, o mesmo<br/>endereço passa para B" .-> B
    A -- "tráfego traduzido" --> U
    B -. "assume em cerca<br/>de 3,5 s" .-> U
    A <-. "anúncios VRRP<br/>a cada segundo" .-> B
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A,B prisma
```

# Os nomes nos exemplos

* A caixa **A** é a que deve ficar com o serviço; a caixa **B** é a reserva.
* `enp1s0` é a porta de dentro (assinantes) e `enp2s0` a porta de fora (upstream). Troque pelos nomes das suas caixas.

Os nomes das portas não precisam ser iguais nas duas: o par é casado pelo número do roteador virtual e pelo endereço, nunca pelo nome da interface.

# Roteiro

| Passos | Página | O que ela responde |
|--------|--------|--------------------|
| 1 e 2  | [Par: pools iguais e VRRP nas duas portas](/s/wiki/doc/par-pools-iguais-e-vrrp-nas-duas-portas-4ARMJmZHsW) | O que tem de ser igual nas duas caixas, e as linhas `vrrp` de cada uma |
| 3 e 4  | [Par: commit, save e a cópia do peer.conf](/s/wiki/doc/par-commit-save-e-a-copia-do-peerconf-PcoR7vlYmx) | O que o `commit check` recusa, e como uma caixa passa a conhecer a outra |
| 5 a 7  | [Par: conferir o par](/s/wiki/doc/par-conferir-o-par-HjbMQphw2I) | `show cgnat ha`, `show interface` e o autoteste do boot |
| 8 e 9  | [Par: mudar pools e voltar ao mestre](/s/wiki/doc/par-mudar-pools-e-voltar-ao-mestre-X5vmt12bX4) | `commit diverge` numa ampliação, e o `preempt` |
| 10     | [Par: testar a troca](/s/wiki/doc/par-testar-a-troca-iZzvsUkCbB) | O teste de janela que prova o par antes de precisar dele |

# Como saber se deu certo

Nas duas caixas:

```
show cgnat ha
```


:::success
Uma caixa com `master, holding the address` e a outra com `backup` em cada roteador virtual; na seção do par, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`; no fim, `the two boxes map every subscriber to the same public address and the same port block`; e a data em `copied` posterior à última mudança da outra caixa. No console do boot, a linha `[ ok ] every virtual router the saved configuration names is on the dataplane`.

:::
