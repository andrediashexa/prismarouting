# Acesso, login e papéis

Esta página diz onde uma conta cai quando entra na caixa, por console ou SSH, e o que cada papel pode mudar. É para quem vai criar as contas de operador e precisa saber o que cada uma alcança.


:::info
**Em poucas palavras:** todo login cai no `prismash`, a VTY da caixa. O que cada conta pode mudar vem dos grupos do sistema: `prisma-admin` muda tudo, `prisma-cgnat` só o CGNAT, e sem grupo a conta só lê. Reiniciar e atualizar pedem `root` ou `operator`.

:::

# Onde você cai ao entrar

| Situação | O que acontece |
|----------|----------------|
| Login por console ou SSH | Cai no `prismash` |
| `start shell` dentro da VTY | Só `root` e `prisma-admin`: abre um shell no sistema. `exit` volta para a VTY |
| `ssh <conta>@<caixa> "<comando>"`, `scp`, `rsync` | `root` e `prisma-admin` chegam a um shell real. **Qualquer outra conta** tem o comando executado pela VTY, como um `prismash -c`, com o papel dela. `scp` e `rsync` não funcionam para ela |
| `prismash` falha ao iniciar | `root` e `prisma-admin` caem num shell **com o motivo impresso**. Qualquer outra conta vê o motivo e a sessão termina |
| Boot com `prismash=off` | Pula a VTY inteiramente, para `root` e `prisma-admin`. A ISO oferece isso como entrada de menu |

## Console da ISO e console da caixa instalada

* Na **ISO** o console tem autologin: a conta root está travada, não há o que autenticar.
* Na máquina **instalada** não há autologin, e a senha é a definida durante a instalação.

O autologin de console é feito **apenas pela ISO**, e o instalador o remove do alvo. Numa máquina instalada ele significaria que acesso físico ou IPMI equivale a acesso total sem senha. Isso é decisão do operador, não padrão do produto.

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [start shell e a saída de emergência](/s/wiki/doc/start-shell-e-a-saida-de-emergencia-OQlc2rfduc) | Quem abre um shell, e como entrar se a VTY não iniciar |
| [A VTY no plano de gerência](/s/wiki/doc/a-vty-no-plano-de-gerencia-0y6HcsHpIL) | Por que a VTY roda num container, e o que isso muda para você |
| [Papéis e permissões](/s/wiki/doc/papeis-e-permissoes-litQl86Agp) | Os grupos do sistema e o que cada mudança exige |
| [O operador: reinício e atualização sem root](/s/wiki/doc/o-operador-reinicio-e-atualizacao-sem-root-T3uH7Sirz0) | Como deixar uma conta reiniciar e atualizar a caixa |
| [Uma conta comum precisa alcançar o dataplane](/s/wiki/doc/uma-conta-comum-precisa-alcancar-o-dataplane-KUn8YOm4mq) | Como criar a primeira conta e conferir que o papel dela vale |
| [Usar o prismash em scripts](/s/wiki/doc/usar-o-prismash-em-scripts-XfN9OrmTyE) | `prismash -c`, `--load`, o lote que entra inteiro ou não entra, e os caminhos |

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7): a sequência completa de configuração
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m): como criar contas e ajustar o SSH
