# Instalação: registros, espelho em dois discos e instalação não assistida

Esta página trata de três escolhas da instalação: o volume onde ficam os registros, o espelho desse volume em dois discos e a instalação sem perguntas. Ela faz parte de [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).


:::info
**Em poucas palavras:** a caixa não guarda registros de conexão, ela os exporta. O volume de log guarda a trilha de configuração e o que o coletor ainda não recebeu. Com um segundo disco, você pode espelhar esse volume. Para instalar sem perguntas, use um arquivo de respostas.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [O volume de log](/s/wiki/doc/o-volume-de-log-UthhDCc8da) | As três partições, o que fica no volume de log e como escolher o tamanho |
| [Espelho do volume de log em dois discos](/s/wiki/doc/espelho-do-volume-de-log-em-dois-discos-VibDzAeqG6) | Por que espelhar só esse volume, e como o self-test mostra o estado do espelho |
| [Instalação não assistida](/s/wiki/doc/instalacao-nao-assistida-425fawXQim) | Os parâmetros da linha de comando do kernel e o arquivo de respostas |

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5): a página que reúne este assunto
* [Volume de log e a partição de registros](/s/wiki/doc/volume-de-log-e-a-particao-de-registros-strGbRtcpA): quanto log cada modo do CGNAT gera
