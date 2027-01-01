# Reenvío de puertos (port forward)

Esta página muestra cómo abrir un puerto de entrada para un suscriptor (cámara, servidor pequeño, consola de juegos) sin venderle una dirección pública, y por qué el equipo rechaza algunos pedidos.


:::info
**En pocas palabras:** un **reenvío de puertos** (*forward*) une un puerto público a la dirección privada del suscriptor. Usted elige solo el **puerto**, y tiene que estar **dentro del bloque** del propio suscriptor. La dirección pública es siempre la suya. El cambio no tira a nadie.

:::

Un suscriptor detrás de CGNAT no es alcanzable desde afuera, y algunos necesitan serlo. La respuesta antigua del proveedor era "compre una dirección pública", una venta perdida justo cuando no hay direcciones, que es el motivo por el que el CGNAT está ahí.

# Cómo hacerlo


1. Averigüe el bloque del suscriptor. El puerto público sale de él:

   ```
   show cgnat subscriber 100.64.0.5
   ```
2. Elija un puerto **dentro** de ese bloque y configure el forward (aquí, puerto público TCP 6200 hacia el puerto 80 del suscriptor):

   ```
   configure
    nat
     cgnat
      pool residencial
       forward tcp 6200 to 100.64.0.5 80
       exit
      exit
     exit
    commit
    exit
   save
   ```
3. Revise la lista de forwards:

   ```
   show cgnat forward
   ```

Es un ajuste **aplicado sin reconstruir**: no tira la sesión de nadie.


:::info
El puerto público no es un número que usted inventa: es un número que usted saca del bloque del suscriptor.

:::

## En pools con filtrado y en NAT64

* **Pool con** `**filter address-dependent**`**:** el forward funciona igual. El puerto reenviado queda fuera de ese filtrado, porque quien llega por él nunca fue contactado antes por el suscriptor, y ese es el propósito del forward.
* [**Pool NAT64**](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) (está en `nat` > `nat64`): el forward es el mismo y nombra una dirección IPv6 del prefijo del suscriptor (`forward tcp 6200 to 2001:db8:1200:ab00::5 80`). Quien llega desde afuera por IPv4 alcanza ese host IPv6.

# La dirección pública no la elige usted

Usted indica el **puerto** público, nunca la **dirección**. La dirección es la del propio suscriptor, la que el mapeo ya le asigna. Son dos motivos, y los dos son propiedades que el resto del equipo ya garantiza:

* **Emparejamiento de dirección** (RFC 4787 REQ-2). Un suscriptor que recibe tráfico en una dirección y envía desde otra no está emparejado, y las aplicaciones que verifican de dónde vino la respuesta verían dos pares diferentes.
* **La aritmética inversa.** Es la que recupera al suscriptor a partir de (dirección pública, puerto) sin consultar una tabla. Un forward en otra dirección sería un mapeo que la fórmula no produce, y todo lector del trail calcularía la respuesta equivocada justamente para esos puertos.

Hasta dónde garantiza el equipo el emparejamiento: **siempre**, en un pool determinístico sin `reserve`, donde cada suscriptor tiene un solo bloque. En un pool dinámico, y en el bloque extra que sale de una `reserve`, cuando el suscriptor llena el bloque y recibe otro, el equipo **busca un bloque libre en su dirección pública** antes de tomar cualquiera. Es preferencia, no regla, porque rechazar la extensión le costaría tráfico al cliente. La línea `RFC 4787 REQ-2 paired:` de `show cgnat blocks` muestra la cuenta de su pool. El reenvío sigue rechazado en cualquier dirección que no sea la primera del suscriptor, que es el lado conservador de esto.

## El rechazo de un puerto fuera del bloque

Por eso el puerto público **tiene que caer dentro del bloque** que el pool asigna a ese suscriptor. Un forward fuera del bloque se rechaza, y el rechazo nombra al suscriptor cuyo bloque habría tomado:

```
public port 2048 belongs to 100.64.0.9's block, not to 100.64.0.5's.
100.64.0.5 holds 200.150.0.17:1536-2047
```

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [El mismo puerto en varias direcciones y cómo eliminarlo](/s/wiki-es/doc/el-mismo-puerto-en-varias-direcciones-y-como-eliminarlo-qPyOEdQPlI) | Cuántas veces se puede vender el mismo puerto, qué se rechaza y cómo borrar un forward |
| [Forward en pool dinámico: el bloque fijado](/s/wiki-es/doc/forward-en-pool-dinamico-el-bloque-fijado-JC2VDOwAE2) | Por qué el forward fija el bloque del suscriptor, los rechazos típicos y lo que va al log |

# Cómo saber si salió bien

```
show cgnat forward
show cgnat subscriber 100.64.0.5
```

Después, desde afuera, alcance la dirección pública del suscriptor en el puerto configurado.


:::success
El forward listado en el pool, el puerto dentro del bloque del suscriptor y la conexión entrando desde afuera: listo, sin gastar una dirección pública.

:::

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el campo `forward` y los demás aplicados sin reconstruir
* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — el bloque del que tiene que salir el puerto
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — la versión corta de esta tarea
