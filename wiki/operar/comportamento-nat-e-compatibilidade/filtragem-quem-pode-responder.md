# Filtragem: quem pode responder

Esta página explica os dois modos de **filtragem** de um pool: quem, na internet, pode mandar pacotes para uma porta que o assinante abriu.


:::info
**Em poucas palavras:** o padrão, `endpoint-independent`, deixa qualquer um responder e mantém jogos e peer-to-peer funcionando. `address-dependent` só aceita quem o assinante contatou: reduz tráfego não solicitado, mas quebra parte dessas aplicações. A troca não derruba sessão.

:::

# Os dois modos

| Modo | Quem alcança um mapeamento aberto | Custo |
|------|-----------------------------------|-------|
| `filter endpoint-independent` (padrão) | qualquer um                       | tráfego não solicitado chega ao assinante |
| `filter address-dependent` | só o remoto que o assinante contatou | algumas aplicações peer-to-peer param de funcionar |


:::info
A escolha é sua, não do produto. `address-dependent` reduz varredura e tráfego não solicitado chegando ao assinante; em troca, quebra parte do peer-to-peer e de jogos que dependem de conexão vinda de um terceiro. `endpoint-independent` é o padrão porque é o que mantém essas aplicações funcionando.

:::

# Mudar o modo


1. Entre no pool e escolha o modo:

   ```
   configure
    nat
     cgnat
      pool residencial
       filter address-dependent
       exit
      exit
     exit
    commit
   ```
2. Pronto: é ajuste **aplicado no lugar** e não derruba sessão.

# O encaminhamento de porta fica de fora

Um [encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) fica **fora** dessa filtragem. `address-dependent` pergunta "o assinante falou com você antes?", e num encaminhamento a resposta é não, por definição. Se ele entrasse no filtro, a porta aberta funcionaria só para quem o assinante respondeu por último.

# Filtragem não muda o mapeamento

A verificação **não** entra na chave de busca da sessão, de propósito. Colocar o endereço remoto na chave daria ao assinante uma porta externa diferente por destino (mapeamento *dependente* do destino). Isso quebraria exatamente as aplicações peer-to-peer que este produto existe para manter funcionando.

Filtragem e mapeamento são decisões separadas, e só a primeira muda aqui.

# Como saber se deu certo

Depois de mudar para `address-dependent`, um pacote vindo de um host que o assinante nunca contatou passa a ser descartado e aparece em `show cgnat drops`. Se uma aplicação de entrada parou de funcionar logo depois da mudança, volte para `filter endpoint-independent`.

# Ver também

* [Comportamento NAT e compatibilidade](/s/wiki/doc/comportamento-nat-e-compatibilidade-8eYzcDTnmJ) — a visão geral
* [Fragmentos e erros ICMP](/s/wiki/doc/fragmentos-e-erros-icmp-rAcQVfiMeX)
