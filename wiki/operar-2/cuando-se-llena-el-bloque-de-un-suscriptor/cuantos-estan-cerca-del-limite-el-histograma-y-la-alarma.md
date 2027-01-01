# Cuántos están cerca del límite: el histograma y la alarma

`show cgnat top` responde **quién** está cerca del límite. Esta página muestra cómo saber **cuántos** lo están, y cómo activar una alarma que avisa sola antes de que el cliente pierda tráfico.


:::info
**En pocas palabras:** `show cgnat pool` muestra cuántos suscriptores hay en cada rango de uso de su propio bloque. `utilisation-alarm <umbral>` escribe una línea en el log cuando un suscriptor cruza el umbral, una vez por cruce.

:::

# El histograma: la forma del uso

La pregunta "¿cuántos?" decide si usted tiene un cliente infectado o un pool mal dimensionado.

```
show cgnat pool
```

Junto con la capacidad del pool, imprime la distribución de cuánto está usando cada suscriptor de su propio bloque:

```
utilisation  2 subscriber(s) holding a block
   75-89%  1
      100%  1
alarm at     75% of a subscriber's block
```

La **forma** importa más que el promedio. Con 200 mil suscriptores, un pool puede parecer medio vacío mientras mil clientes están pegados al límite. El promedio no muestra eso. Lo que resuelve es ver cuántos están cerca del final del bloque, y si ese número está creciendo.


:::info
El histograma se calcula en el momento en que usted ejecuta el comando, recorriendo los mapas de puertos que el asignador ya mantiene. No se cuenta nada por paquete y no se toca la tabla de sesiones: ejecutar esto en un equipo cargado no cuesta tráfico.

:::

# La alarma: aviso antes del agotamiento

La alarma viene **desactivada**. Para activarla, por pool:


1. Defina el umbral (de 1 a 100, en % del bloque del suscriptor):

   ```
   configure
    nat
     cgnat
      pool residencial
       utilisation-alarm 75
       exit
      exit
     exit
    commit
   ```
2. Listo: es un ajuste **aplicado sin reconstruir**. Activarlo, cambiarlo o desactivarlo no tira a nadie. Para desactivarlo, use `no utilisation-alarm`.

Cuando un suscriptor cruza el umbral, sale **una** línea en el log del dataplane (el plano que reenvía los paquetes), con nivel de advertencia. Dice quién es, cuánto está usando y qué anticipa:

```
subscriber 5 of pool residencial is 75% through its 512 ports on 200.150.10.7:
past the 75% alarm. RFC 8158 natEvent 12 would only report this once the
customer had already started losing traffic.
```

La última frase es la razón por la que existe la alarma. El `natEvent 12` reporta el agotamiento, es decir, el instante en que el cliente **empezó a perder tráfico**, cuando la llamada a soporte ya está en la cola. La alarma reporta el camino hasta ahí.

## Una vez por cruce

La alarma habla **una vez por cruce**, no una vez por asignación. Después de la línea, el suscriptor puede seguir llenándose y no se dice nada más.


:::info
Esto es diseño, no ahorro. Una línea por asignación por encima del umbral generaría un log que nadie puede guardar, y quien dispara la alarma es justamente quien asigna más rápido. **Diez puntos de histéresis** limpian la marca: la marca solo se limpia cuando el uso baja 10 puntos por debajo del umbral. Así, un suscriptor detenido exactamente sobre el umbral no genera una línea cada vez que un puerto se libera y se vuelve a tomar.

:::

La alarma se evalúa **solo donde se toma un puerto**, porque solo ahí sube el uso. Consecuencia práctica: un suscriptor que vació su bloque y nunca más asignó nada mantiene la marca levantada. No es una respuesta equivocada, es un estado detenido: la alarma habla de un suscriptor que **se está llenando**, y quien dejó de pedir puertos no se está llenando.

# Cómo saber si salió bien

Ejecute `show cgnat pool`. La última línea del histograma debe mostrar el umbral que usted configuró, por ejemplo `alarm at     75% of a subscriber's block`.

# Ver también

* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — la visión general y el diagnóstico de un suscriptor
* [Bloques extendidos y la reserva](/s/wiki-es/doc/bloques-extendidos-y-la-reserva-sxM8TBaNfe)
