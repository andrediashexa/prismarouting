# Par: testar a troca

Faça este teste numa janela de manutenção, antes de precisar do par. Ele prova que a caixa de reserva assume e que o assinante volta a navegar.


:::warning
**Cada troca derruba as conexões em curso**, e a volta (pelo `preempt`) derruba de novo. Faça numa janela.

:::

# Passo a passo


1. **Confira o ponto de partida.** Nas duas caixas, `show cgnat ha`: A em `master, holding the address`, B em `backup`, o par casado e os pools iguais.
2. **Anote o endereço público e o bloco de um assinante de teste** na caixa A:

   ```
   show cgnat subscriber <ip do assinante>
   ```
3. **Provoque a falha na caixa A.** Uma de cada vez, e com o tempo de voltar entre elas:
   * **tire o cabo do upstream** (`enp2s0`): prova o `track`. A caixa A deve anunciar 50 e perder para a B;
   * **baixe a prioridade** pela VTY (`vrrp 1 priority 50` e `vrrp 2 priority 50`, `commit`): prova a eleição;
   * **desligue a caixa A**: prova a perda da caixa inteira.
4. **Confira a caixa B.** `show cgnat ha` deve mostrar `master, holding the address`, e o assinante deve voltar a navegar em alguns segundos. Confira `show cgnat subscriber` na B:
   * num pool determinístico, o mesmo endereço público e o mesmo bloco;
   * num pool BPA, um bloco novo.
5. **Desfaça a falha.** Com o `preempt`, a caixa A retoma o serviço. Confira de novo nas duas.


:::info
**Detectar o cabo fora depende de a placa informar a queda de link ao dataplane.** Confira na sua placa: com o cabo fora, `show cgnat ha` na caixa A deve mostrar a prioridade anunciada menor que a configurada.

:::

# Como saber se deu certo

| O que você vê | O que quer dizer | O que fazer |
|---------------|------------------|-------------|
| B passa a `master, holding the address` e o assinante volta em alguns segundos | a troca funciona | siga para a próxima falha |
| com o cabo fora, a prioridade anunciada da A continua igual à configurada | a placa não informa a queda de link ao dataplane | o `track` não vai funcionar por cabo nessa placa |
| num pool determinístico, o assinante volta com outro endereço ou bloco | os pools divergem entre as caixas | iguale os pools e copie o `peer.conf` de novo |

# Ver também

* [Montar um par ativo/standby](/s/wiki/doc/montar-um-par-ativostandby-CkNb7AvtnG)
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic)
