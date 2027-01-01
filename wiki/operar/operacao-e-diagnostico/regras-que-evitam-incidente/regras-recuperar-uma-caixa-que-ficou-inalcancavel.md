# Regras: recuperar uma caixa que ficou inalcançável

Esta página é para quando a caixa sumiu da rede no instante em que o dataplane subiu. Você vai precisar do console da caixa.


:::info
**Em poucas palavras:** uma caixa sem interface de dataplane, ou sem o par que leva o endereço de gerência, parece uma caixa funcionando. Pelo console, ou você aponta o dataplane só para a placa dos assinantes, ou dá um bloco `interface` à placa de gerência. Depois, `save`.

:::

# Caso 1: o dataplane tomou a placa de gerência e o caminho de volta não funcionou

A caixa saiu da rede no instante em que o dataplane subiu. Pelo console, aponte o dataplane para a placa dos assinantes, e só para ela:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit] commit
prisma# [edit] exit
prisma> save
```

Com uma placa nomeada, todas as outras ficam com o Linux. **Depois reinicie**, ou use `system dataplane restart`, que devolve todas as placas ao kernel, refaz a escolha e sobe o dataplane de novo.


:::warning
**Reiniciar não é zelo.** O `commit` só guarda a escolha, porque trocar a placa de dono derruba o encaminhamento e o bloco de portas de todos os assinantes. Quem escolhe a janela é você, e até lá a placa continua com quem estava.

:::

Uma caixa sem interface de dataplane parece uma caixa funcionando: ela responde, loga e aceita configuração, só não encaminha. Por isso o autoteste diz que ela não tem interface de dataplane e diz o que digitar para dar uma a ela.

# Caso 2: o autoteste diz que a placa foi entregue e nada carrega o endereço

Quando o dataplane toma a placa por onde a caixa é alcançada (numa caixa de uma placa só, é o que acontece sem ninguém pedir), a caixa lê dessa placa o caminho de gerência que vai precisar de volta: o endereço com a máscara, o MAC e o gateway. Ela faz isso no mesmo boot, antes de tirar a placa do Linux.

Esse endereço volta para o par `linux_cp` da interface, e a rota padrão vai para o Linux atrás dele. É por esse par que a caixa passa a ser alcançada.

Se o par não existir, não há para onde o endereço voltar. A caixa sobe encaminhando e **sem ninguém conseguir chegar nela**, só pelo console, no lugar onde ela está. O autoteste diz isso no console, em todo boot, como falha e não como aviso:

```
  [FAIL] this box handed its only card over and NO pair carries the address
        The card this box is reached on was given to the dataplane, and the
        linux_cp pair is where the address the box answers on goes back.
        Without one it comes up forwarding and unreachable from anywhere but
        its console.
        the way back it computed on this boot: enp1s0 192.0.2.10/24
        52:54:00:00:00:01
        without a pair: enp1s0
        give each one an 'interface' block in prismash, and commit:
        the block pairs it under its own name.
```

Leia primeiro a linha do caminho de gerência (`the way back it computed on this boot:`). Ela é o endereço que a caixa tinha, e quem está no console não tem outro lugar de onde tirá-lo.

**O conserto:**


1. Dê à porta um bloco `interface`. A placa leva no dataplane o nome que tinha no Linux, e qualquer bloco para ela cria o par com esse mesmo nome. `linux-name` só é preciso para escolher outro.

   ```
   configure
   interface enp1s0
    no shutdown
    exit
   commit
   ```
2. Depois, `exit` e `save`.


:::warning
**O** `**save**` **não é opcional aqui.** Sem ele, o par some no próximo boot, e a caixa volta ao mesmo lugar.

:::


:::info
**Um aviso que não é falha.** Uma caixa que **não** entregou placa nenhuma e **não** roda protocolo de roteamento continua recebendo só um aviso por não ter par: `[warn] no linux_cp pair on:`. Ela não está quebrada: encaminhar CGNAT sem protocolo de roteamento é uma configuração legítima deste produto.

:::

# Como saber se deu certo

A caixa volta a responder pela rede no endereço de gerência, e o `[FAIL]` do par não aparece mais no boot seguinte.

# Próximo passo

[Regras: um disco morreu debaixo do espelho dos registros](/s/wiki/doc/regras-um-disco-morreu-debaixo-do-espelho-dos-registros-Z6hpSo3eEE)
