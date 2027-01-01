# A VTY no plano de gerência

Esta página explica onde a VTY roda numa caixa instalada e o que isso muda para quem administra. Em resumo: nada muda no que você digita.

# Containers da caixa

A caixa instalada roda em containers (ambientes isolados dentro do mesmo sistema):

* o dataplane;
* o roteamento;
* o exportador de registros do CGNAT;
* o **plano de gerência**, onde a VTY roda;
* numa caixa com PPPoE configurado, mais um, o do PPPoE.

# Como um login chega à VTY

Um login cai no plano de gerência **como ele mesmo**, com o mesmo usuário e os mesmos grupos que tem no sistema. Então o papel que a VTY lê é o da conta, e uma conta somente leitura dentro do container pode exatamente o que poderia fora dele.

Veja quem pede o quê quando a VTY precisa mudar algo do sistema:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant O as Você (sua conta)
    participant V as VTY (plano de gerência)
    participant S as Sistema da caixa
    O->>V: Login por console ou SSH, com seus grupos
    O->>V: Crie a conta netadm
    V->>S: Este pedido é desta conta, pode executar?
    S->>S: Confere quem pede, pelo kernel
    S-->>V: Executado (ou recusado)
    V-->>O: Mostra o resultado
```

O que a VTY faz no sistema (criar contas, mexer no SSH, no SNMP e nos resolvedores DNS, ajustar o lado Linux de uma interface, reiniciar a caixa) ela pede ao sistema. O sistema confere quem está pedindo pelo próprio kernel e só executa para `root`. É a mesma regra de quando a VTY executava esses comandos ela mesma: mudou onde o comando roda, não quem pode.

# O que isso muda na prática

* **Se o container de gerência não estiver rodando, a VTY roda direto no sistema**, como antes. Uma caixa com esse container parado continua alcançável.
* `install`, `system upgrade` e `system dataplane restart` são executados pelo sistema, com a VTY dele, no mesmo terminal. Você não precisa fazer nada diferente.
* Um `system upgrade` recria o container de gerência no fim. Um login que chega nesses segundos **espera** até 20 segundos, dizendo uma vez que a VTY está reiniciando por causa de uma atualização. Se o tempo acabar, vale a tabela de [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U): `root` e `prisma-admin` caem num shell com o motivo impresso, e as demais contas veem o motivo e a sessão termina.


:::info
Para fazer os logins voltarem a usar a VTY do sistema em vez da do container, crie o arquivo `/etc/prisma-routing/vty-on-host`. É uma saída para diagnóstico, não uma configuração do dia a dia.

:::


:::info
`install.sh` **não** troca o shell de login de ninguém, a menos que `PRISMA_VTY_LOGIN=1` esteja setado. Numa Debian existente a máquina pode ter outras funções, e trocar o shell do root silenciosamente é o tipo de surpresa que o operador descobre no pior momento.

:::

# Ver também

* Volte para [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U)
