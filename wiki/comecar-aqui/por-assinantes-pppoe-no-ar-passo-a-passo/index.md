# Pôr assinantes PPPoE no ar, passo a passo

Este roteiro leva você da porta de acesso até o primeiro assinante discando PPPoE, autenticado no seu RADIUS, com plano de banda e saindo pelo CGNAT. Ele é para quem vai pôr o Prisma Routing no lugar do concentrador PPPoE e quer uma ordem para seguir no console.

Nesse papel a caixa é um **BNG** (o concentrador onde os assinantes se conectam e são autenticados). O **RADIUS** é o servidor que confere usuário e senha e diz o plano de cada assinante. Cada declaração tem a sua linha em [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O). Aqui está só o caminho, na ordem em que se faz.


:::info
**Em poucas palavras:** prepare as portas e o pool do CGNAT, cadastre os servidores RADIUS, escreva o bloco `pppoe`, aplique e confira a primeira sessão. São seis páginas curtas, na ordem.

:::

# A topologia do exemplo

Observe por onde o assinante entra, por onde sai e com quem a caixa conversa para autenticá-lo:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        C["CPE do assinante"]
        R[("RADIUS<br/><small>192.0.2.10 e .11</small>")]
    end
    P(["<b>Prisma</b><br/><small>BNG + CGNAT<br/>pool 203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    C -- "disca PPPoE<br/>enp1s0.100, VLAN 100" --> P
    P -. "confere usuário e senha,<br/>manda a contabilização" .-> R
    P -- "sai traduzido<br/>enp2s0, 198.51.100.2/30" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class R ext
```

Troque os números do exemplo pelos seus:

| O quê | No exemplo | No seu caso |
|-------|------------|-------------|
| Porta de acesso | `enp1s0`, VLAN 100 (`enp1s0.100`) | a placa virada para a OLT ou para o switch de acesso |
| Porta de saída | `enp2s0`, com `198.51.100.2/30` | a placa virada para o upstream |
| Endereço da caixa em cada sessão | `100.64.0.1` | um endereço da faixa dos assinantes |
| Endereços das sessões | `100.64.0.10` a `100.64.3.250` | o que o RADIUS não entregar sai daqui |
| Pool do CGNAT | `100.64.0.0/22` para `203.0.113.0/28` | um `prefix-inside` que cubra os endereços das sessões |
| Servidores RADIUS | `192.0.2.10` e `192.0.2.11` | os seus     |
| IPv6 (opcional) | WAN de `2001:db8:100::/40`, delegado de `2001:db8:200::/36` | prefixos seus |

# Antes de começar

* **Quem pode.** Os blocos `pppoe` e `aaa` são configuração da caixa inteira, não só de CGNAT. Só uma conta `prisma-admin` (ou `root`) os altera. Ver [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U).
* **O que o RADIUS precisa ter.** A caixa cadastrada como cliente (NAS), com o segredo compartilhado que você vai digitar no cadastro dos servidores, e os usuários com as senhas. O endereço de cada assinante pode vir do RADIUS (`Framed-IP-Address`) ou do pool da caixa. Os dois convivem.
* **Uma limitação de desenho.** Todas as interfaces de acesso ficam na mesma placa física: quantas VLANs dela você quiser, uma tag cada. QinQ (duas tags) e alta disponibilidade das sessões não existem nesta versão.


:::warning
**Toda mudança no bloco** `**pppoe**` **derruba todas as sessões PPPoE.** O plano de controle (a parte que negocia as sessões) reinicia e os CPEs discam de novo. Numa caixa já em produção, faça as mudanças do bloco `pppoe` numa janela de manutenção.

Mudanças só em `aaa` > `radius` (um servidor a mais, outro modo, outro tempo) não derrubam ninguém. As exceções são o primeiro servidor configurado e o `dynamic-authorization`, que também reiniciam.

:::

# Roteiro

| Passo | Página | O que você faz |
|-------|--------|----------------|
| 1     | [PPPoE 1: portas e pool do CGNAT](/s/wiki/doc/pppoe-1-portas-e-pool-do-cgnat-Ln3iFFqFXG) | Liga a porta de acesso e a VLAN, configura a saída e o pool que traduz as sessões |
| 2     | [PPPoE 2: os servidores RADIUS](/s/wiki/doc/pppoe-2-os-servidores-radius-VtvxmTOArA) | Cadastra os servidores e escolhe failover ou rodízio |
| 3     | [PPPoE 3: o bloco pppoe e o IPv6](/s/wiki/doc/pppoe-3-o-bloco-pppoe-e-o-ipv6-jfNoq3ggWU) | Diz onde atender, que endereços dar e, se quiser, liga o IPv6 |
| 4     | [PPPoE 4: plano de banda, Disconnect e CoA](/s/wiki/doc/pppoe-4-plano-de-banda-disconnect-e-coa-whaehQ3z5R) | Aplica o plano que vem do RADIUS e deixa o RADIUS derrubar ou mudar sessões |
| 5     | [PPPoE 5: aplicar e ver a primeira sessão](/s/wiki/doc/pppoe-5-aplicar-e-ver-a-primeira-sessao-obMrUZ0dcx) | Faz `commit` e `save`, e confere a primeira sessão |
| 6     | [PPPoE 6: quem tinha o endereço](/s/wiki/doc/pppoe-6-quem-tinha-o-endereco-ptkeWxdrQf) | Consulta o histórico de sessões para rastrear um assinante |

# Como saber se deu certo

Antes de considerar o BNG pronto:

- [ ] `show pppoe summary` diz `control plane` `running` e lista a interface de acesso certa
- [ ] cada servidor RADIUS aparece no resumo, nenhum `failed`
- [ ] um CPE de teste aparece em `show pppoe sessions` com endereço e plano, e não fica em `start`
- [ ] `show pppoe session <id>` mostra tráfego nos dois sentidos
- [ ] `show cgnat subscriber <endereço-da-sessão>` mostra bloco e sessões depois que o CPE navega
- [ ] o RADIUS recebeu o Accounting-Start da sessão de teste
- [ ] com IPv6: a sessão tem as linhas `ipv6` e `delegated`, e o CPE navega em IPv6
- [ ] `show pppoe history verify` diz `chain intact`
- [ ] `save` foi executado


:::success
Com todos os itens marcados, o assinante disca, é autenticado no seu RADIUS, recebe o plano, sai pela internet com o endereço público do pool, e qualquer porta usada por ele pode ser rastreada até o usuário PPPoE.

:::
