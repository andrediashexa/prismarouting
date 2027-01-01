# Três armadilhas de roteamento

Esta página reúne três problemas de roteamento que não dão erro óbvio em lugar nenhum. Leia quando uma adjacência não sobe ou uma sessão BGP cai sem motivo aparente.

# 1. MTU herdada trava o OSPF

A **MTU** é o maior pacote que uma interface aceita. O TAP do `linux_cp` (a cópia da porta que o Linux e o FRR enxergam) vem com a MTU da interface do dataplane: 1500, o padrão da caixa desde a 0.152.1, ou 9000 numa caixa instalada antes dela.

Uma interface que herda esse valor sem o outro lado concordar deixa a adjacência OSPF parada em Exchange.

**O que fazer:** ajuste com `mtu` dentro do bloco `interface`. Ele muda a interface do dataplane **e** o TAP dela, juntos.

Vale igual para o OSPFv3: ele também compara MTU antes de fechar a adjacência, e trava do mesmo jeito, sem log nenhum dizendo por quê. O `commit check` avisa quando as duas metades da interface discordam. `ipv6 ospf6 mtu-ignore` é a saída quando os dois lados não podem ser igualados.

# 2. IS-IS não vai sobre IP

IS-IS roda direto sobre o enlace, não sobre IP. Isso muda o que precisa estar certo para a adjacência subir, e um diagnóstico feito por endereço IP não enxerga o problema.

# 3. O CGNAT comendo o próprio plano de controle

O **plano de controle** é o tráfego da própria caixa: sessões BGP, adjacências OSPF e IS-IS.


:::warning
**Se um pool público contiver um endereço de peering, a sessão BGP cai de forma intermitente sem nada óbvio em lugar nenhum.**

Sessões BGP e adjacências OSPF/IS-IS terminam nos endereços **da própria caixa**. O `bpa-out2in` roda no arco `ip4-unicast`, antes do `ip4-lookup` e portanto antes de o `ip4-local` decidir que o pacote é local — ou seja, o CGNAT vê o pacote do BGP primeiro.

:::

Duas defesas, ambas obrigatórias no produto:


1. A criação de pool **é recusada** quando o conjunto público contém um endereço configurado numa interface local. O erro nomeia o endereço e a interface.
2. Um endereço configurado **depois** do pool não tem como ser recusado. Ele é reportado em nível de erro em `show logging` — operador lê isso, não o stderr do processo do VPP.

Na prática, endereços de pool normalmente **não** são endereços de interface: eles chegam à caixa por uma rota do upstream, não por configuração local.

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a visão geral
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — `mtu` e as linhas de OSPF e IS-IS na porta
