# Servidor físico, passo 4: gravar a ISO e instalar

Da ISO baixada até a caixa pronta para configurar. Inclui um detalhe que pega muita gente: a caixa precisa reiniciar **duas** vezes.

# 1. Baixe e confira a ISO

Baixe a ISO mais nova em <https://prismarouting.com.br/releases/latest/>, junto com o arquivo `.sha256`, e confira se o download veio inteiro:

```
sha256sum -c prisma-routing-<versão>.iso.sha256
```

A resposta tem que ser `OK`.

# 2. Dê boot pela ISO

Escolha um dos dois:

* **Pendrive:** grave com `dd if=prisma-routing-<versão>.iso of=/dev/sdX bs=4M status=progress oflag=sync`, onde `/dev/sdX` é o pendrive inteiro (cuidado para não errar o disco).
* **IPMI, iDRAC ou iLO:** monte a ISO como CD virtual.

# 3. Instale

No prompt que aparece, digite `install` e responda as perguntas. Na pergunta sobre a **placa de gerência**, escolha a porta que você vai usar para acessar a caixa, não a do tráfego. Cada pergunta está explicada em [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

# 4. Reinicie mais uma vez

Depois do primeiro boot já instalado, reinicie de novo:

```
prisma> system reboot
```


:::warning
**Por que dois boots?** No primeiro, a caixa estuda o seu hardware e calcula o melhor ajuste. Esse ajuste só passa a valer no boot seguinte. Até lá ela roda num modo seguro e mais lento, e qualquer teste de desempenho feito nele engana.

:::

# Como saber se deu certo

| Comando | O que você deve ver |
|---------|---------------------|
| mensagens do boot, no console | nenhuma linha `[FAIL]` |
| `show interface` | as portas de tráfego na lista |
| `show system tuning advice` | nenhum aviso; se houver, ele diz o que fazer |

Pronto. O próximo passo é configurar: [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).
