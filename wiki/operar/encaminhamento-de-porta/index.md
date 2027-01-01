# Encaminhamento de porta

Esta página mostra como abrir uma porta de entrada para um assinante (câmera, servidor pequeno, console de jogo) sem lhe vender um endereço público, e por que o equipamento recusa alguns pedidos.


:::info
**Em poucas palavras:** um **encaminhamento de porta** (*forward*) liga uma porta pública ao endereço privado do assinante. Você escolhe só a **porta**, e ela precisa estar **dentro do bloco** do próprio assinante. O endereço público é sempre o dele. A mudança não derruba ninguém.

:::

Um assinante atrás de CGNAT não é alcançável de fora, e alguns precisam ser. A resposta antiga do provedor era "compre um endereço público", uma venda perdida justamente quando não há endereços, que é o motivo de o CGNAT estar ali.

# Como fazer


1. Descubra o bloco do assinante. A porta pública sai dele:

   ```
   show cgnat subscriber 100.64.0.5
   ```
2. Escolha uma porta **dentro** desse bloco e configure o forward (aqui, porta pública TCP 6200 para a porta 80 do assinante):

   ```
   configure
    nat
     cgnat
      pool residencial
       forward tcp 6200 to 100.64.0.5 80
       exit
      exit
     exit
    commit
    exit
   save
   ```
3. Confira a lista de forwards:

   ```
   show cgnat forward
   ```

É ajuste **aplicado no lugar**: não derruba sessão de ninguém.


:::info
A porta pública não é um número que você inventa: é um número que você tira do bloco do assinante.

:::

## Em pools com filtragem e em NAT64

* **Pool com** `**filter address-dependent**`**:** o forward funciona igual. A porta encaminhada fica fora dessa filtragem, porque quem chega por ela nunca foi contatado antes pelo assinante, e esse é o propósito do forward.
* [**Pool NAT64**](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) (fica em `nat` > `nat64`): o forward é o mesmo e nomeia um endereço IPv6 do prefixo do assinante (`forward tcp 6200 to 2001:db8:1200:ab00::5 80`). Quem chega de fora pelo IPv4 alcança aquele host IPv6.

# O endereço público não é escolha sua

Você informa a **porta** pública, nunca o **endereço**. O endereço é o do próprio assinante, o que o mapeamento já atribui a ele. São dois motivos, e os dois são propriedades que o resto do equipamento já garante:

* **Pareamento de endereço** (RFC 4787 REQ-2). Um assinante que recebe tráfego num endereço e envia de outro não está pareado, e aplicações que conferem de onde veio a resposta enxergariam dois pares diferentes.
* **A aritmética reversa.** É ela que recupera o assinante a partir de (endereço público, porta) sem consulta a tabela. Um forward em outro endereço seria um mapeamento que a fórmula não produz, e todo leitor da trilha calcularia a resposta errada exatamente para aquelas portas.

Até onde a caixa garante o pareamento: **sempre**, num pool determinístico sem `reserve`, onde cada assinante tem um bloco só. Em pool dinâmico, e no bloco extra que sai de uma `reserve`, quando o assinante enche o bloco e ganha outro, a caixa **procura um bloco livre no endereço público dele** antes de pegar qualquer um. É preferência, não regra, porque recusar a extensão custaria tráfego ao cliente. A linha `RFC 4787 REQ-2 paired:` de `show cgnat blocks` mostra a conta do seu pool. O encaminhamento continua recusado em qualquer endereço que não seja o primeiro do assinante, que é o lado conservador disso.

## A recusa de porta fora do bloco

Por isso a porta pública **precisa cair dentro do bloco** que o pool atribui àquele assinante. Um forward fora do bloco é recusado, nomeando o assinante cujo bloco ele teria tomado:

```
public port 2048 belongs to 100.64.0.9's block, not to 100.64.0.5's.
100.64.0.5 holds 200.150.0.17:1536-2047
```

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [Mesma porta em vários endereços e como remover](/s/wiki/doc/mesma-porta-em-varios-enderecos-e-como-remover-clZrGMyy9z) | Quantas vezes a mesma porta pode ser vendida, o que é recusado e como apagar um forward |
| [Forward em pool dinâmico: o bloco preso](/s/wiki/doc/forward-em-pool-dinamico-o-bloco-preso-ECFaLEukON) | Por que o forward prende o bloco do assinante, as recusas típicas e o que vai para o log |

# Como saber se deu certo

```
show cgnat forward
show cgnat subscriber 100.64.0.5
```

Depois, do lado de fora, alcance o endereço público do assinante na porta configurada.


:::success
O forward listado no pool, a porta dentro do bloco do assinante e a conexão entrando de fora: pronto, sem gastar um endereço público.

:::

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o campo `forward` e os demais aplicados no lugar
* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — o bloco de onde a porta tem de sair
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — a versão curta desta tarefa
