# NAT64: límites

Esta página lista lo que un pool NAT64 no acepta, y por qué. El `commit check` rechaza por su nombre lo que un pool NAT64 no acepta.

# Lo que se rechaza

| Qué | Por qué |
|-----|---------|
| `bypass` se rechaza, para siempre | un paquete IPv6 hacia el prefijo NAT64 solo llega al IPv4 traducido; no existe un camino sin traducción que un bypass pueda nombrar |
| Todo ALG excepto FTP se rechaza, para siempre | RTSP y SIP llevan direcciones en el cuerpo, que ninguna RFC traduce entre IPv6 e IPv4. PPTP usa GRE e IPsec usa ESP, que el NAT64 stateful no transporta. IPsec pasa como NAT-T en UDP 4500, sin ALG |
| `prefix-list-inside` y `prefix-list-outside` se rechazan | son conjuntos IPv4; los lados de un pool NAT64 son sus prefijos |
| Un lado de adentro con IPv4 e IPv6 juntos se rechaza | un pool NAT44 y un pool NAT64 son dos pools |
| `prefix-outside` IPv6 se rechaza | el lado de afuera es siempre IPv4 |
| Una dirección pública pertenece a un solo pool | NAT44 o NAT64, nunca los dos |

Un **ALG** es un ayudante que lee el contenido de los protocolos que llevan direcciones dentro del mensaje, para traducirlas también.

# Cómo se comporta el tráfico

| Qué | Por qué |
|-----|---------|
| Una sesión NAT64 cuesta cerca de un tercio más de memoria que una IPv4 | la clave interna lleva la dirección IPv6 entera |
| Un paquete no solicitado en el puerto público se descarta y se cuenta como `no session`, sin respuesta | como en un pool IPv4 |
| Un datagrama IPv4 fragmentable que pasaría de 1280 bytes en IPv6 se corta en 1280 | no se sabe si el camino hasta el suscriptor admite más que eso |

La traducción sigue la RFC 7915:

* TCP y UDP (un UDP IPv4 con checksum cero recibe un checksum, porque IPv6 no acepta cero);
* ICMP echo en los dos sentidos;
* errores ICMP, con el paquete citado también traducido;
* fragmentos en los dos sentidos.

# Ver también

* [NAT64: los campos del pool](/s/wiki-es/doc/nat64-los-campos-del-pool-cjAskjIi92)
* [Protocolos y ALGs](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu)
