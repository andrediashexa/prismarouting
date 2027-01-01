# Cuántas direcciones públicas

Esta página muestra cuántas direcciones públicas pide su número de suscriptores, en cada modo del CGNAT.

# En el modo determinístico

En el **modo determinístico** cada suscriptor tiene un bloque de puertos fijo, calculado por una fórmula. Todo suscriptor ocupa su bloque, esté en línea o no. La cuenta es directa:

```
direcciones públicas = suscriptores × block-size ÷ 64512
```

(64512 es el rango útil de puertos, de 1024 a 65535.)

| Suscriptores | Bloque | Direcciones | Prefijo |
|-------------:|-------:|------------:|---------|
| 50\.000      | 512    | \~397       | `/23`   |
| 100\.000     | 512    | \~794       | `/22`   |
| 200\.000     | 512    | \~1.588     | `/21`   |
| 200\.000     | 256    | \~794       | `/22`   |
| 200\.000     | 1024   | \~3.175     | `/20`   |

# En el modo dinámico

El **modo dinámico** asigna solo a quien está usando. Por eso admite sobresuscripción y la necesidad de direcciones baja bastante, a cambio de volver a generar log.

## Dimensione por el número que el equipo garantiza

Los **workers** son los núcleos que usa el dataplane para procesar paquetes. En un equipo con más de un worker, los bloques de un pool dinámico se **reparten entre los workers**:

* cada bloque pertenece a un solo worker;
* cada suscriptor sale por un solo worker.

Los dos repartos se calculan de formas diferentes, así que no siempre coinciden. Un suscriptor puede recibir "sin bloque libre" mientras sobran bloques en la porción de otro worker.

Por eso `show cgnat pool` muestra **dos** números en un pool dinámico:

```
capacity     768 subscribers (usable 768)
             384 whatever the addresses are: blocks are sharded 2 ways and a subscriber draws only from its own worker's slice
```

* El primero es el **techo**: lo que atiende el pool si los suscriptores se distribuyen perfectamente entre los workers.
* El segundo es el **piso garantizado**: lo que atiende el pool sin importar qué direcciones internas estén en línea.

**Dimensione por el segundo.** El primero depende de la suerte en el plan de direccionamiento, y la suerte no es un número de compra.

La segunda línea solo aparece cuando hay algo que perder. Un pool con bloques de sobra para toda dirección interna no pierde nada en el reparto, y en ese caso el equipo imprime solo el techo.

## Cuánto se pierde en la práctica

La distancia entre los dos números se achica rápido a medida que el pool crece en relación con el número de workers. Medido, con los suscriptores repartidos al azar por el rango interno:

| Bloques en el pool | Workers | Garantizado | Atendidos en la práctica | Pérdida |
|-------------------:|--------:|------------:|-------------------------:|--------:|
| 12                 | 2       | 6           | \~10,6                   | 11%     |
| 48                 | 4       | 12          | \~43,3                   | 10%     |
| 192                | 4       | 48          | \~183                    | 4,5%    |
| 768                | 8       | 96          | \~742                    | 3,4%    |
| 7\.936             | 8       | 992         | \~7.848                  | 1,1%    |

La pérdida **desaparece** cuando las direcciones internas se entregan en secuencia desde el inicio del rango. Es el caso de un pool DHCP que se llena de abajo hacia arriba. Un plan de direccionamiento contiguo no pierde nada; un plan con huecos pierde lo de la columna de la derecha.


:::warning
En modo dinámico, **un pool pequeño con muchos workers es el peor caso**. Un pool de 12 bloques con 8 workers garantiza un único suscriptor. Si el pool es pequeño por elección (y en el modo dinámico suele serlo, ya que existe justamente para ahorrar IPv4), prefiera menos workers o un pool más grande antes que descubrirlo con el cliente en la línea.

:::

# El tamaño del bloque


:::info
Un bloque menor ahorra direcciones y aprieta al suscriptor. 512 puertos atienden con holgura el uso residencial común. Por debajo de 256, las aplicaciones que abren muchas conexiones simultáneas (un navegador con muchas pestañas, un cliente de torrent) empiezan a chocar con el límite. Siga el uso con `show cgnat top` antes de reducir.

:::

# Próximo paso

[Volumen de log y la partición de registros](/s/wiki-es/doc/volumen-de-log-y-la-particion-de-registros-s3saOFtvya)
