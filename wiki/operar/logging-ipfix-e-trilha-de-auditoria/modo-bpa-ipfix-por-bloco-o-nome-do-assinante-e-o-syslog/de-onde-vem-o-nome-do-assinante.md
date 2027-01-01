# De onde vem o nome do assinante

Esta página mostra como fazer a caixa colocar o nome do assinante (login PPPoE, hostname, MAC) no próprio registro de conexão, a partir de um arquivo, dos leases do DHCP ou da contabilidade RADIUS.


:::info
**Em poucas palavras:** três fontes: `identity file` (um mapa escrito pelo seu provisionamento), `identity dhcp-leases` (o arquivo de lease do ISC dhcpd) ou `identity radius` (a caixa como segundo destino da contabilidade do BNG). `show cgnat identity` mostra quantas entradas existem, nunca o conteúdo.

:::

# Por que isso existe

Uma ordem judicial nomeia uma pessoa. O registro nomeia um endereço privado num instante. Juntar os dois exigia um segundo sistema e um passo manual, feito sob pressão por quem está de plantão, que é exatamente a condição em que se manda a resposta errada. A caixa passa a carregar a identidade no próprio registro.

# Fonte 1: um arquivo de mapa

```
nat
 cgnat
  identity file /etc/prisma-routing/subscribers.map
  identity none
  exit
 exit
```

O arquivo é um assinante por linha, escrito pelo seu sistema de provisionamento:

```
# comentários e linhas em branco são ignorados
100.64.0.5   joao.silva@isp
100.64.0.6   pppoe-4471
```

Regras de leitura:

* **O arquivo é lido inteiro ou recusado inteiro.** Uma linha que não é comentário nem `<endereço> <identidade>` é recusada dizendo qual linha, e a tabela em vigor não muda. Um provisionamento que escreveu uma linha torta pode ter escrito outra, e uma tabela faltando um assinante em silêncio é justamente a falha que isso existe para evitar.
* **Endereço repetido é recusado.** Duas identidades para um endereço são duas respostas para a pergunta que o juiz faz, e escolher uma seria a caixa decidindo qual assinante nomear.
* **Nome com mais de 31 caracteres** é levado em parte, e o `show cgnat identity` conta quantos foram cortados: o assinante existe, e um nome parcial é melhor que registro nenhum.

# Fonte 2: os leases do DHCP

Se você roda IPoE e já tem a resposta no arquivo de lease do seu DHCP:

```
nat
 cgnat
  identity dhcp-leases /var/lib/dhcp/dhcpd.leases
  exit
 exit
```

* A gramática é a do ISC dhcpd.
* A identidade é o `client-hostname` quando o lease tem um, e o endereço `hardware ethernet` quando não tem. O primeiro é o que o suporte reconhece; o segundo é o que sempre existe.
* Lease sem nenhum dos dois não vira entrada, e aquele endereço fica `unknown` em vez de ganhar algo inventado.
* **Só lease** `**active**` **conta.** O arquivo guarda todo lease que o servidor já escreveu, e um `free` ainda carrega o nome do último cliente. Nomear um assinante a partir de um desses seria dar a resposta errada a uma ordem judicial, com cara de certa.
* Endereço renovado aparece várias vezes e **vence o último**, o contrário da regra do mapa estático. Por isso são dois comandos, e não um que adivinha pelo começo do arquivo.

# Fonte 3: a contabilidade RADIUS do BNG

Se a autenticação é PPPoE e a resposta já existe num RADIUS:

```
nat
 cgnat
  identity radius secret <segredo compartilhado> [port <n>]
  identity radius disable
  exit
 exit
```

* Sem `port`, a caixa escuta na 1813, a porta de contabilidade do RADIUS.
* `identity radius disable` fecha o listener.

Aqui a caixa **não é o servidor RADIUS**: ela não autentica ninguém e não responde Access-Request. Ela é um segundo destino da contabilidade, lendo dela uma coisa só: qual assinante está em qual endereço.

| Mensagem de contabilidade | O que a caixa faz |
|---------------------------|-------------------|
| `Start` ou `Interim` com endereço e nome | registra quem está ali |
| `Stop`                    | tira o nome       |
| `Interim` sem endereço    | nada; adivinhar de qual endereço ele falava é como um assinante acaba nomeado no registro de outro |

**O segredo é obrigatório e conferido em todo pacote**, e pacote que não bate é descartado sem resposta. Sem essa conferência, qualquer um que alcance a porta nomearia qualquer assinante em qualquer endereço, e o log de compliance passaria a aceitar ditado.

As duas recusas são contadas separadas. Autenticador ruim é a caixa de outro (ou o segredo desta errado); pacote malformado é cliente quebrado de alguém:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
radius accounting: listening on port 1813
  packets    2 received, 1 applied, 1 answered
  refused    1 bad authenticator, 0 malformed
```

**O segredo não volta em nenhuma tela.** O `show configuration` imprime `secret <set, not shown>`, e o arquivo salvo guarda o valor de verdade, porque a caixa precisa subir o próprio listener depois de um reboot. É o mesmo tratamento que a community SNMP já tem.

# Como saber se deu certo

```
show cgnat identity
```

A tabela mostra quantas entradas existem e quando foi lida. Com RADIUS, `applied` sobe a cada contabilidade aceita e `bad authenticator` fica em zero.

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| `bad authenticator` subindo | segredo diferente entre o BNG e a caixa, ou pacote de outra caixa | confira o segredo dos dois lados |
| `malformed` subindo | cliente RADIUS quebrado | verifique quem está enviando |
| arquivo de mapa recusado | linha fora do formato ou endereço repetido | corrija a linha que a mensagem aponta; a tabela anterior continua valendo |

# Próximo passo

[Como o nome vai para o registro](/s/wiki/doc/como-o-nome-vai-para-o-registro-drwL0dLd02)
