# A reinstalação pela mídia

Esta página mostra como levar a caixa para uma versão nova reinstalando pela mídia, quando o pacote de atualização recusa. Faz parte de [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X).


:::info
**Em poucas palavras:** reinstalar **apaga o disco inteiro**. Antes, leve a configuração para fora, confira que os registros já estão no coletor e que a trilha tem cópia remota, e decida as senhas e comunidades novas. Depois, instale, digite a configuração de volta, `commit`, `save`, e recrie contas e comunidades.

:::


:::warning
**Reinstalar apaga o disco inteiro, inclusive o volume de log.** Esse volume guarda:

* a **trilha de configuração**, que permite dizer qual definição de pool estava em vigor num instante passado. Sem ela, a resposta a um ofício sobre o mês passado deixa de ser sustentável;
* o **transbordo (spill) do exportador**, registros que o coletor ainda não recebeu;
* numa caixa que é o BNG, o **histórico de sessões PPPoE**, que diz quem segurava cada endereço interno.

Os registros de bloco em si não ficam aqui: a caixa os exporta. O que está no volume morre na reinstalação e **nenhum comando deste produto o traz de volta**. Uma caixa reinstalada continua respondendo pelo ano de guarda que já corria.

:::

# O que não sobrevive

| O que | Sobrevive à reinstalação? |
|-------|---------------------------|
| A configuração em vigor | **Não.** Você precisa levá-la para fora e digitá-la de volta |
| As senhas das contas e as comunidades SNMP | **Não**, e não dá para copiá-las da tela: a caixa as mascara ao imprimir a configuração |
| As revisões de rollback | **Não**                   |
| A trilha de configuração, o spill do exportador e o histórico de sessões PPPoE | **Não**                   |
| O que já foi exportado para um coletor IPFIX | **Sim**: está fora da caixa, e a reinstalação não o alcança |
| O que já foi copiado para um syslog remoto | **Sim**, pelo mesmo motivo |

As duas últimas linhas são a razão da ordem dos passos abaixo: o que sobrevive é exatamente o que já estava fora da caixa antes de alguém digitar `yes`.


:::info
**Vindo da HexaRouting?** O pacote do Prisma Routing sempre recusa essa caixa, e há dois cuidados a mais antes do `yes`. Veja [Vindo da HexaRouting: contas e o volume dos registros](/s/wiki/doc/vindo-da-hexarouting-contas-e-o-volume-dos-registros-7Cv2LWUZRC).

:::

# Passo a passo

## 1. Anote a versão que está rodando

```
prisma> show version
```

Guarde a saída inteira no chamado de mudança.

## 2. Leve a configuração para fora da caixa

```
prisma> show running-config
```

É o que está em vigor neste instante. Copie a saída inteira para fora da sessão: ela é escrita para ser digitada de volta no prompt, uma linha por vez, e é o único formato de exportação que existe.


:::warning
**Senhas e comunidades SNMP saem mascaradas.** A caixa não imprime hash de senha nem comunidade SNMP na tela, de propósito: um hash que aparece numa tela compartilhada durante um incidente é um hash que saiu da empresa.

A consequência é que a cópia que você levou **não restaura acesso nenhum**. Depois da reinstalação, as contas e as comunidades são definidas de novo, à mão. Decida quais vão ser **antes** da janela.

:::

## 3. Confira que os registros já estão fora da caixa

**Modo BPA.** Os eventos de alocação vão para o coletor IPFIX enquanto a caixa trabalha, e o que já chegou ao coletor não é afetado. O que morre é o que existe só no volume da caixa. Se a exportação estiver parada ou atrasada, o buraco entre o coletor e a caixa é o que você vai perder. Confira com `show cgnat logging` se não há transbordo pendente.

**Modo determinístico.** Não há alocação para exportar: a prova é o algoritmo mais a configuração que estava em vigor, e é a trilha que diz qual era. Confira a trilha e compare o resumo do topo com a cópia no seu syslog remoto:

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```


:::warning
Se não houver cópia remota da trilha, **pare aqui**. Ela não se reconstrói depois.

:::

## 4. Instale a partir da mídia nova

O procedimento é o de [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) e não muda. Três pontos são diferentes quando a máquina não é nova:

* **O disco alvo é o mesmo de antes**, com tudo que está nele, e a confirmação com a palavra `yes` apaga o disco inteiro.
* **A pergunta sobre quantos gigabytes ficam com o volume de log volta a ser feita.** Responda pelo menos o mesmo número de antes. Responder menos deixa menos espaço para a trilha, para o transbordo do exportador e, numa caixa que é o BNG, para o histórico de sessões PPPoE, sem que nada avise.
* **Se a caixa tinha espelho de registros em dois discos**, o segundo disco é perguntado de novo e apagado pelo mesmo `yes`.

## 5. Digite a configuração de volta

Entre com a senha definida durante a instalação e digite, em modo de configuração, a configuração que você levou no passo 2.

`commit` faz valer agora; `save` faz sobreviver ao próximo boot. São coisas diferentes e as duas são necessárias: uma caixa que recebeu a configuração e não salvou volta vazia no primeiro reboot.


:::warning
**Mudança remota vai com** `**commit confirmed**`**.** Uma caixa recém-instalada é uma caixa em que ninguém conferiu ainda qual interface é qual, e é exatamente onde um endereço no lugar errado corta o próprio acesso de quem está digitando.

:::

## 6. Defina de novo o que saiu mascarado

Recrie as contas e suas senhas, e as comunidades SNMP. Nada disso veio na cópia do passo 2, e uma caixa que roteia sem que a sua NMS a enxergue é uma caixa que ninguém vai perceber ficando doente.

# Como saber se deu certo

* O autoteste do primeiro boot sai **sem nenhuma linha** `**[FAIL]**`.
* `show version` responde com a versão nova, e a linha `plugin` bate com ela.
* `show running-config` traz de volta o que você digitou, comparável linha a linha com a cópia do passo 2, menos os valores mascarados.
* Um assinante real navega, e `show cgnat subscriber` com o IP dele responde com o endereço público e a faixa de portas.
* A NMS volta a consultar a caixa pelo SNMP.

# Ver também

* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — a página que reúne este assunto
