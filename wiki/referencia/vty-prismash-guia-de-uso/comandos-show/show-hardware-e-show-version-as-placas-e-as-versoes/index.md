# show hardware e show version: as placas e as versões

Esta página explica duas telas que você abre antes de qualquer outra numa caixa nova ou estranha: `show hardware`, com as placas de rede que a caixa tem, e `show version`, com as versões do que está instalado e de pé. Ela faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).


:::info
**Em poucas palavras:** `show interface` responde pelo dataplane, e numa caixa nova vem vazio. `show hardware` responde quais placas físicas o **Linux** enxerga, e marca a que carrega a rota padrão (por onde a caixa é alcançada). `show version` diz as versões, qual build o dataplane está usando agora e quais daemons de roteamento estão rodando ou parados.

:::

# Um exemplo

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

* A primeira linha é a versão instalada em disco, e `plugin:` a do dataplane carregado agora. Aqui as duas são iguais: o normal.
* `daemons:` lista os que rodam e os parados. Aqui `isisd` e `ospf6d` estão parados: uma configuração de IS-IS ou de OSPFv3 não chegaria a lugar nenhum.

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [show hardware: ler a lista de placas](/s/wiki/doc/show-hardware-ler-a-lista-de-placas-O4dwgyZRgh) | As colunas, o MAC, o driver de cada placa e o que a caixa fará com ele, e a linha sobre o que o dataplane já tem |
| [show hardware: a rota padrão e as placas que o dataplane pega](/s/wiki/doc/show-hardware-a-rota-padrao-e-as-placas-que-o-dataplane-pega-PEhHwn7ZCU) | Qual placa carrega a rota padrão, quais o dataplane vai reivindicar e o que acontece com a gerência |
| [show version: versões, build e daemons](/s/wiki/doc/show-version-versoes-build-e-daemons-ricrTQaW4l) | Quais daemons estão de pé, qual build está encaminhando de verdade e o que a tela não confere |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — como entregar a primeira placa ao dataplane
