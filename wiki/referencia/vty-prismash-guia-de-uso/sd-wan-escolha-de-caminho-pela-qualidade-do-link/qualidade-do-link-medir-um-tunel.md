# Qualidade do link: medir um túnel

Esta página mostra como ligar a medição de qualidade num túnel e escolher os limites que fazem um caminho ser considerado ruim.


:::info
**Em poucas palavras:** `quality probe stamp` para uma caixa Prisma na outra ponta, `quality probe icmp` para outro fabricante. Limites de perda, latência e jitter em `quality threshold`. Sem limite nenhum, o túnel é só medido.

:::

# Exemplo comentado

Na filial, em cada túnel até o hub:

```
configure
 interface tun0
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 interface tun1
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 commit
```

Cada túnel passa a ser medido com STAMP. Ele é considerado ruim com mais de 5 % de perda, 60 ms de latência ou 30 ms de jitter, mantidos por 5 segundos.

# As sentenças

**Como medir**

| Sentença | O que faz | Padrão |
|----------|-----------|--------|
| `quality probe stamp` | mede com STAMP (RFC 8762): ida e volta, e a perda e o jitter de **cada sentido**. Para uma caixa Prisma na outra ponta | não medido |
| `quality probe icmp` | mede com ping (ICMP echo): **só ida e volta**, sem número de um sentido. Para um roteador de outro fabricante | não medido |
| `... destination <endereço>` | para onde vão as sondas; sem ela, a outra ponta do /30 ou /31 do túnel | a outra ponta |

**Quando o caminho é ruim**

| Sentença | O que faz | Padrão |
|----------|-----------|--------|
| `quality threshold loss <1-100>` | perda acima da qual o caminho é ruim, em % | nenhum |
| `quality threshold latency <1-60000>` | a média da ida e volta, em ms | nenhum |
| `quality threshold jitter <1-60000>` | a diferença média entre duas idas e voltas seguidas, em ms | nenhum |

**Quando mudar**

| Sentença | O que faz | Padrão |
|----------|-----------|--------|
| `quality hold <0-3600>` | segundos que o caminho precisa ficar ruim, ou bom de novo, antes de mudar | 10     |
| `quality hysteresis <0-90>` | quanto abaixo de cada limite, em %, o caminho precisa ficar para voltar | 20     |

Os três limites podem ir numa linha só ou em linhas separadas, e qualquer um pode faltar.


:::info
**Sem nenhum limite, o túnel é medido e nunca rebaixado.** Serve para olhar os números antes de decidir os limites.

:::

# Quem responde às sondas

**Toda caixa responde STAMP em todo túnel**, sozinha. O hub não precisa de configuração para que a filial o meça, e vice-versa. Um equipamento de outro fabricante que fale STAMP ou TWAMP Light também é respondido, num túnel. Na WAN, nunca.

# O que o `commit check` confere

* Recusa sentenças `quality` sem `quality probe`.
* Recusa um túnel sem endereço para onde sondar (um /24 sem `destination`).
* Avisa quando uma sessão BGP pelo túnel não tem política de importação: é por ela que o rebaixamento chega às rotas.

# Próximo passo

[Qualidade do link: o que o rebaixamento faz no BGP](/s/wiki/doc/qualidade-do-link-o-que-o-rebaixamento-faz-no-bgp-o0OJ45zfRl)
