# Recusas na hora: interface que não existe e linha do FRR

Esta página mostra dois erros que a VTY pega antes de virarem problema: um nome de interface que a caixa não tem e uma linha que o FRR não entende. Também explica o que muda no boot.


:::info
**Em poucas palavras:** um nome de interface errado é recusado no `commit` e no `commit check`, com a lista das interfaces que existem. Uma linha de roteamento é conferida pelo próprio FRR assim que você aperta Enter; se ele não aceita, nada é guardado.

:::

# Um nome de interface que não existe

```
error: interface enp2s1: this box has no such interface
    it has: enp1s0, enp2s0
    (a linux_cp pair answers to both its dataplane name and its Linux one)
    the statement would commit and do nothing
```

Sem essa recusa, `interface enp2s1` (um erro de digitação de `enp2s0`) commitaria limpo, apareceria na configuração em vigor e não faria nada.

* **Quando aparece:** no `commit` e no `commit check`.
* **O que mostra:** a lista do que a caixa tem. É a mesma fonte da completação, então você não precisa ir procurar.
* **Onde vale:** em **qualquer** bloco `interface`, com qualquer declaração dentro (endereço, MTU, descrição, lado do CGNAT, VRRP, uma linha do OSPF), e no `interface <nome> inside|outside` que o nível `cgnat` ainda aceita.
* **Exceções:** os nomes que **criam** uma interface: `interface loop<n>`, `interface ae<n>` e `interface <pai>.<tag>` (o pai precisa existir). Estão na página de configuração de interface.

**Placa que o Linux tem e o dataplane ainda não pegou.** A recusa é outra, porque o motivo é outro: `the dataplane does not hold this card`. A placa aparece em `show hardware`. O dataplane só pega placas quando inicia: `system dataplane restart` entrega a placa a ele, sem reiniciar a caixa.


:::info
Uma interface do `linux_cp` (o par que liga uma interface do dataplane ao Linux) atende por **mais de um nome** quando o `linux-name` é outro: o do dataplane (`enp1s0`) e o do Linux (`vppwan0`). Os dois são aceitos, porque os dois são reais e o FRR usa o segundo. Uma placa sem `linux-name` chama-se `enp1s0` dos dois lados.

:::


:::warning
**No boot é diferente.** Uma placa que o arquivo salvo cita e o dataplane não tem **não** derruba o arquivo. A caixa aplica tudo o que não depende dela e deixa esperando só o que depende (o bloco da placa, as sub-interfaces, as linhas de roteamento que a citam). Ela avisa no console e lista o que ficou de fora em `show configuration pending`.

Já uma linha que a VTY não consegue ler faz o arquivo ser recusado **inteiro**: aplicar metade de um arquivo deixaria a caixa segurando metade dele.

Com o dataplane inalcançável, a checagem de nomes é **pulada, não reprovada**: uma VTY que não consegue commitar enquanto o dataplane está fora não serve para consertá-lo.

:::

# Uma linha do FRR é conferida na hora

Dentro de um bloco do roteamento, e no topo para as linhas que vão ao FRR, a linha é entregue ao próprio FRR para conferência **antes** de ir para a candidata. Se ele não aceita, a linha é recusada no prompt, com a resposta dele, e nada é guardado:

```
prisma# [edit router bgp 65000] netwrk 10.0.0.0/8
error: not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: netwrk 10.0.0.0/8
    '?' lists what this level takes
```

* É a gramática inteira do FRR, e funciona mesmo com o daemon do protocolo parado.
* Um bloco que o FRR recusa não é aberto.
* Se o FRR não pôde ser consultado, a linha é guardada e o prompt avisa que ela não foi conferida. O `commit` confere de novo.

# Ver também

* [Descobrir comandos no VTY: o ?, as abreviações e as recusas](/s/wiki/doc/descobrir-comandos-no-vty-o-as-abreviacoes-e-as-recusas-tcggHYcsz1): a visão geral
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ): os nomes que criam uma interface
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA): o `show configuration pending`
