# Registros: o que o coletor precisa guardar

Guardar as linhas não basta. Para que um registro responda a um ofício daqui a onze meses, o coletor precisa guardar também o que dá sentido a elas. Esta página lista o quê.

# A lista

| O que | Por que |
|-------|---------|
| **O template IPFIX** de cada exportador | sem ele, os registros são bytes |
| **O marcador de reinício**, `systemInitTimeMilliseconds` (IE 160) | é o que distingue uma caixa que caiu de uma que segue segurando o bloco |
| **O número de empresa** de cada exportador syslog | é por ele que o coletor reconhece de quem é o formato |
| **A identidade do assinante** | liga o bloco a uma pessoa |
| **O instante de cada registro, em UTC** | permite pôr IPFIX e syslog lado a lado |

# O template IPFIX

O **template** é o "molde" que diz como ler os bytes de cada registro IPFIX. A caixa manda o template no começo de cada conexão TCP e o repete a cada minuto. O registro de bloco sobre TCP usa o template **258**. Um coletor com o 256 de uma versão antiga em cache simplesmente espera o novo.

# O marcador de reinício

Guarde o último valor por exportador e domínio de observação.

* Enquanto o valor não muda, uma alocação sem liberação ainda está valendo.
* Quando muda, toda alocação aberta de antes terminou naquele reinício.

No syslog, ele chega como a linha `BOOT-MARKER`. No UDP, a caixa o reenvia a cada 30 segundos. No TCP e no syslog, ele vai uma vez por boot, no começo do fluxo, e mais uma vez logo depois de entregue um transbordo cujo teto descartou registros.

# O número de empresa

Cada linha syslog leva o dado estruturado como `cgnat@<número>`. O número é seu, não tem padrão, e a caixa recusa `logging syslog` sem ele.

# A identidade do assinante

Vai em `subscriberId` no syslog e no elemento 371 `userName` no IPFIX sobre TCP. Vem sempre, com o nome da tabela de identidade ou `unknown`. O UDP não a carrega.


:::warning
**A identidade é dado pessoal.** É o motivo de o log precisar de proteção.

:::

# O instante

É o instante do evento, em UTC, com precisão de milissegundo, igual nos dois formatos.

# Guarde a alocação e a liberação

A liberação repete a identidade que a alocação disse, então qualquer um dos dois registros de um bloco responde sozinho. Mesmo assim, guarde os dois: a liberação é o que fecha o intervalo. Sem ela, a pergunta *"quem segurava esta porta às 14h?"* tem duas respostas.

# Próximo passo

[Registros: quando o coletor some](/s/wiki/doc/registros-quando-o-coletor-some-aNTDdFuxjH)
