# Exemplos de configuração

Configurações completas, uma por cenário, para copiar e ajustar: a topologia, o bloco inteiro, o que trocar para o seu caso e como conferir que funcionou.

Cada exemplo é uma situação que um provedor encontra, do começo ao fim. A explicação de cada comando, passo a passo, está nas páginas de *Começar aqui* e de *Referência*; aqui está o resultado final.

| Cenário | O que você monta | Quando é o seu caso |
|---------|------------------|---------------------|
| [CGNAT determinístico com um upstream em BGP](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq) | Dois lados, pool por fórmula, a rota default e o anúncio do pool | Você tem endereço público para todos os assinantes ao mesmo tempo, e quer zero log de alocação |
| [CGNAT BPA com coletor IPFIX](/s/wiki/doc/cgnat-bpa-com-coletor-ipfix-k1fz8NvltJ) | O mesmo desenho com pool dinâmico, blocos sob demanda e a exportação dos registros | Há mais assinantes do que endereços, e você aceita guardar um registro por bloco |

Cada página abre com a topologia, traz a configuração inteira em um bloco que a caixa carrega, diz o que trocar para o seu caso e fecha com como conferir. Os exemplos que faltam (dois upstreams, PPPoE, par ativo/standby, SD-WAN, NAT64 e gerência numa VRF própria) entram um a um.

# Ver também

* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — o primeiro exemplo, com a tela que a caixa mostra em cada passo
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — cada campo do pool
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — tarefas depois que a caixa está no ar
