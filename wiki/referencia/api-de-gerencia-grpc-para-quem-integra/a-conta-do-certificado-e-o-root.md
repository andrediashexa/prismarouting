# A conta do certificado e o root

Esta página explica como a caixa decide quem é o cliente da API, e por que o root é recusado por padrão.


:::info
**Em poucas palavras:** o **CN** do certificado do cliente é o nome de uma conta da caixa, e cada chamada roda como essa conta. Crie uma conta dedicada por sistema. O root (qualquer conta com uid 0) só passa com `api permit-root yes`.

:::

# Como o certificado vira uma conta

O **Common Name (CN)** do certificado do cliente é o nome de uma conta da caixa. Cada chamada roda **como essa conta**, num processo próprio que já assumiu o uid e os grupos dela antes de abrir a VTY.

Crie uma conta dedicada para cada sistema que integra (`user <nome>` na VTY), com o papel de que ele precisa e nada mais.

| Situação | O que acontece |
|----------|----------------|
| CN que não é um nome de conta válido, ou mais de um CN | A chamada é recusada com `UNAUTHENTICATED` |
| CN que não é uma conta desta caixa | Recusada logo de entrada com `UNAUTHENTICATED`, dizendo que o CN não nomeia nenhuma conta da caixa (desde a 0.156.4; antes, a chamada voltava `UNAVAILABLE`, como se a caixa estivesse com problema) |
| CN `root`, ou qualquer conta com uid 0 | Recusada com `UNAUTHENTICATED`, dizendo que só passa com `api permit-root yes` (desde a 0.156.4) |
| Papel ou `operator` dado ou tirado da conta | Vale já na chamada seguinte. Um candidato aberto antes da mudança passa a ler como expirado, para nenhum commit rodar com direitos que a conta não tem mais |
| Um sistema que deve perder o acesso | A caixa não consulta lista de revogação: o certificado vale enquanto a CA o assinar e não expirar. Para cortar, remova a conta da caixa, ou tire o papel dela para deixá-la só de leitura |

# Por que o root é recusado

A VTY não deixa ninguém agir como root pelo nome: o root não recebe `operator`, e `no user root` é recusado. E um certificado é um arquivo, mais fácil de copiar do que uma sessão de shell.

A recusa é **pelo uid, não pelo nome**: uma conta apelido com uid 0 é recusada do mesmo jeito.

O caminho certo é uma conta própria para o sistema, com `role administrator` (o grupo `prisma-admin`) se ele configura tudo. Ela faz pela API tudo o que um administrador faz no prompt, e o histórico de revisões mostra o nome do sistema, não "root".

# Quando o root é necessário

O root guarda uma coisa que nenhuma outra conta tem: os arquivos do sistema que a VTY muda por portas só do root. São eles:

* os resolvedores do `dns server`;
* as configurações do SSH;
* a configuração do agente SNMP;
* os usuários SNMPv3;
* as chaves de outra conta.

Um integrador que precisa disso pela API liga `api permit-root yes`; `no api permit-root` volta a recusar.

* O servidor lê a mudança na chamada seguinte, sem reiniciar.
* Mudar só isso não derruba as conexões abertas.
* Essa configuração é lida e escrita como linha (`Edit`, `GetRunning`): a leitura em campos do bloco `api` não a traz.

# Próximo passo

* [Papéis: quem pode chamar o quê](/s/wiki/doc/papeis-quem-pode-chamar-o-que-0QV87Ut3DM)
