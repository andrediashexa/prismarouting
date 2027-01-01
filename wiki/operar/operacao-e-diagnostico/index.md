# Operação e diagnóstico

Por onde começar quando alguém reclama, as regras que evitam incidente e a ordem em que a máquina sobe. É para quem está com a caixa em produção.


:::info
**Em poucas palavras:** primeiro descubra **quantos** foram afetados (um assinante, todos, ou um serviço). Isso já aponta o comando certo. Depois use a tabela de perguntas e a de sintomas conhecidos.

:::

# Primeiro: quantos foram afetados?

| Quem reclamou | Comece por | O que procurar |
|---------------|------------|----------------|
| um assinante  | `show cgnat subscriber <ip>` | `not inside any configured pool`: o prefixo de dentro do pool não cobre o IP. Bloco cheio: `max-blocks` / `block-size`. Normal: siga para `show cgnat drops`, e procure `no pool for source address` ou uRPF barrando |
| todos, de uma vez | `show cgnat history` | uma mudança de mapeamento |
| um serviço específico | o pool do cliente | FTP/RTSP/PPTP: ALG. Trava no meio: `tcp-mss` |

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Diagnóstico: que comando responde a cada pergunta](/s/wiki/doc/diagnostico-que-comando-responde-a-cada-pergunta-QhhOzSfS7h) | A pergunta do chamado ao lado do comando que a responde |
| [Diagnóstico: sintomas conhecidos](/s/wiki/doc/diagnostico-sintomas-conhecidos-FDAuq5SfhV) | Sintoma, causa provável e o que fazer, e duas armadilhas |
| [Diagnóstico: erros de CRC numa porta óptica](/s/wiki/doc/diagnostico-erros-de-crc-numa-porta-optica-HFzRgVAhwc) | Como comparar a luz dos dois lados para achar a fibra ou o módulo ruim |
| [Regras que evitam incidente](/s/wiki/doc/regras-que-evitam-incidente-YxrR19JB5y) | As regras que evitam incidente |
| [Serviços e ordem de boot](/s/wiki/doc/servicos-e-ordem-de-boot-5587ObqYkN) | Os serviços, a ordem de boot e o que cada um faz |

# Ausências conhecidas

Não reporte estes itens como falha: são decisões registradas.

| Ausência | Por quê |
|----------|---------|
| **Sincronismo de sessão no failover** | recusado por custo. O par ativo/standby existe e preserva endereço público e bloco de portas; conexões em curso caem, como em qualquer NAT |
| **Números de throughput** | bits por segundo não foram medidos em placa que o DPDK controle nativamente. O que **foi** medido é quanto um pacote custa aos nós de tradução, em ciclos de CPU. Qualquer figura em bit/s é não verificada |
| **Log por fluxo** | recusado por projeto |
| **Migração graciosa de pool** | daria dois mapeamentos para um assinante, e a conta reversa não saberia distingui-los. Isso abriria mão exatamente da propriedade que o modo determinístico existe para fornecer |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4): a referência de cada comando de diagnóstico
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb): os mesmos números na NMS
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2): a correção, depois do diagnóstico
