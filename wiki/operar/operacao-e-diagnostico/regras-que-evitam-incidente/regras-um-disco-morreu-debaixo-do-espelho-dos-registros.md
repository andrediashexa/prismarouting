# Regras: um disco morreu debaixo do espelho dos registros

Esta página é para caixas instaladas com os registros espelhados em dois discos. Ela diz o que acontece quando um disco morre e como devolver o disco novo ao **espelho** (o arranjo que grava a mesma coisa nos dois discos).

# O sintoma

A morte de um disco **não derruba nada**: o volume continua montado, a gravação continua, a caixa continua encaminhando. Só o autoteste avisa, e ele avisa em todo boot:

```
  [FAIL] the records mirror is DEGRADED: 1 of 2 disks (vda3)
```


:::warning
**Isso é visita ao site, mesmo com a caixa funcionando.** O que sobrou é uma cópia só, e a próxima falha perde o ano inteiro de registros.

:::

Para conferir sem esperar o próximo boot:

```
cat /proc/mdstat
```

| O que aparece | O que quer dizer |
|---------------|------------------|
| `[2/2] [UU]`  | os dois discos   |
| `[2/1] [U_]`  | um só            |

# O conserto


1. Troque o disco.
2. Particione o disco novo e devolva a partição ao arranjo:

   ```
   printf 'label: gpt\n,,R\n' | sfdisk --wipe=always /dev/<disco novo>
   mdadm --add /dev/md0 /dev/<disco novo>1
   ```
3. A cópia recomeça sozinha, e o autoteste passa a dizer `REBUILDING` com o percentual. Isso é o conserto acontecendo, não um defeito.

# Como saber se deu certo

Quando a cópia termina, o autoteste volta a `[ ok ] records mirrored on 2 disks`, e `cat /proc/mdstat` mostra `[2/2] [UU]`.


:::info
**Morreu o disco do sistema, e não o do espelho?** A caixa não sobe sozinha: é reinstalação. Os registros do disco sobrevivente continuam legíveis em outra máquina. Monte a partição dele em qualquer Linux com `mdadm --assemble --run /dev/md0 /dev/<partição>` e depois `mount /dev/md0 /mnt`. Não se perde nada por não ter o outro disco.

:::

# Próximo passo

[Regras: chaves SSH que não nasceram na caixa](/s/wiki/doc/regras-chaves-ssh-que-nao-nasceram-na-caixa-WceeIkpRpg)
