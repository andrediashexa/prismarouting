# Dónde caen los bloques extra

Esta página explica en qué dirección pública y en qué rango de puertos cae el bloque extra de un suscriptor, y cómo ajustarlo con `block-stride`.


:::info
**En pocas palabras:** siempre que se pueda, el bloque extra cae en la **misma dirección pública** del suscriptor. Dentro de esa dirección, `block-stride` decide si los bloques quedan pegados o separados.

:::

# La misma dirección pública, siempre que se pueda

El bloque extra cae, siempre que es posible, **en la misma dirección pública** del suscriptor. Este es el **emparejamiento de dirección** que describe la RFC 4787 REQ-2 y que la RFC 6888 REQ-2 exige como comportamiento predeterminado de un CGNAT.

Por qué importa: un cliente que sale por dos direcciones al mismo tiempo aparece como dos computadoras para quien está del otro lado. Es lo que hace que una llamada SIP conecte y quede sin audio: el medio se anuncia en una dirección y la señalización vino de otra.

Es **preferencia, no regla**. Si no hay bloque libre en esa dirección, el equipo entrega otro cualquiera en vez de dejar al cliente sin tráfico. Cuánto de eso se cumplió en su pool está en `show cgnat blocks`:

```
  RFC 4787 REQ-2 paired: 412 of 419 extension(s) on the holder's own address
```

# La distancia entre los bloques: `block-stride`

`block-stride` decide la distancia entre los bloques de un mismo suscriptor **dentro** de esa dirección:

```
configure
 nat
  cgnat
   pool residencial
    block-stride 1
    exit
   exit
  exit
 commit
```

| Valor | Qué pasa | Por qué elegirlo |
|-------|----------|------------------|
| `0` (predeterminado) | el bloque libre más cercano en la dirección del suscriptor | funciona bien sin pensar en ello |
| `1`   | pegados: el segundo bloque empieza donde termina el primero | el suscriptor queda con un intervalo continuo, bueno para responder oficios e investigaciones |
| `n`   | `n × block-size` puertos de distancia, en la misma dirección pública | dispersa al suscriptor, para que observar un intervalo desde afuera diga poco sobre un cliente |

Reglas:

* vale solo en pool **dinámico** y se rechaza en uno determinístico. Ahí la extensión sale de la reserva, que tiene su propia regla de posición, y la distancia nunca se leería;
* cambiar la distancia se aplica **sin reconstruir**: nadie cae y ningún bloque ya entregado se mueve. Vale del próximo bloque en adelante;
* nunca cuesta tráfico: si el bloque indicado ya está con otro suscriptor, el equipo entrega otro cualquiera.

# Cómo saber si salió bien

`show cgnat blocks` cuenta los dos casos:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Solo ceros en la primera columna quiere decir que la distancia elegida no cabe en este equipo. El equipo avisa en el momento en que se crea el pool y dice qué distancia sirve.

# Próximo paso

[Límites por suscriptor](/s/wiki-es/doc/limites-por-suscriptor-z1s3T1NARV)
