# Papéis e permissões

Esta página explica os papéis das contas e o que cada tipo de mudança exige.


:::info
**Em poucas palavras:** os papéis são grupos do sistema. `prisma-admin` muda tudo, `prisma-cgnat` só o CGNAT, e sem grupo a conta só lê.

:::

# Os papéis são grupos do sistema

Há duas capacidades, mapeadas em **grupos do sistema**, e não num banco de contas próprio da appliance. Uma appliance que inventa as próprias contas é uma appliance cujas contas ninguém desprovisiona quando alguém sai da empresa.

| Grupo | Pode alterar |
|-------|--------------|
| `prisma-admin` | Tudo: roteamento, configuração da própria máquina e CGNAT |
| `prisma-cgnat` | Somente configuração de CGNAT |
| nenhum dos dois | Somente leitura |

`root` tem as duas, porque root fala com o socket do dataplane diretamente, e fingir o contrário seria teatro.

Uma coisa que nenhum papel faz: reiniciar ou desligar a caixa, aplicar uma versão nova ou reiniciar o dataplane. Essas quatro ações (`system reboot`, `system shutdown`, `system upgrade <versão>` e `system dataplane restart`) são do `root` e de quem tem `operator` (desde a 0.149.26). Veja [O operador: reinício e atualização sem root](/s/wiki/doc/o-operador-reinicio-e-atualizacao-sem-root-T3uH7Sirz0).

# O que cada mudança exige

| Tipo de mudança | Capacidade exigida |
|-----------------|--------------------|
| Pools, `cgnat inside`/`cgnat outside` nas interfaces, timeouts, limites, bypass, forwards, logging | `prisma-cgnat`     |
| Todo o resto: roteamento, endereços e demais ajustes de interface, SSH, contas, SNMP, DNS, PPPoE e RADIUS, `system` (placas, núcleos, memória) e a memória do CGNAT (`nat` > `cgnat` > `memory`), que é um ajuste da máquina | `prisma-admin`     |
| `start shell`, `install` | `prisma-admin`     |
| `system reboot`, `system shutdown`, `system upgrade <versão>`, `system dataplane restart` | `root` ou `operator` (`prisma-operator`), qualquer que seja o papel |
| `system upgrade` sem versão (a consulta) | Qualquer conta, inclusive somente leitura |
| `show`, `ping`, `traceroute`, `mtr` | Qualquer conta, inclusive somente leitura |

# Como a caixa lê as capacidades

* As capacidades são lidas da participação em grupos **no momento em que a VTY inicia**, e nunca de algo que o programa guarde. A resposta precisa ser a que o sistema daria; senão, desprovisionar uma conta aqui não a desprovisionaria de fato.
* Uma conta que o sistema não consegue descrever recebe **nada**. Falhar aberto aqui significaria que um NSS (o serviço que descreve as contas) quebrado viraria direito total de configuração.

# Próximo passo

[O operador: reinício e atualização sem root](/s/wiki/doc/o-operador-reinicio-e-atualizacao-sem-root-T3uH7Sirz0)
