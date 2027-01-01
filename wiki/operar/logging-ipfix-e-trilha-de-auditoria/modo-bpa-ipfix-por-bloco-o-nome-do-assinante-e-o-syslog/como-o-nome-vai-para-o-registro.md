# Como o nome vai para o registro

Esta página explica em que momento a caixa toma o nome do assinante, como ele aparece em cada transporte e o que acontece quando a caixa não sabe quem era.


:::info
**Em poucas palavras:** o nome é tomado **no instante da alocação**, e a liberação repete o mesmo nome. Endereço desconhecido sai como `unknown`, e o registro sai assim mesmo. O nome vai no IPFIX sobre TCP e no syslog; o UDP não carrega identidade.

:::

# Quando o nome é tomado

* **A identidade é tomada no instante da alocação**, não na hora em que o registro sai. Entre uma coisa e outra o lease pode ter mudado de dono, e um registro nomeando quem tem o endereço depois seria bem formado, guardado e errado.
* **A liberação repete o nome que a alocação disse.** O bloco guarda o nome com que foi anunciado, e o registro de liberação lê esse nome de volta, mesmo que a tabela tenha mudado no meio (um lease que trocou de dono, um `Stop` do RADIUS, um mapa reescrito). Assim qualquer um dos dois registros responde sozinho a um ofício, e o que ele diz sobre o mês passado é o que era verdade no mês passado.
* Quando não há nome guardado (um assinante que a tabela nunca teve), a liberação consulta a tabela em vigor naquele instante.

# Quando a caixa não sabe

**Endereço que a caixa não conhece vira** `**unknown**`**, e o registro sai assim mesmo.** Registro faltando é pior que registro incompleto, e o coletor precisa distinguir "a caixa não sabe" de "a caixa não disse".

# É dado pessoal

**Nada imprime uma entrada.** O `show cgnat identity` diz quantas entradas existem e quando o arquivo foi lido. Numa caixa sem tabela, diz que todo registro vai dizer `unknown`:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
```

Nenhuma outra tela desta caixa carrega identidade. A presença dela no log é a razão pela qual o log é protegido.

# Em cada transporte

| Transporte | Como o nome vai |
|------------|-----------------|
| syslog     | `subscriberId`, dentro do dado estruturado |
| IPFIX sobre TCP | elemento **371** `userName` |
| IPFIX sobre UDP | não vai: continua com os sete campos da RFC 8158, sem identidade |


:::info
O id do template do registro de bloco passou de 256 para 258 por causa da identidade. O IPFIX não permite que um id signifique dois conjuntos de campos, e um coletor com o 256 em cache leria os primeiros bytes da identidade como id de pool. Se o seu coletor guarda templates, ele vai simplesmente esperar o novo, que a caixa reenvia a cada minuto.

:::

# Assinante só IPv6, de um pool NAT64

Num [pool NAT64](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd), quem nomeia o assinante é o `Delegated-IPv6-Prefix` (atributo 123 da RFC 4818), o prefixo que o BNG delegou.

* O registro leva o nome da delegação que **cobre** o prefixo do assinante: um /56 delegado a cada cliente de um pool cortado em /56, ou um /48 que cobre todos os /56 de uma empresa.
* Uma delegação mais longa que o assinante (um /60 dentro de um /56) cobre só parte dele, e o registro diz `unknown`.
* Uma delegação nova substitui qualquer outra que ela sobreponha: o prefixo delegado agora é daquele cliente, e a entrada antiga é um `Stop` que não chegou.

# Quando a própria caixa é o BNG

Quando a própria caixa é o BNG (PPPoE), é ela mesma que registra quem segurava cada endereço interno: o histórico de sessões, `show pppoe history`. Ele é escrito no início e no fim de cada sessão, com ou sem resposta do RADIUS, encadeado por hashes como a trilha de configuração e guardado no mesmo volume de log.

O endereço interno e o instante de um registro de bloco levam ao assinante com `show pppoe history address <endereço> at <hora>`. Veja [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O).

# A contabilidade é lida o tempo todo

**A contabilidade é lida a cada segundo, com ou sem exportação ligada.** Antes, ela só era lida depois que o primeiro template IPFIX saía (até um intervalo de template depois do `logging enable`), e todo bloco alocado nesse meio-tempo saía `unknown` mesmo com o BNG já tendo dito quem era.

# Próximo passo

[Quando o seu coletor só fala syslog](/s/wiki/doc/quando-o-seu-coletor-so-fala-syslog-m9dQvIkgzw)
