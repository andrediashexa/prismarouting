# Configurar o CGNAT passo a passo

Este roteiro leva você da caixa instalada até o primeiro assinante navegando traduzido, numa ordem que dá para seguir no console. Cada passo traz o que digitar, o que a caixa responde e como saber que deu certo antes de ir para o próximo. As telas foram tiradas de uma caixa rodando esta versão, com um assinante de verdade atrás dela.

O **CGNAT** faz muitos assinantes com endereço privado saírem para a internet compartilhando poucos endereços públicos. Cada assinante ganha um **bloco de portas** num endereço público: um pedaço só dele da faixa de portas.


:::info
**Em poucas palavras:** enderece as portas, crie o pool, diga qual porta é de dentro e qual é de fora, aplique, anuncie o prefixo público e grave. No modo dinâmico, configure também o coletor de logs.

:::

# A topologia do exemplo

Observe por onde o assinante entra, onde o endereço é trocado e por onde ele sai:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        S["Assinante<br/><small>100.64.0.5</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool residencial<br/>203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "endereço privado<br/>entra por enp1s0 (inside)" --> P
    P -- "sai como 203.0.113.x<br/>por enp2s0 (outside)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

Troque os números do exemplo pelos seus:

| O quê | No exemplo | No seu caso |
|-------|------------|-------------|
| Rede dos assinantes (atrás da caixa) | `100.64.0.0/22` | O que o seu BNG/OLT entrega. `100.64.0.0/10` é o espaço reservado para isso |
| Endereços públicos do pool | `203.0.113.0/28` | Um prefixo seu, que **não** está configurado em interface nenhuma |
| Porta dos assinantes | `enp1s0`   | A placa virada para o BNG |
| Porta de saída | `enp2s0`, com `198.51.100.2/30` | A placa virada para o upstream |

# Antes de começar: três decisões

**1. Determinístico ou dinâmico.** É a decisão que muda o que você deve à justiça depois.

* **Tem endereço público para todos os assinantes ao mesmo tempo?** Use `mode deterministic`. O bloco de cada um sai de uma fórmula, e a prova de quem usava uma porta é a própria configuração.
* **Não tem?** Use `mode bpa`. O bloco é entregue sob demanda. Exige um coletor IPFIX (o servidor que recebe os registros de alocação): sem ele, não há como dizer quem usava a porta.

**2. Quantas portas cada assinante ganha** (`block-size`, potência de dois). 512 é um bom começo para residencial. Menos que isso enche com um console de jogo e uma TV ligados. Mais que isso gasta endereço público.

**3. Quantos endereços públicos você precisa.** No determinístico, cada endereço público atende `portas ÷ block-size` assinantes. Com `ports 1024 65535` são 64.512 portas: blocos de 512 dão **126 assinantes por endereço público**. O `/28` do exemplo tem 16 endereços, então comporta 2.016 assinantes, e a rede interna de `/22` tem 1.024. Sobra.

| Assinantes | block-size | Endereços públicos | Prefixo |
|------------|------------|--------------------|---------|
| 1\.000     | 512        | 8                  | `/29`   |
| 10\.000    | 512        | 80                 | `/25`   |
| 200\.000   | 512        | 1\.588             | `/21`   |


:::warning
**A interface de gerência nunca entra no CGNAT**, nem como `inside` nem como `outside`. Se você administra a caixa pela rede, anote agora por qual placa, e não a use em nenhum passo deste roteiro.

:::

# Roteiro

| Passo | Página | O que você faz |
|-------|--------|----------------|
| 1     | [CGNAT 1: portas e rota de saída](/s/wiki/doc/cgnat-1-portas-e-rota-de-saida-uLwEgRp7d5) | Vê as placas, endereça as duas portas e cria a rota default |
| 2     | [CGNAT 2: o pool e os lados](/s/wiki/doc/cgnat-2-o-pool-e-os-lados-a79JF7peZU) | Cria o pool e marca qual porta é `inside` e qual é `outside` |
| 3     | [CGNAT 3: conferir e aplicar](/s/wiki/doc/cgnat-3-conferir-e-aplicar-iFGgaQ0URd) | Revisa a mudança, valida com `commit check` e aplica |
| 4     | [CGNAT 4: anunciar o pool e gravar](/s/wiki/doc/cgnat-4-anunciar-o-pool-e-gravar-zOa8krZcCl) | Faz a internet saber voltar para o pool e grava em disco |
| 5     | [CGNAT 5: o coletor IPFIX](/s/wiki/doc/cgnat-5-o-coletor-ipfix-YL4fQsNv6U) | Só no modo dinâmico: exporta os registros de alocação |
| 6     | [CGNAT 6: conferir com um assinante](/s/wiki/doc/cgnat-6-conferir-com-um-assinante-TCce3EqkdN) | Vê o pool, o assinante e responde "quem usava esta porta" |

# Como saber se deu certo

Antes de considerar o CGNAT pronto:

- [ ] `show interface terse` mostra as duas portas `up up`, com os endereços certos
- [ ] o upstream responde ao `ping`
- [ ] `commit check` passa sem erro, e sem o aviso de prefixo não anunciado (ou você sabe quem anuncia)
- [ ] a porta de gerência **não** aparece como `interface` dentro de `nat` > `cgnat`
- [ ] `show cgnat pool` mostra `usable` menor ou igual a `capacity`
- [ ] `show cgnat subscriber <ip-de-teste>` mostra bloco e sessões depois que o assinante navega
- [ ] `show cgnat translation <ip-público> <porta>` devolve o assinante
- [ ] no modo dinâmico: `show cgnat logging` diz `state enabled` e o coletor está recebendo
- [ ] `save` foi executado


:::success
Com todos os itens marcados, o assinante sai pela internet com o endereço público do pool, e qualquer porta usada por ele pode ser rastreada até ele.

:::

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): cada campo do pool, campo a campo
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ): interfaces, timeouts globais e logging
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2): abrir porta, limitar um assinante, ampliar o pool
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt): quando algo não funcionar
* [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs): quando os assinantes chegam por PPPoE e a caixa é o BNG
