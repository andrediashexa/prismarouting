# Configurar pela API: candidato e commit

Esta página mostra como um cliente altera a configuração da caixa pela API, com as mesmas regras do `commit` do prompt.


:::info
**Em poucas palavras:** a configuração **viaja como o texto da VTY**. O cliente abre um **candidato** (uma cópia de trabalho, como o `configure`), edita com as linhas que um operador digitaria, valida e faz commit. As operações e as leituras é que são tipadas.

:::

# Como a configuração viaja

Um candidato é editado com as linhas que um operador digita, num caminho da hierarquia (por exemplo `nat` > `cgnat` > `pool P` e a linha `block-size 256`). Ele é lido de volta como o texto que o `show running-config` imprime.

| Chamada | O que a VTY faz |
|---------|-----------------|
| `OpenCandidate` | `configure` (ou a partir de uma revisão) |
| `Edit`  | As linhas, digitadas no caminho dado |
| `ShowCandidate`, `Compare` | O texto do candidato; `show configuration compare` |
| `Check` | `commit check`. Achar problema não é erro: responder isso é o trabalho dela |
| `Commit` | `commit`, com `confirmed <minutos>` e `comment <texto>` opcionais, e o reconhecimento dos avisos que a VTY exige confirmar |
| `Confirm` | O `commit` dentro da janela do `commit confirmed` |
| `GetPendingConfirm` | A janela de confirmação que a caixa mantém: prazo, quem e por quê |
| `Rollback`, `ListRevisions`, `GetRunning` | `rollback <n>` no candidato; as revisões; a configuração em vigor |
| `Save`  | `save`: o que a caixa carrega no próximo boot |
| `GetConfig`, `SetConfig`, `DeleteConfig` | A configuração em campos (interfaces, pools, exportação de registros, rotas estáticas, BGP, OSPF, IS-IS, BFD, sistema, contas, PPPoE...). A escrita vira as linhas da VTY no candidato e devolve quais foram |
| `GetSchema` | A gramática inteira, como o `?` do prompt a conhece, versionada pela versão da caixa e por um digest |
| `ValidateLines` | Linhas conferidas pela VTY num candidato descartável: cada uma aceita ou recusada com o motivo. Nada é aplicado |
| `ListCandidates`, `CloseCandidate` | Os candidatos abertos da conta, com prazo de expiração; fechar um |

# As regras que o cliente precisa respeitar

* **Um candidato é uma sessão.** Ele vive num processo da conta, como um `configure` na VTY, até ser fechado ou ficar **30 minutos** sem uso. Depois disso a chamada volta `NOT_FOUND` com o motivo "expirado", e o cliente abre outro. O prazo vem nas respostas (`idle_seconds`, `expires_at`): leia, não suponha.
* **O commit não passa por cima de ninguém.** Se a configuração em vigor mudou depois que o candidato foi aberto (outro cliente, um operador no prompt), o commit é recusado com a diferença e a revisão atual. O cliente abre um candidato novo e aplica as linhas de novo.
* `**commit**` **aplica;** `**save**` **grava para o boot**, como no prompt. `Reboot` e `Shutdown` são recusados enquanto há algo não salvo ou dentro de uma janela de `commit confirmed`, a menos que o cliente force.
* **Escrita parcial nomeia os campos.** Num `SetConfig`, `fields` diz o que mudar. Vazio quer dizer **todos**, então um objeto enviado pela metade apaga o que não foi enviado. Nomeie os campos.
* **Segredos nunca são lidos.** Senhas, chaves, comunidades SNMP e segredos de RADIUS voltam só como "definido ou não". As linhas devolvidas mascaram o valor, como o `show running-config`.


:::warning
Num `SetConfig` com `fields` vazio, tudo o que você não mandou é apagado. Sempre nomeie os campos que quer mudar.

:::

# Quando a caixa recusa

Uma recusa é um status gRPC:

| Status | Quando |
|--------|--------|
| `INVALID_ARGUMENT` | Uma linha que a VTY recusa |
| `FAILED_PRECONDITION` | Um commit recusado ou uma base que mudou |
| `PERMISSION_DENIED` | Quem não tem o papel |
| `NOT_FOUND` | Um candidato que não existe |
| `UNAVAILABLE` | A caixa não consegue responder |
| `UNAUTHENTICATED` | Um certificado cujo CN não é conta da caixa, ou é o root sem `api permit-root yes` |

A recusa traz, nos metadados finais `prisma-diagnostics-bin`, a explicação da VTY e um **código de motivo** em que o cliente pode decidir: base desatualizada, permissão, candidato expirado, limite de tamanho, um dos avisos que exigem reconhecimento, gramática, validação, falha ao aplicar. A frase da VTY continua sendo a mensagem para a pessoa.

# Próximo passo

* [Limites e compatibilidade do contrato](/s/wiki/doc/limites-e-compatibilidade-do-contrato-bS2z9De5Es)
