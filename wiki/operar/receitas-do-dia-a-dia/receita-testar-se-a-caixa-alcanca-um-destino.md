# Receita: testar se a caixa alcança um destino

Esta receita testa, sem sair da VTY, se a caixa chega a um destino. Qualquer conta pode rodar, inclusive a somente leitura, porque nada muda.

# Os comandos

```
ping 198.51.100.1
ping 198.51.100.1 count 20 source 203.0.113.1
traceroute 198.51.100.1
mtr 198.51.100.1 count 10
```

| Opção | O que faz |
|-------|-----------|
| `count` | no `ping`, quantos pacotes manda (5 por padrão, até 100); no `traceroute`, quantos saltos percorre no máximo; no `mtr`, quantos ciclos faz |
| `source` | o endereço de origem. Sempre um endereço, nunca um nome |

# O que saber

* Os endereços saem sem resolução reversa, para não depender de um DNS que pode ser justamente o que está quebrado.
* O `mtr` sai como relatório, legível num console serial.
* Todos param sozinhos: pelo `count`, ou em 300 segundos no pior caso. Ctrl-C devolve o prompt antes disso.


:::info
**O teste mede a caixa, não o assinante.** Ele sai pela pilha de rede do Linux da caixa, isto é, pelas rotas do roteamento. Responde *"a caixa chega lá?"*, e não *"o assinante chega lá?"*.

:::

# Ver também

* [Receita: um assinante está sem internet](/s/wiki/doc/receita-um-assinante-esta-sem-internet-oaIx9ylt56)
