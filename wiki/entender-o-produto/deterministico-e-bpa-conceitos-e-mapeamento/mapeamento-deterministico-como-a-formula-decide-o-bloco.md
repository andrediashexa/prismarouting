# Mapeamento determinístico: como a fórmula decide o bloco

Esta página mostra a conta que o modo determinístico faz para achar o endereço público e o bloco de cada assinante, e as regras que vêm com ela. Leia antes de mexer em prefixos, `block-size`, `policy` ou `reserve`.


:::info
**Em poucas palavras:** o bloco é uma **conta**, não uma tabela. A conta funciona nos dois sentidos (assinante para porta e porta para assinante). Por isso não há log, e por isso mudar a definição do pool muda o resultado para todos.

:::

# A conta

Um pool define dois **conjuntos de endereços** (os internos, dos assinantes, e os públicos) e um tamanho de bloco. Cada conjunto é uma lista de prefixos, possivelmente não contíguos. A caixa numera os endereços de cada conjunto em sequência, de 0 até a quantidade menos um: é o **índice denso** `[0, quantidade)`.

Observe no desenho que o índice do assinante vira, pela `policy`, um índice de endereço público e um índice de bloco. A seta tracejada lembra que a mesma conta, feita ao contrário, volta da porta ao assinante.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    A["Assinante<br/><small>100.64.0.5</small>"]
    B["Índice denso<br/><small>sub_idx = 5</small>"]
    C{"policy"}
    D["pub_idx = sub_idx mod n_pub<br/>blk_idx = sub_idx div n_pub"]
    E["pub_idx = sub_idx div blocos_por_ip<br/>blk_idx = sub_idx mod blocos_por_ip"]
    F(["<b>Endereço público<br/>+ faixa de portas</b>"])
    A -- "vira um número" --> B
    B --> C
    C -- "interleaved" --> D
    C -- "blocked" --> E
    D -- "dá" --> F
    E -- "dá" --> F
    F -. "a mesma conta, ao contrário" .-> A
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class F prisma
```

Em BPA não há essa conta para o assinante: o bloco vem de uma lista de blocos livres, e só o registro exportado liga o bloco a quem o recebeu.

# Regras que a conta impõe

* **Prefixos dentro de um conjunto não podem se sobrepor.** Sobreposição quebra a **bijeção** endereço↔índice (a correspondência de um para um). Bijeção quebrada significa **um assinante registrado como outro**: falha de conformidade legal, não apenas bug. Prefixos sobrepostos são recusados na configuração.
* Um prefixo `/0` é recusado: "todos os endereços" não é um pool.
* `block-size` **precisa ser potência de dois.**
* A capacidade de um pool não passa de 2^28 assinantes.

# `interleaved` ou `blocked`

| `policy` | Onde caem assinantes vizinhos | Por quê escolher |
|--------|-------------------------------|------------------|
| `interleaved` (padrão) | Em endereços públicos **diferentes** | Se um endereço público entrar em blacklist, o dano se espalha fino em vez de derrubar um bairro inteiro atrás de uma OLT |
| `blocked` | No **mesmo** endereço público | Útil quando se quer concentrar, mas concentra também o risco de reputação |

# A reserva: a única exceção

No determinístico, a fórmula entrega **todos** os blocos a algum assinante. Não sobra bloco para quem enche o seu: sem mais nada, o pacote é descartado.

`reserve <n>` separa **n blocos de cada endereço público** da fórmula e os entrega a assinantes que encheram o próprio bloco.

* Esses blocos são exatamente os que o algoritmo **não** produz. A configuração não responde por eles, então cada um é exportado como uma alocação, igual a um bloco de BPA.
* A `reserve` faz parte da definição do pool. Mudá-la remapeia os assinantes, porque tira capacidade da fórmula.

# A consequência que mais derruba rede


:::warning
**O mapeamento determinístico é aritmético, não uma tabela.** Não existe registro de alocação para consultar, e isso significa que **mudar a definição do pool muda a função**.

:::

Não ter tabela é o ponto inteiro do modo: é o que dispensa o log de alocação e, junto com isso, o que deixa as duas direções do tráfego serem divididas entre workers sem lock nenhum.

Acrescentar um prefixo público move **todos** os assinantes naquele instante e encerra todas as sessões do pool. Nada é corrompido e respostas passadas continuam resolvíveis, mas:

* todos os clientes caem ao mesmo tempo;
* a máquina não reporta nada de anormal, porque nada de anormal aconteceu.

Por isso:

* o `commit` recusa mudanças assim até que sejam pedidas pelo nome, com `commit remap`;
* a conta (quantos assinantes se movem, e para onde alguns deles vão) sai no `commit check`, antes de qualquer coisa acontecer, e de novo na recusa do `commit`.

# Próximo passo

* [Workers e handoff: por que cada assinante tem um dono](/s/wiki/doc/workers-e-handoff-por-que-cada-assinante-tem-um-dono-ECS4BtnKVe)
