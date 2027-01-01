# Receita: atender uma ordem judicial

A pergunta é sempre a mesma: *quem estava usando o IP público X, porta Y, na data Z?* Esta receita mostra como achar a resposta e quanto ela vale como prova.


:::warning
**A resposta da caixa nem sempre vale para o passado.** As duas fontes (a fórmula e os registros do coletor) não valem a mesma coisa, e confundir uma com a outra é o tipo de erro que só aparece no tribunal.

:::

# Passo a passo


1. **Pergunte à caixa:**

   ```
   show cgnat translation 203.0.113.7 4200
   ```
2. **Leia o tipo da resposta.** Ele diz de onde a resposta veio e quanto vale:
   
   | A resposta diz | De onde veio | Vale para o passado? | O que juntar |
   |----------------|--------------|----------------------|--------------|
   | `FORMULA` + `past or present` | da conta do modo determinístico, que é estável | **sim**, desde que você comprove qual configuração estava em vigor | a saída de `show cgnat history` referente à data |
   | `BPA` + `NOW ONLY` | o bloco foi alocado sob demanda (um dataplane anterior à 0.156.3 imprime `DYNAMIC` aqui) | **não**: descreve só o presente | os registros IPFIX que foram para o coletor |
   | `DETERMINISTIC RESERVE` + `NOW ONLY` | a porta é de um bloco da reserva de um pool determinístico, que a fórmula não atribui a ninguém; a caixa diz quem segura esse bloco agora, se alguém segura | **não**              | os registros que foram para o coletor, como no dinâmico |
3. **Junte a trilha de configuração**, quando a resposta for pela fórmula:

   ```
   show cgnat history          qual configuração estava em vigor, e quem a colocou lá
   show cgnat history verify   confere a cadeia de hash da trilha e aponta a primeira entrada que não bate
   ```


:::info
**Pool determinístico com** `**reserve**`**: a porta pode não ser da fórmula.** Os blocos da reserva são entregues sob demanda, a assinantes que encheram o próprio bloco, e a fórmula não responde por eles. O `show cgnat translation` marca essas portas como `DETERMINISTIC RESERVE` e diz quem segura o bloco agora. Quem responde por um instante passado são os registros `natEvent 16` e `natEvent 17` que foram para o coletor, como num pool dinâmico.

:::

# Como saber se deu certo

Você tem, para a porta pedida, ou a resposta `FORMULA` com a trilha de `show cgnat history` da data (e `show cgnat history verify` sem entrada quebrada), ou os registros de alocação e liberação do coletor que cobrem o instante.

# Ver também

* [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC)
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2)
