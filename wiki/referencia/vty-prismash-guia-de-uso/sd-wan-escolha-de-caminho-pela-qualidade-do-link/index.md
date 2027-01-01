# SD-WAN: escolha de caminho pela qualidade do link

Esta página mostra como fazer a caixa medir perda, latência e jitter de cada túnel e tirar o tráfego de um caminho ruim antes que ele caia, devolvendo-o quando o caminho se recupera, sem oscilar no limite. É para quem já tem uma filial ligada ao hub por dois ou mais túneis com eBGP.


:::info
**Em poucas palavras:** você liga a medição em cada túnel (`quality probe`) e define limites. Quando um túnel passa do limite por um tempo, as rotas dele perdem preferência no BGP, e o tráfego vai pelo outro. Nada é retirado: com todos ruins, o tráfego fica no menos ruim.

:::

Esta página parte do desenho de [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2): túneis, eBGP com um AS por site e a política `OVERLAY-IN`/`OVERLAY-OUT`. O BFD continua dizendo quando um caminho está **morto**; a qualidade só ordena os caminhos que estão **vivos**.

Três termos:

* **Perda**: a porcentagem de sondas que não voltaram.
* **Latência**: o tempo médio de ida e volta, em milissegundos.
* **Jitter**: o quanto esse tempo varia de uma sonda para a seguinte.

# Como funciona

O desenho mostra uma filial com dois túneis até o hub. O `tun1` passou do limite de latência: as rotas por ele perdem preferência, e o tráfego vai pelo `tun0`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    F(["<b>Filial Prisma</b><br/><small>uma sonda a cada 100 ms<br/>em cada túnel</small>"])
    subgraph caminhos["Dois caminhos até o hub"]
        T0["tun0 pela WAN 1<br/><small>dentro dos limites: good</small>"]
        T1["tun1 pela WAN 2<br/><small>latência acima do limite</small>"]
    end
    H(["<b>Hub</b><br/><small>responde às sondas sozinho</small>"])
    F -- "rotas com local-preference 100<br/>o tráfego vai por aqui" --> T0
    F -. "rebaixado: local-preference 99,<br/>AS repetido e comunidade 65535:0" .-> T1
    T0 --> H
    T1 -.-> H
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,H prisma
```

* **Um caminho é um túnel.** Uma filial com duas WANs tem um túnel por WAN até o hub; cada um é medido sozinho.
* **Medido o tempo todo**: uma sonda a cada 100 ms, e os números são dos últimos 5 segundos (50 sondas: uma perdida é 2 %).
* **Para mudar, o caminho precisa ficar ruim (ou bom de novo) por um tempo de espera.** Para voltar, ele precisa ficar abaixo do limite menos uma margem, a **histerese**. É isso que evita oscilar no limite.
* **Nada é retirado.** Um caminho ruim continua levando tráfego quando não há outro melhor, e com todos ruins o tráfego fica no menos ruim.

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [Qualidade do link: medir um túnel](/s/wiki/doc/qualidade-do-link-medir-um-tunel-VJ7k9yYcza) | As sentenças `quality`, os limites e os padrões |
| [Qualidade do link: o que o rebaixamento faz no BGP](/s/wiki/doc/qualidade-do-link-o-que-o-rebaixamento-faz-no-bgp-o0OJ45zfRl) | `local-preference`, prepend, a comunidade `65535:0` e os limites do hub |
| [Qualidade do link: ver, medir o tempo e conferir](/s/wiki/doc/qualidade-do-link-ver-medir-o-tempo-e-conferir-vqLgfnBTSv) | As telas, o log, SNMP e API, e quanto tempo a troca leva |

# Ver também

* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2): o desenho em que esta página se apoia
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd): os túneis
* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE): a política de importação pela qual o rebaixamento passa
