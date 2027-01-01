# Memória para a tabela BGP completa

Esta página é para quem vai receber a tabela BGP completa de um ou mais trânsitos. Nesse caso 6 GB não bastam: o roteamento sozinho passa a ocupar mais de um gigabyte.


:::info
**Em poucas palavras:** uma tabela IPv4 cheia ocupa cerca de 1,4 GB. Use 16 GB de RAM com um trânsito cheio, e 32 GB com dois trânsitos mais IPv6.

:::

# Quanto o roteamento ocupa

6 GB é o piso de uma caixa que **não** carrega tabela cheia. Recebendo uma tabela IPv4 completa de um trânsito, o roteamento sozinho passa a ocupar cerca de **1,4 GB** de RAM.

Medido com uma sessão e um milhão de prefixos: o `bgpd` ficou com \~840 MB e o `zebra` com \~550 MB, contra 37 MB somados numa caixa que só recebe rota padrão. Cada trânsito adicional com tabela cheia soma de novo, e IPv6 soma por cima.

| Cenário de peering | RAM só para o roteamento | Piso recomendado da máquina |
|--------------------|-------------------------:|----------------------------:|
| Só rota padrão     | \~40 MB                  | 6 GB                        |
| Uma tabela IPv4 cheia | \~1,4 GB                 | 16 GB                       |
| Dois trânsitos com tabela cheia, mais IPv6 | mais que isso            | 32 GB                       |

# Por que 8 GB é apertado

O dataplane reserva a maior parte da RAM em hugepages (páginas grandes de memória só dele). Sem ajuste, ele deixa `máx(2, RAM/4)` GB para todo o resto. `system memory control-plane <GB>` muda esse número (ver [Núcleos e memória: o que o dataplane usa](/s/wiki/doc/nucleos-e-memoria-o-que-o-dataplane-usa-qUuifj8ydO), seção *Memória por papel*).

Numa caixa de 6 GB isso são 2 GB, e uma tabela cheia sozinha já ocupa quase tudo. Por isso 8 GB já é apertado e 16 GB é o número sensato.


:::info
**Não existe limite de memória configurado para o roteamento, e isso é deliberado.** Um limite apertado não deixa o BGP mais lento: ele mata o `bgpd` no meio da convergência, o serviço reinicia cinco segundos depois, converge de novo e morre de novo.

Quem protege a caixa é o outro lado. O dataplane está fora da escolha do OOM killer (o mecanismo do kernel que mata um processo quando falta memória). Faltando memória, o kernel escolhe o próprio processo de roteamento que cresceu, e a caixa continua encaminhando com o que já aprendeu. O self-test de boot diz na tela se essa proteção está valendo.

:::

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ)
* Volte para [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s)
