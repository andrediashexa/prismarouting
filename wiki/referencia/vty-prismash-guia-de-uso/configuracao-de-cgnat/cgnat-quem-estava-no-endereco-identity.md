# CGNAT: quem estava no endereço (identity)

Esta página mostra como fazer o registro do CGNAT trazer a identidade do assinante, e não só o endereço privado. Serve para quem responde a ordens judiciais.


:::info
**Em poucas palavras:** uma ordem judicial nomeia uma pessoa; o registro nomeia um endereço privado num instante. Com `identity`, a caixa lê quem estava naquele endereço no instante da alocação e põe isso no registro. Ninguém precisa cruzar duas bases sob pressão.

:::

# Os termos

**RADIUS** é o servidor que autentica os assinantes; o **accounting** são as mensagens que o BNG (o concentrador dos assinantes) manda a ele dizendo quem conectou e com qual endereço.

# De onde a identidade pode vir

Todos os comandos ficam dentro de `nat` > `cgnat`.

| Comando | De onde a identidade vem |
|---------|--------------------------|
| `identity file <caminho>` | um arquivo com uma linha por assinante: `<endereço-interno> <identidade>` |
| `identity dhcp-leases <caminho>` | o arquivo de leases do servidor DHCP (formato ISC dhcpd); só lease ativo conta |
| `identity radius secret <segredo> [port <n>]` | o accounting RADIUS que o BNG já manda; sem `port`, 1813 |
| `identity radius disable` | para de ouvir o accounting |
| `identity none` | nenhuma tabela: todo registro diz `unknown` |

# O que saber

* A caixa **não** é um servidor RADIUS. Ela só ouve o accounting, confere cada pacote com o segredo compartilhado e descarta sem resposta o que não confere.
* Sem `secret`, o `commit` recusa a linha.
* O caminho do arquivo é configuração; o conteúdo do arquivo não é.
* **Nenhuma tela mostra uma identidade.** `show cgnat identity` diz quantas a caixa tem e quando as leu.
* O segredo do RADIUS sai como `<set, not shown>` no `show running-config`.

# Como saber se deu certo

Rode `show cgnat identity`: ele deve mostrar quantas identidades a caixa tem e quando as leu.

# Próximo passo

* [CGNAT: timeouts globais](/s/wiki/doc/cgnat-timeouts-globais-A9WvWc4KXQ)
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — a visão geral
