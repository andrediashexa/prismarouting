# Recetas: ajustes para un cliente

Cuatro ajustes comunes a pedido de un cliente: abrir un puerto de entrada, desactivar un ALG, dejar un destino sin traducción y destrabar conexiones que se detienen sin error. Todos se **aplican en el lugar**: no tiran la sesión de nadie.

# Abrir un puerto de entrada para un cliente

Para cámara, servidor de juegos, VPN. El puerto público queda fijado en el socket del cliente.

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
**La dirección pública es la del propio suscriptor**, no una IP suelta del pool. El cliente llega por la IP que ya es suya en el mapeo.

:::

# Desactivar o reactivar un ALG

Un **ALG** es un ayudante que entiende protocolos que llevan direcciones dentro del mensaje y también las traduce. FTP, RTSP, PPTP, SIP sobre UDP y el paso de IPsec (ESP) vienen **activados** en todo pool.

En el día a día, lo que se hace es desactivar uno que molesta a un cliente específico (en general el SIP, cuando lo pide el proveedor de VoIP), o reactivar uno que alguien desactivó.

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

* `alg sip on` lo reactiva.
* `no alg sip` borra la elección y vuelve al valor por defecto, que es activado.

Verifique lo que el dataplane está aplicando, pool por pool:

```
show cgnat alg
```

# Dejar un destino sin traducción

Para un servidor que necesita ver la IP real del suscriptor: un portal interno, un sistema de gestión.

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

El tráfico en bypass sale **sin traducción y sin asignar bloque**.

# Conexiones que se traban sin error

Síntoma clásico: la conexión se abre, la transferencia empieza y se detiene. Casi siempre es el **MSS** (el tamaño máximo de datos que el TCP pone en cada paquete).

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

`auto` deriva el valor de las MTU de las interfaces de CGNAT.

# Ver también

* [Reenvío de puertos](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq)
* [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu)
