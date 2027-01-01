# Autoteste: o ajuste de boot está valendo?

Esta página explica as linhas do autoteste que conferem o ajuste de boot: o que a caixa **pediu** ao kernel (isolamento de núcleos, hugepages e outros) contra o que ela **recebeu**.


:::info
**Em poucas palavras:** o que é lido de volta é o que o **kernel** está fazendo, não o que o arquivo gerado pediu. Uma appliance que se diz ajustada quando o kernel não aceitou o parâmetro é pior que uma que não diz nada.

:::

Um parâmetro pode se perder em três lugares:

* o `update-grub` não rodou;
* a caixa não reiniciou desde então;
* o kernel viu e recusou.

# As quatro respostas por regra

Nenhuma delas se confunde com outra:

| Linha no autoteste | O que significa |
|--------------------|-----------------|
| `[ ok ] every tuning rule this box can read back is in effect (2)` | tudo que dava para conferir está valendo, e diz quantas regras foram |
| `[warn] requested and NOT in effect: isolcpus` | foi pedido e o kernel não está fazendo. A linha de baixo diz o que ele está fazendo em vez disso |
| `[info] cannot be read on this box: nohz_full` | esta caixa não expõe jeito de ler se pegou. Não é "pegou" nem "não pegou" |
| `[info] not requested on this box: 99-prisma-routing.conf` | ninguém pediu esse ajuste aqui. Uma caixa deliberada não pode ter a cara de uma caixa quebrada |

Medido numa caixa cujo kernel recusou o isolamento:

```
  [warn] requested and NOT in effect: isolcpus
         cpu(s) 1-3 were asked for and the kernel is not isolating them
```

* A linha verde **não sai** ao lado de uma regra recusada: uma caixa com metade do ajuste no chão não é uma caixa ajustada.
* Duas regras caem em `cannot be read` em hardware real: o `rcu_nocbs`, que não tem leitura fora de um debugfs só de root, e a lista de CPUs do `irqbalance`, que fica no ambiente do daemon.

# Outras linhas que valem reconhecer

| O que aparece | O que significa | O que fazer |
|---------------|-----------------|-------------|
| `deep C-states left enabled on purpose` | você pôs `PRISMA_LOW_LATENCY=0`, e a caixa está fazendo o que foi mandada | nada: não é aviso |
| `booted a command line older than that file` | `tune.env` foi editado e a caixa ainda não reiniciou desde então | reinicie para valer |
| `the kernel exposes no idle-state driver` | numa máquina virtual não há estado de energia para desligar | nada: esse ajuste não muda nada ali |

Um valor que a caixa não aceita em `tune.env` também aparece aí, com os valores que ela aceita no lugar. O que cada variável aceita está em [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).

# Quando a linha inteira de boot se perdeu, é uma linha

Se o arquivo gerado pede onze parâmetros e o boot não trouxe nenhum, isso é um fato só sobre a caixa (o `update-grub` não rodou, ou ela não reiniciou desde então), e não onze fatos. O autoteste diz uma vez:

```
  [warn] requested and NOT in effect: the kernel command line
         the generated file asks this boot for 11 parameter(s) and it carries
         none of them: update-grub has not run since that file was written, or
         the box has not rebooted since. Run update-grub and reboot
```

Onze cópias da mesma frase num console de oitenta colunas empurrariam todo o resto para fora da tela.

# Quando o próprio conferidor não está lá

Duas linhas separam *"o ajuste não pegou"* de *"ninguém conseguiu conferir"*:

| Linha no autoteste | O que significa |
|--------------------|-----------------|
| `[warn] prisma-routing-tune is not on this box, so what the kernel did with the tuning cannot be read here at all` | não há conferidor nesta caixa. Nada foi medido |
| `[warn] prisma-routing-tune could not say what tuning is in effect, so this box is unmeasured rather than confirmed` | o conferidor está lá e não respondeu. Também não foi medido |

Nenhuma das duas diz que o ajuste está valendo, e nenhuma diz que não está. Uma caixa **não medida** e uma caixa **conferida e boa** não podem ter a mesma cara na tela.

Existe ainda uma resposta que uma caixa entregue não deve ver:

```
  [warn] no way to read back a parameter this box sets: <parâmetro>
```

Ela quer dizer que a caixa escreve um parâmetro para o qual não existe leitura de volta: algo que ela pede e nunca vai conseguir conferir. Se ela aparecer, a caixa ganhou um ajuste novo sem ganhar o conferidor dele.

# Como saber se deu certo

No console do boot, a linha `[ ok ] every tuning rule this box can read back is in effect`, sem nenhum `requested and NOT in effect`.

# Ver também

* [Serviços e ordem de boot](/s/wiki/doc/servicos-e-ordem-de-boot-5587ObqYkN)
* [A caixa subiu e não encaminha](/s/wiki/doc/a-caixa-subiu-e-nao-encaminha-MJT8B3E4jW)
