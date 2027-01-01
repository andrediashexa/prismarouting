# PPPoE: o que o commit recusa

Antes de aplicar qualquer coisa, o `commit` (e o `commit check`) confere o PPPoE e o RADIUS. Esta página lista cada recusa e o motivo, para você entender a mensagem e saber o que corrigir.


:::info
**Em poucas palavras:** a caixa recusa o que deixaria assinantes sem atendimento, sem endereço, sem tradução ou com o endereço de outro. Nada é aplicado enquanto houver uma recusa.

:::

# Falta o essencial

| Situação | Por que é recusada |
|----------|--------------------|
| Sem `interface`, sem `gateway` | O plano de controle não teria onde atender nem que endereço usar. |
| Sem servidor em `aaa` > `radius` e sem `local-user` | Ninguém para autenticar. |
| Servidores em `aaa` > `radius`, nenhum que autentique (todos `role acct`) | Ninguém para autenticar. |
| Sem `address-pool` e sem RADIUS | Ninguém para dar endereço. |
| `ipv6` sem `ipv6 prefix-pool` e sem RADIUS | Nenhuma sessão teria prefixo de WAN, e sem ele o CPE não pede o delegado. |

# Interfaces de acesso

| Situação | Por que é recusada |
|----------|--------------------|
| Interfaces de acesso em duas placas | O PPPoE do dataplane responde de um MAC só. |
| Uma sub-interface com duas tags (QinQ) | O PPPoE do dataplane lê uma tag só. |
| Uma sub-interface sem `vlan <id>` no bloco dela | Não haveria tag para atender. |
| Duas interfaces de acesso com a mesma VLAN | As duas seriam a mesma porta. |
| Uma interface que o dataplane não tem | Nada para atender nela. |

# Endereços

| Situação | Por que é recusada |
|----------|--------------------|
| Dois pools IPv6 que se sobrepõem | O mesmo prefixo iria para dois assinantes. |
| Um `address-pool` com qualquer parte fora do `prefix-inside` de todo pool do CGNAT (e fora de todo `deny` de um `prefix-list-inside`), ou uma mudança no CGNAT que o deixe assim | Esses assinantes conectariam e teriam todo o tráfego descartado. |

# Disconnect, CoA e segredos

| Situação | Por que é recusada |
|----------|--------------------|
| `dynamic-authorization listen` sem `client`, ou `client` sem `listen` | Ninguém poderia assinar um pedido, ou não haveria onde recebê-lo. |
| `dynamic-authorization listen` num endereço que a caixa não tem, ou numa interface de uma VRF que não é a da gerência | O receptor não abriria, e Disconnect e CoA ficariam sem resposta sem nada na tela. |
| Um segredo com espaço, vírgula, aspas ou `#` (recusado já na hora em que se digita) | Quebraria a configuração gerada. |

O `session-limit` também tem teto: mais de 100.000, ou mais do que a RAM da caixa comporta, é recusado (veja [PPPoE: as declarações do bloco pppoe](/s/wiki/doc/pppoe-as-declaracoes-do-bloco-pppoe-mobTJsOZ8X)).

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a visão geral
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o `prefix-inside` que cobre os endereços das sessões
