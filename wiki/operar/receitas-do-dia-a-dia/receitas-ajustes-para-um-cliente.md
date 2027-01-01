# Receitas: ajustes para um cliente

Quatro ajustes comuns a pedido de um cliente: abrir uma porta de entrada, desligar um ALG, deixar um destino sem tradução e destravar conexões que param sem erro. Todos são **aplicados no lugar**: não derrubam sessão de ninguém.

# Abrir uma porta de entrada para um cliente

Para câmera, servidor de jogo, VPN. A porta pública fica fixada no socket do cliente.

```
configure
 nat
  cgnat
   pool residencial
    forward tcp 8080 to 100.64.3.19 80
    exit
   exit
  exit
 commit
 exit
save
```

Confirme:

```
show cgnat forward
```


:::info
**O endereço público é o do próprio assinante**, não um IP avulso do pool. O cliente chega pelo IP que já é dele no mapeamento.

:::

# Desligar ou religar um ALG

Um **ALG** é um ajudante que entende protocolos que carregam endereços dentro da mensagem e os traduz também. FTP, RTSP, PPTP, SIP sobre UDP e a passagem de IPsec (ESP) vêm **ligados** em todo pool.

No dia a dia, o que se faz é desligar um que atrapalha um cliente específico (em geral o SIP, quando o provedor de VoIP pede), ou religar um que alguém desligou.

```
configure
 nat
  cgnat
   pool residencial
    alg sip off
    exit
   exit
  exit
 commit
```

* `alg sip on` religa.
* `no alg sip` apaga a escolha e volta ao padrão, que é ligado.

Confira o que o dataplane está aplicando, pool a pool:

```
show cgnat alg
```

# Deixar um destino sem tradução

Para um servidor que precisa enxergar o IP real do assinante: um portal interno, um sistema de gestão.

```
configure
 nat
  cgnat
   pool residencial
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 commit
```

Tráfego em bypass sai **sem tradução e sem alocar bloco**.

# Conexões que travam sem erro

Sintoma clássico: a conexão abre, a transferência começa e para. Quase sempre é **MSS** (o tamanho máximo de dado que o TCP põe em cada pacote).

```
configure
 nat
  cgnat
   pool residencial
    tcp-mss auto
    exit
   exit
  exit
 commit
```

`auto` deriva o valor das MTUs das interfaces de CGNAT.

# Ver também

* [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3)
* [Protocolos e ALGs](/s/wiki/doc/protocolos-e-algs-vZjaCcHaN7)
