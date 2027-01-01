# Não encaminha: ler o autoteste do boot

O primeiro lugar a olhar é o **autoteste do boot** (self-test): um relatório que a caixa imprime no console a cada boot, dizendo o que ela conferiu. Esta página traduz as linhas que respondem "por que não encaminha".

# Onde ver

O console é a porta serial, o IPMI ou a tela da máquina virtual. O bloco começa com:

```
=============== Prisma Routing: boot self-test ==============
```

Cada linha é `[ ok ]`, `[warn]`, `[FAIL]` ou `[info]`. As falhas trazem o motivo nas linhas de baixo.

Alguns termos que aparecem:

* **Hugepages** são páginas grandes de memória reservadas para o dataplane: o processador trabalha menos para encontrar cada pacote.
* **DPDK** é a biblioteca que deixa o dataplane falar direto com a placa de rede, sem passar pelo Linux.
* **Workers** são os núcleos da CPU dedicados a encaminhar pacotes.

# Sintoma, significado e o que fazer

| O console diz | O que significa | O que fazer |
|---------------|-----------------|-------------|
| `[warn] running in FIRST BOOT mode: no pinning and no hugepages.` | primeiro boot depois da instalação: o ajuste de CPU e de memória só vale a partir do próximo boot. Até lá, o dataplane sobe conservador, sem DPDK | reinicie a caixa. É o esperado, não um defeito |
| `[warn] running between two tuning plans until the next reboot:` | uma mudança de ajuste pediu mais workers do que o kernel isolou neste boot. A caixa encaminha com os workers já isolados; as duas linhas de baixo dizem quantos agora e quantos depois | reinicie quando puder, para passar ao plano novo. Até lá ela encaminha, com menos núcleos |
| `[info] DPDK is off until hugepages exist; no NIC can be claimed yet` | o mesmo caso do primeiro boot, visto pelo lado da placa | reinicie    |
| `[warn] no dataplane interface: this box has no PCI network card for the` … | a caixa não tem placa que o dataplane possa tomar | veja [show hardware](/s/wiki/doc/nao-encaminha-show-interface-e-show-hardware-rqPhabmtcU). Uma placa virtio numa máquina virtual conta; uma placa que o Linux não vê, não |
| `[warn] no dataplane interface: this box has <n> card(s) and claimed` … | a caixa tem placas e não tomou nenhuma. A única candidata era a placa pela qual ela é alcançada, e não deu para ler dela endereço, MAC e gateway para devolver ao Linux | veja [show hardware](/s/wiki/doc/nao-encaminha-show-interface-e-show-hardware-rqPhabmtcU) e [nomeie a placa](/s/wiki/doc/nao-encaminha-nomear-a-placa-e-reiniciar-o-dataplane-ESuABWlPSE) |
| `[FAIL] the dataplane has no interface, and one is named` | uma placa foi entregue ao dataplane e ele não a tem; as linhas de baixo dizem a que driver ela está presa | veja [as causas](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam) |
| `[FAIL] the dataplane holds interface(s) its driver refused to start:` | o dataplane tem a porta, mas o driver da placa se recusou a iniciá-la; tudo o mais parece certo | veja [as causas](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam) |
| `[FAIL] rx queues: none opened on <placa>` | o mesmo, visto pelas filas: nenhuma fila de recepção foi aberta | veja [as causas](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam) |
| `[warn] rx queues: <n> of <m> on <placa>, <k> requested` | a caixa encaminha, mas a placa abriu menos filas do que o ajuste pediu: só `<n>` workers recebem dela | nada urgente: não impede o encaminhamento; é capacidade, não defeito |
| `[warn] requested and NOT in effect: <regra>` | uma regra de ajuste (hugepages, `isolcpus` e outras) foi pedida e o kernel não a aplicou; a linha de baixo diz o que fazer | veja [as causas](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam), *hugepages* |
| `[FAIL] VPP not responding` | o dataplane não está respondendo; a tela traz as últimas linhas que ele escreveu | veja [o dataplane desistiu](/s/wiki/doc/nao-encaminha-o-dataplane-desistiu-KB0M4HaOKG) |
| `[FAIL] ... has restarted <n> times: it is looping` | o dataplane sobe e cai em laço | veja [o dataplane desistiu](/s/wiki/doc/nao-encaminha-o-dataplane-desistiu-KB0M4HaOKG) |
| `[warn] a card this box has is not on the dataplane` | uma placa instalada depois do boot não foi tomada | `system reboot` entrega a placa; veja [show hardware](/s/wiki/doc/nao-encaminha-show-interface-e-show-hardware-rqPhabmtcU) |

# Como é numa caixa que encaminha

A linha da placa é `[ ok ]` e diz qual placa o dataplane tomou e por quê:

* `claimed by this box with nobody asked`, quando a caixa escolheu sozinha;
* o nome configurado, quando alguém nomeou uma.

# Próximo passo

[Não encaminha: show interface e show hardware](/s/wiki/doc/nao-encaminha-show-interface-e-show-hardware-rqPhabmtcU)
