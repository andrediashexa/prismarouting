# Operar

Esta seção é para quando a caixa já está em produção. Aqui ficam as tarefas do dia a dia, o diagnóstico quando algo quebra e a guarda de registros que a lei exige.


:::info
**Em poucas palavras:** antes de mexer, leia as três regras no fim desta página. Elas evitam os incidentes mais comuns. Depois, escolha na tabela a página da tarefa que você tem nas mãos.

:::

# Tarefas e diagnóstico

| Página | Responde |
|--------|----------|
| [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) | Tarefas concretas, com os comandos na ordem |
| [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) | Por onde começar quando alguém reclama, e a ordem de boot |
| [A caixa subiu e não encaminha](/s/wiki/doc/a-caixa-subiu-e-nao-encaminha-MJT8B3E4jW) | O que o autoteste diz, onde a caixa conta por que o dataplane parou, e como voltar a encaminhar |
| [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) | O caminho que custa uma parada e o que não custa |
| [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) | `system upgrade`, o pacote à mão, e quando a reinstalação é inevitável |

# Comportamento do CGNAT

| Página | Responde |
|--------|----------|
| [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) | As três recusas, blocos estendidos e limites por assinante |
| [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) | Se jogo, câmera e peer-to-peer funcionam atrás deste CGNAT |
| [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7) | O que atravessa sozinho, o que precisa de ALG e o que não é suportado |
| [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) | Abrir uma porta de entrada sem vender um endereço público |
| [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) | Pôr no ar um pool NAT64 para assinantes só IPv6: rotas, PREF64, DNS64, registros pelo prefixo e o par |
| [uRPF e origens forjadas](/s/wiki/doc/urpf-e-origens-forjadas-1Mb4LB6Dhf) | A defesa que impede o log de ficar confiantemente errado |

# Rede, gerência e alta disponibilidade

| Página | Responde |
|--------|----------|
| [Montar um par ativo/standby](/s/wiki/doc/montar-um-par-ativostandby-CkNb7AvtnG) | Duas caixas, VRRP nas duas portas, o arquivo do par e como testar a troca |
| [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) | Pôr a placa de gerência numa VRF própria, para a default da tabela principal ficar para os assinantes e a gerência seguir pelo gateway dela |
| [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) | O que a sua NMS enxerga, e o que falta para enxergar tudo |
| [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) | O que a caixa registra (commits, reinícios, enlaces, sessões, logins), como ler com `show log` e mandar para o syslog do NOC com `system` > `logging` — não os registros do CGNAT |

# Registros que a lei exige

| Página | Responde |
|--------|----------|
| [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) | Para onde os registros vão (IPFIX ou syslog), o que carregam, e como provar que a trilha não foi editada |
| [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC) | Por que a caixa exporta e não guarda, qual transporte escolher, o que o coletor precisa manter e o que acontece quando ele cai |

# As três regras que evitam incidente

Um **pool** é o conjunto de endereços públicos que o CGNAT reparte entre os assinantes. Num pool **determinístico**, cada assinante tem sempre o mesmo endereço público e o mesmo bloco de portas, calculados por fórmula. Num pool **BPA**, o bloco é entregue sob demanda.


1. **Mudar o mapeamento de um pool derruba todas as sessões dele.** Mudar prefixo, `block-size`, `ports`, `policy`, `mode`, `reserve` ou VRF reconstrói o pool.
   * Num pool determinístico, quando assinantes mudariam de endereço ou de bloco, o `commit` recusa e mostra quantos. Ele só aplica depois de ouvir `commit remap`.
   * Nos demais casos (pool BPA, troca de VRF, troca de modo), ele aplica sem perguntar.
2. **Mudança remota vai com** `**commit confirmed**`**.** Se a mudança cortar o seu próprio acesso, a caixa se recupera sozinha. Quem desfaz é o equipamento, não a sua sessão: sair da VTY ou perder o SSH não cancela nada. Só um novo `commit` confirma.
3. `**commit**` **não é** `**save**`**.** O `commit` faz a mudança valer agora. O `save` faz a mudança sobreviver ao boot. Depois de atualizar a versão, rode `save` antes de reiniciar: a caixa pode recusar o arquivo salvo na forma antiga e subir sem configuração.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4): a referência dos comandos de diagnóstico
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): quais campos derrubam sessão e quais não
