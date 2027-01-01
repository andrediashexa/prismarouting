# commit e suas variantes

Esta página lista todas as formas do `commit` e diz quando usar cada uma. Ela faz parte de [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA).


:::info
**Em poucas palavras:** `commit` aplica. `commit check` só confere. `commit confirmed` aplica e desfaz sozinho se você não confirmar — use ao mexer remoto. `remap`, `cutoff` e `diverge` são palavras que você precisa dizer para mudanças perigosas passarem. `commit at` agenda.

:::

# Exemplo: uma mudança remota segura

```
prisma# [edit] commit check
prisma# [edit] commit confirmed 5 comment "teste"
prisma# [edit] commit
```


1. `commit check` confere a candidata sem tocar no equipamento.
2. `commit confirmed 5 comment "teste"` aplica, grava o comentário `teste` com a revisão e arma um desfazer automático em 5 minutos.
3. Você confere que ainda alcança a caixa e digita `commit`, que confirma. Sem isso, a caixa volta sozinha ao que estava.

# Todas as variantes

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `commit` |           | aplica a candidata |
| `commit check` |           | valida sem aplicar |
| `commit remap` |           | aplica uma mudança que move assinantes existentes para novos endereços públicos e blocos |
| `commit cutoff` |           | aplica uma mudança que deixa de anunciar o prefixo por onde esta sessão chegou |
| `commit diverge` |           | aplica uma mudança que mapeia assinantes de forma diferente do par com quem esta caixa divide um endereço de serviço |
| `commit confirmed [<1-60>]` | minutos; sem número, 10 | aplica, e desfaz sozinho a menos que seja confirmado |
| `commit at <quando>` | `03:00`, `amanhã`/`tomorrow 03:00`, dia da semana, `AAAA-MM-DD HH:MM` ou `in <n> minutes\|hours` | a própria caixa aplica a candidata nesse momento; nada é aplicado agora |
| `commit comment <texto>` | texto livre; aspas em volta são retiradas | registra uma nota junto com este commit, que `show rollback` mostra ao lado da revisão |

`commit` funciona em qualquer nível do modo de configuração — dentro de `nat`, de `cgnat`, de um pool, de uma conta, de um bloco de roteamento — e depois dele você continua no nível em que estava. No modo operacional ele é recusado: entre com `configure` antes.

# Como as palavras se combinam

* `remap`, `cutoff` e `diverge` combinam entre si, em qualquer ordem, e vêm **antes** de `confirmed` ou de `comment`. Exemplos que funcionam: `commit remap comment "ampliação do pool residencial"` e `commit cutoff remap confirmed 5`.
* Cada uma reconhece só a consequência que nomeia: `diverge` não deixa passar um corte que pedia `cutoff`.
* `confirmed` e `comment` vão juntos, nessa ordem.
* `commit check` vem sozinho: é uma pergunta, não aplica nada, e o que vier depois de `check` não muda a resposta.

| Digitado | O que a caixa faz |
|----------|-------------------|
| `commit confirmed 5 comment "teste"` | janela de 5 minutos, e o comentário `teste` gravado com a revisão |
| `commit comment teste confirmed 5` | recusa: `'confirmed' comes first` — nada é aplicado |
| `commit comment "teste confirmed 5"` | grava o comentário `teste confirmed 5`, sem janela: entre aspas é texto |

A recusa da segunda linha existe porque quem digita aquilo espera um desfazer automático. Antes, ela gravava tudo como comentário e não abria janela nenhuma.

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [commit check: conferir antes de aplicar](/s/wiki/doc/commit-check-conferir-antes-de-aplicar-dSivPquvM6) | O que o `check` confere, o que ele avisa e o que ele não garante |
| [commit remap e commit diverge: mudanças que movem assinantes](/s/wiki/doc/commit-remap-e-commit-diverge-mudancas-que-movem-assinantes-FiwjkFJDQ0) | Por que o `commit` recusa remapear assinantes, e a conferência com o par de HA |
| [commit cutoff: o prefixo que carrega a sua sessão](/s/wiki/doc/commit-cutoff-o-prefixo-que-carrega-a-sua-sessao-Ntx9Q6orD4) | A trava contra retirar o anúncio por onde você mesmo chegou |
| [commit confirmed: a rede de segurança para mudar remoto](/s/wiki/doc/commit-confirmed-a-rede-de-seguranca-para-mudar-remoto-eJdtMmEiTP) | A janela que desfaz sozinha, como confirmar, reboot dentro da janela |
| [commit at e system reboot at: agendar](/s/wiki/doc/commit-at-e-system-reboot-at-agendar-Nl1Zc6UZaJ) | Como deixar a caixa aplicar ou reiniciar num horário |

# Ver também

* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — a página que reúne este assunto
* [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) — cada recusa e a saída
