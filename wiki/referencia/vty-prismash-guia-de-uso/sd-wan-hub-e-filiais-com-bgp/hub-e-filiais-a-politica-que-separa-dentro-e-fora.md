# Hub e filiais: a política que separa dentro e fora

Esta página traz a política de roteamento que você digita em toda caixa Prisma do SD-WAN. Ela impede que a rede de dentro dos túneis e a rede dos provedores troquem rotas.


:::info
**Em poucas palavras:** quatro políticas, duas para as sessões dos túneis e duas para a sessão do provedor. Todas terminam com `default-action reject`: o que ninguém previu é descartado.

:::

# Dentro e fora: overlay e underlay

* O **overlay** é o que vai dentro dos túneis: as LANs dos sites.
* O **underlay** é o que está fora: os endereços de WAN, a rota padrão do provedor, a internet.

Nenhum dos dois pode chegar ao outro. Dois exemplos do que dá errado:

* uma rota para a própria ponta remota de um túnel, aprendida pelo túnel, faz o túnel rotear para dentro de si mesmo;
* uma rota padrão aprendida de uma filial puxa o tráfego de internet do hub para dentro de um túnel.

# A política

Digite a mesma política em toda caixa Prisma:

```
configure
 policy-options
  as-path LOCAL ^$
  prefix-list UNDERLAY
   0.0.0.0/0
   192.0.2.0/24
   exit
  policy-statement OVERLAY-IN
   term underlay
    from prefix-list UNDERLAY
    then reject
    exit
   term tunnels
    from route-filter 10.255.0.0/16 orlonger
    then reject
    exit
   term lans
    from route-filter 10.0.0.0/8 upto /24
    then accept
    exit
   default-action reject
   exit
  policy-statement OVERLAY-OUT
   term tunnels
    from route-filter 10.255.0.0/16 orlonger
    then reject
    exit
   term lans
    from route-filter 10.0.0.0/8 upto /24
    then accept
    exit
   default-action reject
   exit
  policy-statement UNDERLAY-IN
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action accept
   exit
  policy-statement UNDERLAY-OUT
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action reject
   exit
  exit
 commit
```

| Política | Aplicada | O que garante |
|----------|----------|---------------|
| `OVERLAY-IN` | nas sessões dos túneis, na entrada | de um túnel, só as LANs dos sites: nunca uma rota padrão, um prefixo de WAN ou uma sub-rede de túnel |
| `OVERLAY-OUT` | nas sessões dos túneis, na saída | para dentro de um túnel, o mesmo conjunto e nada mais |
| `UNDERLAY-IN` | na sessão do provedor, na entrada | nada do espaço do overlay é aceito de fora |
| `UNDERLAY-OUT` | na sessão do provedor, na saída | nenhum prefixo do overlay é anunciado ao provedor |

`default-action reject` é o que faz disto uma garantia, e não uma lista dos vazamentos que alguém lembrou: um prefixo que ninguém previu é descartado.

**Ajuste para a sua rede:**

* troque `192.0.2.0/24` pelos seus prefixos de WAN e `10.0.0.0/8` pelo espaço do seu overlay;
* um hub que anuncia um prefixo público próprio acrescenta ao `UNDERLAY-OUT` um termo que aceita exatamente ele.

# O que muda conforme o site

| Site | Termo | O que acrescentar | Por quê |
|------|-------|-------------------|---------|
| filial | `lans` do `OVERLAY-OUT` | `from as-path LOCAL` | a filial anuncia só o que ela origina (`^$` é um AS path vazio). Sem isso, uma filial passa as rotas de um hub para o outro e vira um caminho entre os hubs, o caminho por onde um túnel quebrado mandaria o tráfego |
| hub B | `lans` do `OVERLAY-OUT` | `set as-path-prepend 4200000002` | é isso que o faz reserva |


:::warning
**Escreva a política em toda caixa, de qualquer jeito.** Onde a WAN está numa VRF própria (`tunnel underlay vrf`), as duas tabelas já estão separadas e a política é uma segunda guarda. Onde não pode estar (um túnel WireGuard não tem VRF de underlay, e um hub com sessão BGP com o provedor na tabela principal), **a política é a única guarda**.

:::

# Próximo passo

[Hub e filiais: configurar o hub e as filiais](/s/wiki/doc/hub-e-filiais-configurar-o-hub-e-as-filiais-kYlmYVHkOp)
