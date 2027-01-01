# A gerência numa VRF própria

Esta página explica `system` > `management` > `vrf`, que põe os serviços da própria caixa (SSH, API, SNMP) numa VRF de gerência. Use quando a tabela principal precisa ficar livre para a rota padrão dos assinantes.


:::info
**Em poucas palavras:** desde a 0.152.4 a gerência pode morar numa VRF própria. A placa de gerência entra na VRF como qualquer interface, e `system` > `management` > `vrf <nome>` faz os serviços da caixa irem junto. Vale no `commit`: use `commit confirmed`.

:::

Uma **VRF** é uma tabela de roteamento separada dentro da mesma caixa, como se fosse outro roteador.

# O que muda

* A placa de gerência entra numa VRF como qualquer interface, com as rotas dela no bloco `vrf <nome>`.
* `system` > `management` > `vrf <nome>` faz os serviços da própria caixa irem junto. **Sem ele**, a placa fica na VRF e a caixa **não** responde por ela.
* **Com ele**, o SSH, a API e o SNMP respondem nos endereços da VRF.
* O que a própria caixa origina — DNS, NTP, downloads do `system upgrade`, notificações SNMP, `system` > `logging` — sai pelas rotas da gerência, a não ser que a tabela principal tenha uma rota específica para o destino.
* O IPFIX por UDP, que o plano de dados manda, continua saindo pela tabela principal.

# Onde está o exemplo

O exemplo completo, com a VRF e a placa de gerência, e o caso da placa de gerência que só o Linux tem (a virtio de uma máquina virtual), estão em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

# Quando vale e o que é recusado

* Vale no `commit` e de novo a cada boot.
* O `commit check` recusa uma VRF que a configuração não cria com `vrf <nome> table <n>`.
* No commit que a liga, o `commit check` recusa uma VRF sem nenhuma interface.


:::warning
**Use** `**commit confirmed**`**.** Se a sessão que fez o commit perder o acesso, ninguém confirma, e o rollback tira a placa da VRF e devolve a gerência à tabela principal. Tirar a gerência da VRF encerra as sessões SSH abertas por ela; a caixa atende as novas pela tabela principal.

:::

# Como saber se deu certo

`show system management` mostra a VRF configurada e o que o sistema tem em vigor.

# Próximo passo

* [SSH: porta, endereços e login do root](/s/wiki/doc/ssh-porta-enderecos-e-login-do-root-m2rfkOqKvG)
