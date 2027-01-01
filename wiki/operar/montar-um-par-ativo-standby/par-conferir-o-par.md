# Par: conferir o par

Três lugares dizem se o par está montado: `show cgnat ha` (o par inteiro), `show interface` (uma porta) e o autoteste do boot. Esta página mostra o que cada um deve dizer.

# 5. `show cgnat ha` nas duas caixas

```
show cgnat ha
```

A tela responde três perguntas, nesta ordem.

**1. O que esta caixa mapeia:** a impressão digital do mapeamento e os pools.

```
  this box
    mapping fingerprint  <digest>
    pools                <pools>
```

**2. O papel dela:** cada roteador virtual, com o estado, os endereços, o MAC virtual e a prioridade que está **anunciando**. Na caixa A, com tudo no lugar, o estado é `master, holding the address`; na B, `backup`. Se a prioridade anunciada difere da configurada, a linha diz os dois números:

```
      priority           50 (configured 200, and something it tracks is down)
```

Isso é um cabo fora, não um problema de VRRP.

**3. O par:** lido do `peer.conf`, com a data da cópia na linha `copied`. Com os roteadores virtuais casados:

```
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority
```

e com os pools iguais:

```
  the two boxes map every subscriber to the same public address and the same
  port block
```

| Aviso no lugar disso | O que significa | O que fazer |
|----------------------|-----------------|-------------|
| a mesma prioridade nas duas caixas | quem fica com o serviço é decidido pelo endereçamento | mude a prioridade de uma delas |
| um roteador virtual que só uma caixa tem | não há reserva para aquele endereço | declare o mesmo id e endereço na outra |
| um pool que não mapeia da mesma forma | a troca muda endereço e bloco dos assinantes daquele pool | iguale o pool nas duas caixas e copie o `peer.conf` de novo |
| sem `peer.conf`, ou ilegível | a caixa não afirma que as duas concordam | faça a [cópia do peer.conf](/s/wiki/doc/par-commit-save-e-a-copia-do-peerconf-PcoR7vlYmx) |

`show cgnat ha peer <arquivo>` compara contra outro arquivo em vez do `peer.conf`.

# 6. `show interface` diz o papel da porta

Para olhar uma porta só, durante uma falha:

```
show interface enp1s0
```

Numa porta com roteador virtual, a tela traz o papel e cada endereço de serviço com o MAC virtual:

```
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

Na caixa de reserva, a linha diz `backup`. É o papel lido do dataplane, não a configuração. Uma porta sem roteador virtual não mostra linha nenhuma.

# 7. O autoteste do boot

A cada boot, a caixa compara as linhas `vrrp` do arquivo salvo com o que o dataplane realmente tem, e diz no console:

```
  [ ok ] every virtual router the saved configuration names is on the
         dataplane: 1 holding an address, 1 standing by
```

Se o arquivo declara um roteador que o dataplane não aceitou, a linha é `[FAIL]` e diz qual (interface e id). A caixa está no par só no papel, e a outra sustenta o serviço sozinha, sem reserva. O motivo da recusa está no journal de `prisma-routing`. Uma caixa sem `vrrp` não recebe linha nenhuma.

# Próximo passo

[Par: mudar pools e voltar ao mestre](/s/wiki/doc/par-mudar-pools-e-voltar-ao-mestre-X5vmt12bX4)
