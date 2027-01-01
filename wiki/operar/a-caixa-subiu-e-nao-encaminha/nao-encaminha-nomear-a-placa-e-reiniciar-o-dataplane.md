# Não encaminha: nomear a placa e reiniciar o dataplane

Depois de consertar a causa, falta dizer qual placa o dataplane deve tomar (se for o caso) e fazê-lo subir de novo. Esta página mostra os dois passos.


:::warning
**Reiniciar o dataplane derruba o encaminhamento até ele voltar.** Todo assinante perde o bloco de portas e as sessões abertas; os blocos são alocados de novo conforme o tráfego volta. E o dataplane volta com a configuração **salva**: rode `save` antes, ou o que foi aplicado com `commit` e não salvo não volta.

:::

# 1. Diga qual placa o dataplane deve tomar

```
configure
 system
  dataplane
   interface <nome>
 commit
```

* Um nome que a caixa não tem é recusado, e a recusa lista os que ela tem.
* O `commit` grava a escolha e recalcula o ajuste, mas **não** entrega a placa. A tela diz `NOT IN EFFECT YET` e explica o que a entrega vai derrubar.

# 2. Faça o dataplane subir de novo

Use um dos dois jeitos. Os dois pedem `root` ou uma conta com `operator`.

```
system dataplane restart
```

ou

```
system reboot
```

`system dataplane restart`:


1. devolve todas as placas ao Linux;
2. recalcula o ajuste;
3. toma as placas de novo;
4. sobe o dataplane com a configuração **salva**.

Uma placa que o vigia tinha devolvido é tomada de novo aqui ou no próximo boot.

# Como saber se deu certo

```
show interface
show hardware
```


:::success
`show interface` lista a placa com o estado `up`, e não a frase `the dataplane has no interface to forward on`; `show hardware` diz que o dataplane tem a placa. No boot seguinte, o autoteste mostra `[ ok ]` na linha da placa, `[ ok ] every tuning rule this box can read back is in effect` e nenhum `[FAIL]`.

:::

# Ver também

* [A caixa subiu e não encaminha](/s/wiki/doc/a-caixa-subiu-e-nao-encaminha-MJT8B3E4jW)
