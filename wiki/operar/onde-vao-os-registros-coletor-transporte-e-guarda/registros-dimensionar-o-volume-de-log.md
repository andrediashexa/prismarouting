# Registros: dimensionar o volume de log

Esta página ajuda a escolher o tamanho do volume de log. **O tamanho do volume é quanto tempo a caixa aguenta um coletor inalcançável.**


:::info
**Em poucas palavras:** no padrão de 30 GB, com um transporte ligado e 200 mil assinantes em BPA, a caixa aguenta cerca de 267 dias de coletor fora do ar em IPFIX sobre TCP, ou 53 dias em syslog. Nada no volume é o histórico de conexões: ele só cobre quedas do coletor.

:::

# Onde se escolhe

O instalador pergunta quantos gigabytes dar ao volume da trilha e do transbordo. O padrão é 30 GB. Numa instalação sem perguntas, a resposta vai em `prisma-routing.log-gb=<n>` ou `log-gb` no arquivo de respostas.

# Como o teto é calculado

O transbordo de cada transporte para num teto tirado do volume:


1. Parte do tamanho que o sistema de arquivos informa.
2. Tira o maior entre 1 GB e um décimo. Isso fica reservado para a trilha de configuração e, numa caixa que é o BNG, o histórico de sessões PPPoE.
3. Divide entre os transportes TCP ligados (IPFIX sobre TCP e syslog: metade para cada com os dois ligados).
4. Nunca fica menos de 256 MB.

O que passa do teto é descartado e contado.

Nos 30 GB padrão, o sistema de arquivos informa 30.065 MB, e um transporte fica com 27.059 MB.


:::warning
**Sem volume próprio, o teto cai para 256 MB.** Se o transbordo não está num volume próprio (o volume não montou no boot, por exemplo), um transbordo maior encheria o disco do próprio sistema e impediria a caixa de gravar a configuração. O `show cgnat logging` diz qual dos dois é, embaixo da linha `file` de cada transporte, e quantos dias o teto aguenta.

:::

# Quanto tempo o teto aguenta

A conta parte de cerca de 2 milhões de registros por dia para 200 mil assinantes em modo BPA. O transbordo guarda o que vai no fio: o IPFIX sobre TCP manda cada registro numa mensagem própria, de cerca de 53 bytes, e uma linha syslog ocupa cerca de 267.

Nos 30 GB padrão, com um transporte ligado (27.059 MB):

| Assinantes em modo BPA | IPFIX sobre TCP por dia | O que 27.059 MB aguentam | syslog por dia | O que 27.059 MB aguentam |
|------------------------|------------------------:|--------------------------|---------------:|--------------------------|
| 50 mil                 | 27 MB                   | cerca de 3 anos          | 134 MB         | cerca de 7 meses         |
| 200 mil                | 106 MB                  | cerca de 267 dias        | 534 MB         | cerca de 53 dias         |
| 1 milhão               | 530 MB                  | cerca de 53 dias         | 2,7 GB         | cerca de 10 dias         |

* Com os dois transportes ligados, cada um aguenta a metade disso.
* No teto fixo de 256 MB, 200 mil assinantes aguentam cerca de 2 dias no IPFIX e meio dia no syslog.

É uma estimativa de ordem de grandeza, com um bloco renegociado umas cinco vezes por dia por assinante ativo. A sua rotatividade de blocos, e o tamanho das identidades dos assinantes no syslog, mudam o número. Em modo determinístico sem `reserve` quase nada é exportado, e o volume serve praticamente só à trilha.


:::warning
**Um coletor fora do ar por mais tempo do que o teto aguenta é perda de registro**, e um volume cheio também. O transbordo passa a ser descartado (contado, mas descartado), e esses registros não chegam nunca ao coletor. Monitore o coletor, não só a caixa: o transbordo existe para cobrir uma queda curta, não para substituir o coletor.

:::

# Espelho em dois discos

Se a caixa tem um segundo disco, o instalador oferece espelhar esse volume nele. O que está ali são registros que o coletor ainda não recebeu. Um disco que os leva abre um buraco no ano de guarda que nada na caixa recompõe.

# Próximo passo

[Registros: conferir a exportação](/s/wiki/doc/registros-conferir-a-exportacao-AztTi2lqeG)
