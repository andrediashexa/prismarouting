# Receta: probar si el equipo alcanza un destino

Esta receta prueba, sin salir de la VTY, si el equipo llega a un destino. Cualquier cuenta puede ejecutarla, incluso la de solo lectura, porque no cambia nada.

# Los comandos

```
ping 198.51.100.1
ping 198.51.100.1 count 20 source 203.0.113.1
traceroute 198.51.100.1
mtr 198.51.100.1 count 10
```

| Opción | Qué hace |
|--------|----------|
| `count` | en el `ping`, cuántos paquetes envía (5 por defecto, hasta 100); en el `traceroute`, cuántos saltos recorre como máximo; en el `mtr`, cuántos ciclos hace |
| `source` | la dirección de origen. Siempre una dirección, nunca un nombre |

# Lo que hay que saber

* Las direcciones salen sin resolución inversa, para no depender de un DNS que puede ser justamente lo que está roto.
* El `mtr` sale como informe, legible en una consola serial.
* Todos se detienen solos: por el `count`, o en 300 segundos en el peor caso. Ctrl-C devuelve el prompt antes.


:::info
**La prueba mide el equipo, no al suscriptor.** Sale por la pila de red del Linux del equipo, es decir, por las rutas del enrutamiento. Responde *"¿el equipo llega ahí?"*, y no *"¿el suscriptor llega ahí?"*.

:::

# Ver también

* [Receta: un suscriptor está sin internet](/s/wiki-es/doc/receta-un-suscriptor-esta-sin-internet-HuBEUysNuM)
