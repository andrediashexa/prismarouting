# Timeouts e os pisos das RFCs

Esta página diz quanto tempo cada tipo de sessão vive, quais pisos as RFCs estabelecem e o que quebra abaixo deles. Para quem está com pool enchendo e pensou em encurtar timeout.


:::info
**Em poucas palavras:** um **timeout** é quanto tempo uma sessão parada fica aberta antes de a porta voltar a circular. Os padrões já respeitam os pisos das RFCs. A caixa aceita valores abaixo do piso, mas avisa. Encurtar timeout é o último recurso, não o primeiro.

:::

# A tentação, e o que ela custa

Encurtar um timeout é a primeira coisa em que qualquer um pensa quando o pool enche, e funciona: portas reciclam mais rápido e mais assinantes cabem num endereço público.

Só que isso também corta conexões que estão **ociosas, não terminadas**: uma sessão SSH deixada aberta no almoço, um pool de banco de dados, um sensor que fala uma vez por hora. Essas voltam semanas depois como *"desconecta sozinho, aleatório"*, e ninguém atribui isso a um número mudado em outro mês.

# Os pisos

| Timeout | Piso | Referência | Padrão | O que quebra abaixo dele |
|---------|-----:|------------|-------:|--------------------------|
| `udp`   | 120 s | RFC 4787 REQ-5 | 300 s  | Um mapeamento fechando enquanto a aplicação ainda acredita que ele existe |
| `icmp`  | 60 s | RFC 5508 REQ-2 | 60 s   | Uma resposta de eco chegando depois que o mapeamento fechou; lê-se como perda de pacote em todo teste de caminho |
| `tcp-transitory` | 240 s | RFC 5382 REQ-5 | 240 s  | Uma conexão meio-fechada descartada antes de o par terminar de fechá-la |
| `tcp-established` | 7440 s | RFC 5382 REQ-5 | 7440 s | Uma conexão ociosa mas viva, cortada |

Os padrões já estão no piso ou acima dele: uma caixa que ninguém ajustou não dispara aviso nenhum.

# O aviso abaixo do piso


:::info
Esses pisos são **SHOULD**s das RFCs (recomendações, não obrigações), e a caixa os trata como tal: um valor abaixo do piso é **aceito**. Você pode ter um motivo, e uma caixa que recusa é menos útil do que a que você está substituindo. O que ela não faz é aceitar em silêncio.

:::

O aviso vai para **dois lugares**: para quem configurou e para o log. Quem encurta um timeout quando o pool enche e quem diagnostica as desconexões aleatórias seis semanas depois não são a mesma pessoa. Mas os dois não recebem a mesma frase:

* **Na VTY**, o `commit` imprime uma linha por valor, com o nome do timeout, o valor que passou a valer e a RFC:

```
warning:  udp                 119   BELOW the floor RFC 4787 REQ-5 asks for
```

* **No log** ficam também o piso em segundos e o que quebra abaixo dele. Se você quer os três na mesma frase, é o log que responde.

O aviso dispara **uma vez por mudança**: nunca por pacote, nunca por sessão. E um valor exatamente **no** piso não diz nada: um aviso que sempre dispara é um aviso que o operador aprende a pular.

# Páginas desta parte

| Página | Responde |
|--------|----------|
| [Qual timeout vale para uma conexão TCP](/s/wiki/doc/qual-timeout-vale-para-uma-conexao-tcp-tYni8aflVG) | Como uma sessão TCP troca de timeout conforme abre, fecha ou é resetada |
| [Configurar timeouts e a retenção de bloco](/s/wiki/doc/configurar-timeouts-e-a-retencao-de-bloco-dHtD96oEfd) | Os comandos globais e por pool, os timeouts só de pool e o `block-holddown` do BPA |


:::warning
Se o pool está enchendo, encurtar timeout é o último recurso, não o primeiro. Antes dele: [ampliar a capacidade com um segundo pool](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u), reduzir `block-size` numa janela, ou limitar quem está consumindo demais com `max-sessions`.

:::

# Ver também

* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) — a alternativa a apertar timeout
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos por pool
* [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) — a outra causa comum de "desconecta sozinho"
