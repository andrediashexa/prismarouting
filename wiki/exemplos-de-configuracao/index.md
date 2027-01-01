# Exemplos de configuração

Aqui estão configurações completas, uma por cenário, para copiar e ajustar. Cada página traz o cenário, o bloco inteiro, o que trocar para o seu caso e como conferir que funcionou.


:::info
**Em poucas palavras:** cada exemplo é uma situação que um provedor encontra, do começo ao fim. A explicação de cada comando, passo a passo, está nas páginas de *Começar aqui* e de *Referência*; aqui está o resultado final.

:::

# Escolha o seu cenário

| Cenário | O que você monta | Quando é o seu caso |
|---------|------------------|---------------------|
| [CGNAT determinístico com um upstream em BGP](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq) | Dois lados, pool por fórmula, a rota default e o anúncio do pool | Há endereço público para todos os assinantes ao mesmo tempo, e você quer zero log de alocação |
| [CGNAT BPA com coletor IPFIX](/s/wiki/doc/cgnat-bpa-com-coletor-ipfix-k1fz8NvltJ) | O mesmo desenho com pool dinâmico, blocos sob demanda e a exportação dos registros | Há mais assinantes do que endereços, e você aceita guardar um registro por bloco |
| [Dois upstreams em BGP, um primário e um reserva](/s/wiki/doc/dois-upstreams-em-bgp-um-primario-e-um-reserva-exvNbolXtO) | Dois enlaces de trânsito, saída pelo primário, volta preferida pelo primário | Você tem dois links e quer que a queda de um não derrube a rede |
| [BNG PPPoE com RADIUS e CGNAT](/s/wiki/doc/bng-pppoe-com-radius-e-cgnat-EW1eYVJl48) | A caixa como concentrador PPPoE, autenticando no seu RADIUS, com plano de banda e CGNAT | Os assinantes discam, e a caixa substitui o concentrador |
| [Par ativo/standby com VRRP](/s/wiki/doc/par-ativostandby-com-vrrp-H6CRFuL9mW) | Duas caixas com o mesmo endereço de serviço, uma ativa e outra de reserva | A queda de uma caixa não pode parar os assinantes |
| [NAT64: assinantes só IPv6 saindo pelo IPv4 público](/s/wiki/doc/nat64-assinantes-so-ipv6-saindo-pelo-ipv4-publico-4vvMDIuBYo) | Um pool NAT64 no espaço público do CGNAT, com PREF64 para os CLATs | Os assinantes recebem só IPv6 e precisam alcançar destinos IPv4 |
| [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-VcYjuAZamH) | A placa de gerência e as rotas dela numa VRF, a default dos assinantes sozinha na tabela principal | A caixa vai a produção e a gerência não pode disputar a rota default |
| [SD-WAN: matriz e filial por túneis GRE com BGP e BFD](/s/wiki/doc/sd-wan-matriz-e-filial-por-tuneis-gre-com-bgp-e-bfd-vuvUucvfJH) | Dois hubs e uma filial, eBGP e BFD em cada túnel, com a política que separa o dentro e o fora | Você liga uma matriz e filiais por túneis |

# Como cada página é organizada


1. **O cenário**: quem se liga a quem, num desenho.
2. **A configuração inteira**, num bloco que a caixa carrega.
3. **O que cada bloco faz**, em linguagem simples.
4. **O que trocar** para o seu caso.
5. **Como aplicar** e **como conferir**.

Cada bloco foi lido pela própria VTY antes de a página ser publicada.


:::info
Para colar um bloco: entre em `configure`, cole, rode `commit check` (ele aponta o que falta antes de aplicar) e só então `commit`. Com acesso remoto, prefira `commit confirmed`, que desfaz sozinho se você perder a caixa.

:::

# Ver também

* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — o primeiro exemplo, com a tela que a caixa mostra em cada passo
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — cada campo do pool
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — tarefas depois que a caixa está no ar
