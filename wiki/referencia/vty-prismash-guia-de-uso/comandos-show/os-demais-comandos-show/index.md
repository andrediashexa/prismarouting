# Os demais comandos show

Esta página reúne os comandos `show` que não têm página própria, separados por assunto. Use como referência rápida para achar o comando certo. Ela faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).


:::info
**Em poucas palavras:** a lista está dividida em três páginas por assunto (configuração e interfaces; sistema e versões; roteamento, PPPoE e integrações). Três comandos com saída mais rica têm página própria: `show system load`, `show traffic by-set` e `capture`. O que não é respondido pela própria caixa é repassado ao `vtysh` do FRR, então a sintaxe completa do FRR vale depois da primeira palavra.

:::

# Um exemplo

```
prisma> show configuration compare
```

Mostra as diferenças da candidata (o que você digitou e ainda não aplicou) contra a configuração em vigor, ou `no differences`. É o comando para "o que eu estou prestes a aplicar?".

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [Os demais show: configuração e interfaces](/s/wiki/doc/os-demais-show-configuracao-e-interfaces-8DeNB7zfGZ) | A configuração candidata e em vigor, rollback, interfaces, placas, LACP e túneis |
| [Os demais show: sistema e versões](/s/wiki/doc/os-demais-show-sistema-e-versoes-jeSrKoDPdv) | CPU, memória, ajustes das placas, gerência, carga, tuning, logging, uptime, versão e licença |
| [Os demais show: roteamento, PPPoE e integrações](/s/wiki/doc/os-demais-show-roteamento-pppoe-e-integracoes-pjGvgStv3l) | Rotas, BGP, OSPF, IS-IS, BFD, políticas, NAT64, PPPoE, RADIUS, SNMP e o registro de eventos |
| [show system load: quanto falta para o limite](/s/wiki/doc/show-system-load-quanto-falta-para-o-limite-ozeZ199q7L) | Quão carregado está o encaminhamento, por worker, e quanto ele ainda carrega |
| [show traffic by-set: o tráfego por conteúdo](/s/wiki/doc/show-traffic-by-set-o-trafego-por-conteudo-v9AxZpEUhZ) | Quanto do tráfego é de cada conjunto de prefixos (YouTube, Netflix…) |
| [capture: os pacotes de um assinante](/s/wiki/doc/capture-os-pacotes-de-um-assinante-gGfAuevyXo) | Como capturar o tráfego de um assinante por alguns segundos e ler o resumo por porta |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
