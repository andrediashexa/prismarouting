# Interface: como conferir

Esta página mostra como conferir uma interface depois de configurar e como ler o relatório que a caixa devolve. É o primeiro lugar a olhar quando uma porta não passa tráfego.


:::info
**Em poucas palavras:** `show interface` lista todas, numa tabela. `show interface <nome>` traz o relatório de uma só, com os contadores, que é onde aparece uma porta no ar mas descartando pacotes.

:::

# O relatório de uma interface

`show interface` lista todas. Nomeando uma, a resposta muda de tabela para relatório:

```
prisma> show interface enp3s0
  enp3s0
    state       up
    mtu         9000
    addresses   200.150.0.1/24
    linux       vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

| Linha | O que significa |
|-------|-----------------|
| `state` | Se a interface está no ar (`up`) ou não |
| `mtu` | O tamanho máximo de pacote em vigor |
| `addresses` | Os endereços da interface |
| `linux` | O nome do par pelo qual o roteamento enxerga a porta |
| `vrf` | A tabela de roteamento; `0 (default)` é a principal |
| `mac` | O MAC da interface |
| `urpf` | O filtro de origem em vigor |
| `cgnat` | O lado do CGNAT; `not attached` quer dizer que a porta não está no CGNAT |
| `counters` | Os contadores de tráfego da porta |

**Os contadores são o motivo de o relatório existir.** "No ar" e "no ar e descartando quatro por cento do que chega" são idênticos numa tabela, e é o segundo caso que gera o chamado.

O nome exato tem precedência: pedir `enp3s0` numa caixa que também tem `enp3s0.100` traz o relatório da interface, não a lista das duas.

## Numa caixa que faz par

**Numa caixa que faz par, o relatório diz o papel da porta**, logo abaixo do CGNAT:

```
    cgnat       in2out
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

É a primeira coisa que importa sobre uma porta quando existe parceira: se os assinantes estão nesta caixa ou na outra. `show cgnat ha` responde isso para a caixa inteira; aqui a resposta é para a porta que você já está olhando.

* O que aparece é o **papel em vigor**, lido do dataplane. O que foi *configurado* está em `show this` e no arquivo salvo.
* Porta sem roteador virtual não mostra linha nenhuma. A maioria não tem, e aviso que aparece sempre é aviso que ninguém lê.

# Os comandos para conferir

| Comando | O que mostra |
|---------|--------------|
| `show interface <nome>` | O relatório, com estado, endereços, VRF, MAC e contadores |
| `show dhcp client` | A concessão de cada interface por DHCP: endereço, roteador, servidor, DNS, quando expira e a distância da rota padrão |
| `show interface terse` | Uma linha por interface, com **duas** colunas de estado: `Admin`, que é o que alguém configurou, e `Link`, que é o que o cabo está fazendo |
| `show interface description` | A descrição de todas, ao lado dessas duas colunas |
| `show interface utilization <nome>` | Amostra os contadores e mostra quanto está passando agora, em bit/s |
| `monitor interface <nome>` | O mesmo, ao vivo, num gráfico por sentido redesenhado a cada segundo até `q` |
| `show running-config` | O bloco da interface como o equipamento o lê de volta: o que está lá é o que está em vigor, não o que foi digitado |

**Como ler** `**Admin**` **e** `**Link**` **em** `**show interface terse**`**:**

| Admin / Link | O que indica |
|--------------|--------------|
| up/up        | Normal: configurada no ar e com enlace |
| up/down      | Problema de enlace: cabo, óptica ou o outro lado |
| down/down    | A interface está em `shutdown` |

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a visão geral e o roteiro das páginas
* [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) — a referência completa do `show interface`
