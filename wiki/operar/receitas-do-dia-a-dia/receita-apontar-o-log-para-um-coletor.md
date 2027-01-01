# Receita: apontar o log para um coletor

Esta receita manda os registros do CGNAT (quem usou qual IP público e porta) para um coletor. Prefira TCP: com UDP, a queda do coletor é silenciosa, e registros de guarda legal somem sem ninguém notar.

# Por TCP (recomendado)

```
configure
 nat
  cgnat
   logging tcp 198.51.100.10 port 4739
   exit
  exit
 commit
 exit
save
```

# Por UDP

São dois comandos, e o destino vem primeiro: sem ele, o `commit check` recusa.

```
configure
 nat
  cgnat
   logging udp 198.51.100.10 src 198.51.100.1
   logging enable
   exit
  exit
 commit
 exit
save
```

# Como saber se deu certo

```
show cgnat logging
```

O transporte TCP deve aparecer `connected`. O que cada linha da tela quer dizer está em [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC).

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq)
