# El mismo puerto en varias direcciones y cómo eliminarlo

Esta página explica cuántas veces se puede reenviar el mismo puerto público en un pool, qué pedidos se rechazan y cómo eliminar un forward sin afectar al cliente equivocado.


:::info
**En pocas palabras:** el mismo puerto se puede vender **una vez en cada dirección pública** del pool. El mismo puerto en la misma dirección, dos veces, se rechaza. Para eliminarlo, nombre al suscriptor cuando el puerto exista en más de una dirección.

:::

# El mismo puerto sirve a un suscriptor por dirección pública

El pool tiene tantas direcciones públicas como usted le dio, y entrega **el mismo rango de puertos a un suscriptor de cada dirección**. Entonces `203.0.113.16:1100` y `203.0.113.17:1100` no son lo mismo: son dos "enchufes", en dos direcciones, que el pool ya entregó a dos clientes diferentes.

Por eso el puerto 1100 se puede vender una vez **en cada dirección pública** del pool:

```
203.0.113.16:1100 -> 10.0.0.4:8080
203.0.113.17:1100 -> 10.0.0.5:80
```

En un pool con cuatro direcciones públicas, esa es la diferencia entre venderle ese puerto a un cliente y vendérselo a cuatro. Usted no elige en qué dirección cae el forward: cae en la dirección del propio suscriptor, como siempre.

# Lo que se rechaza

| Pedido | Por qué se rechaza |
|--------|--------------------|
| El mismo puerto, en la misma dirección pública, apuntando a dos lugares | es el mismo enchufe dos veces; el rechazo nombra a quien ya lo tiene |
| Dos forwards diferentes apuntando al mismo puerto del mismo suscriptor | un cliente que responde en dos puertos públicos deja de estar emparejado |

Ejemplo del primer rechazo:

```
public port 1600 on 200.150.0.17 is already forwarded to 100.64.0.5:80
```

# Cómo eliminarlo


1. Borre el forward nombrando al suscriptor:

   ```
   configure
    nat
     cgnat
      pool residencial
       no forward tcp 6200 to 100.64.0.5 80
       exit
      exit
     exit
    commit
    exit
   save
   ```
2. Confirme que desapareció con `show cgnat forward`.

`no forward tcp 6200` solo también sirve, mientras ese puerto esté reenviado en **una sola** dirección pública. Si está en más de una, el equipo lo rechaza y nombra a los suscriptores involucrados, en vez de eliminar el primero que encuentre. Eliminar el forward de un cliente que usted no nombró es el tipo de cosa que uno descubre por teléfono:

```
error: forward tcp 6200 is configured for more than one subscriber
    on different public addresses: 100.64.0.5, 100.64.0.6
    name the subscriber: no forward tcp 6200 to <private-ip> <private-port>
```

Las direcciones de la segunda línea son los **suscriptores**, las direcciones privadas que usted nombraría en el comando, y no las públicas donde cayó el reenvío. Son las que pide la tercera línea.

El rechazo viene en tres líneas, dentro del ancho de la consola, para que el comando que hay que escribir (al final) no se pierda en un salto de línea del terminal.

# Cómo saber si salió bien

`show cgnat forward` ya no lista el forward eliminado, y los forwards de los demás suscriptores siguen ahí.

# Ver también

* [Reenvío de puertos (port forward)](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) — la visión general
* [Forward en pool dinámico: el bloque fijado](/s/wiki-es/doc/forward-en-pool-dinamico-el-bloque-fijado-JC2VDOwAE2)
