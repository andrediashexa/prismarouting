# Volume de log e a partição de registros

Esta página mostra quanto log cada modo do CGNAT gera, e por que a caixa guarda os registros num sistema de arquivos próprio.

# Quanto log

As premissas, para ordem de grandeza e não para precisão: 200 mil assinantes, modo dinâmico, um bloco renegociado \~5 vezes por dia por assinante ativo, \~40 bytes por registro com o enquadramento IPFIX (o formato padrão de log de fluxo).

| Cenário | Registros/dia | Volume bruto/dia | Um ano |
|---------|--------------:|-----------------:|-------:|
| BPA (alocação + liberação) | \~2 milhões   | \~80 MB          | dezenas de GB |
| NAT por fluxo (referência) | \~40 milhões  | \~1,6 GB         | dezenas de TB |
| Determinístico | 0             | 0                | 0      |

Essa tabela é o argumento comercial do CGNAT por bloco em uma linha: guardar um ano de registros passa de dezenas de terabytes para dezenas de gigabytes, ou para nada. Isso pesa no disco do **coletor** (o servidor que recebe e guarda os logs), não no desta caixa.

# Os registros têm sistema de arquivos próprio

O instalador cria três partições: ESP, raiz e `/var/log/prisma-routing`. O terceiro volume guarda a **trilha de configuração** e o **spill** do exportador (o que fica guardado quando o coletor não recebe).

Esta caixa não guarda registros de conexão: ela os exporta. Quem guarda pelo ano que o Marco Civil exige é o coletor.


:::warning
Se o log compartilhasse o sistema de arquivos com o resto, um log cheio impediria a máquina de gravar a própria configuração e a própria trilha, porque ela estaria ocupada registrando quem se conectou a quê. Com volume próprio, um log cheio é só um log cheio.

:::

## O tamanho do volume

* O tamanho padrão é aritmético, e a conta aparece na tela: \~80 MB por dia para 200 mil assinantes em modo dinâmico, ou cerca de **29 GB por ano**.
* O modo determinístico não registra alocação nenhuma e quase não precisa de espaço. Por isso o tamanho é uma pergunta do instalador, e não uma constante.
* A raiz nunca fica com menos de 8 GB.
* Em instalação não assistida, `prisma-routing.log-gb=` responde essa pergunta na linha de comando do kernel.

## Se o volume não montar

O volume é montado com `nofail`. Uma máquina que não dá boot porque o volume de registros sumiu é uma máquina em que ninguém consegue entrar para descobrir o porquê.

Por isso o self-test de boot **reporta onde os registros estão**. Sem isso, uma caixa cujo volume não montou subiria calada gravando na raiz.

# Próximo passo

[O segmento de contadores](/s/wiki/doc/o-segmento-de-contadores-VTXJGN7uHz)
