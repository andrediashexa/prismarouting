# O serviço de portas do sistema

Esta página explica como a VTY, de dentro de um contêiner, consegue mudar coisas do sistema (contas, SSH, SNMP, reboot) sem ter acesso direto a ele.


:::info
**Em poucas palavras:** a VTY **pede** a um serviço do sistema, `prisma-routing-doors`, que executa uma lista fechada de ações, confere cada argumento e confere quem pediu. Cada pedido vira uma linha no journal.

:::

# Por que existe

De dentro de um contêiner, a VTY não pode, e não deve poder, mexer no sistema. O que ela precisa fazer ali ela **pede** ao `prisma-routing-doors`. Pense numa portaria: a VTY entrega o pedido, e a portaria só executa o que está na lista.

# O que a VTY pede

| O que a VTY pede | Comando da VTY que leva a isso |
|------------------|--------------------------------|
| Criar, alterar e remover contas, seus papéis e senhas | `user <nome>`, `role`, `password` |
| Chaves SSH de uma conta; conferir e recarregar o SSH | `ssh-key` dentro de `user`; `ssh ...` |
| Ligar e desligar o SNMP, e os arquivos dele | `snmp ...`, `snmp-user <nome>` |
| Resolvedores DNS | `dns server <endereço>`        |
| O nome da caixa  | `hostname <nome>`              |
| As VRFs do Linux e as interfaces dentro delas, inclusive a de gerência | `vrf` numa interface; `system` > `management` > `vrf` |
| As configurações da API de gerência | `api ...`                      |
| Iniciar, reiniciar e parar o contêiner do PPPoE, reler o RADIUS e encerrar sessões | `commit` com `pppoe ...` ou `aaa ...`; `clear pppoe session` |
| O lado Linux de uma interface do dataplane: ligar, desligar, MTU, descrição | `interface`, `shutdown`, `mtu`, `description` |
| Devolver a rota padrão de gerência depois que uma placa trocou de dono | Acontece sozinho               |
| Gravar o ajuste de boot depois de mudar `cpu` ou `memory` dentro de `system` | `commit`                       |
| Reiniciar e desligar a caixa | `system reboot`, `system shutdown` |
| Atualizar a caixa e reiniciar o dataplane em segundo plano, quando quem pede é a API ou uma conta com `operator` que não é root | `system upgrade`, `system dataplane restart` |

# As regras do serviço

| Regra | O que isso garante |
|-------|--------------------|
| Cada pedido tem um dono conferido | O serviço lê do kernel quem está pedindo, o que não se falsifica. Uma mudança é de **root**; reiniciar, desligar, `system upgrade` e `system dataplane restart` também de quem tem `operator` (grupo `prisma-operator`); o PPPoE também de quem tem o papel de administrador (grupo `prisma-admin`). As perguntas que só leem, qualquer conta faz |
| Não é um jeito de rodar comando | Um nome de conta nunca é lido como opção ou caminho, `root` é recusado onde a VTY nunca o envia, e os arquivos vão só para um conjunto fixo de caminhos |
| Cada pedido é uma linha no journal | Com o comando, quem pediu e o resultado, **nunca** a senha, cujo hash passa por ali |
| Sem o serviço no ar | A VTY executa o comando ela mesma, então a caixa continua funcionando enquanto o serviço reinicia |

# Ler o que foi pedido

Num shell do sistema:

```
journalctl -u prisma-routing-doors
```

# Próximo passo

* [start shell e quando a gerência não está no ar](/s/wiki/doc/start-shell-e-quando-a-gerencia-nao-esta-no-ar-d6CsGAIjke)
