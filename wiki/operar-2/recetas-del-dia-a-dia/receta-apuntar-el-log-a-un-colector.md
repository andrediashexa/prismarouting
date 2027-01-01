# Receta: apuntar el log a un colector

Esta receta envía los registros del CGNAT (quién usó qué IP pública y puerto) a un colector. Prefiera TCP: con UDP, la caída del colector es silenciosa, y los registros de retención legal desaparecen sin que nadie lo note.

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

Son dos comandos, y el destino va primero: sin él, el `commit check` rechaza.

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

# Cómo saber si salió bien

```
show cgnat logging
```

El transporte TCP debe aparecer `connected`. Lo que quiere decir cada línea de la pantalla está en [Adónde van los registros: colector, transporte y retención](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V).

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy)
