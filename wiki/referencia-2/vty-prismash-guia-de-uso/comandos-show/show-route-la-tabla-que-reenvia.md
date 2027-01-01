# show route: la tabla que reenvía

Esta página muestra cómo ver lo que el equipo realmente hace con un paquete. Úsela cuando la ruta parece correcta y el tráfico no pasa.


:::info
**En pocas palabras:** `show route` responde por la tabla del **dataplane** (la que reenvía). `show ip route` responde por la de **FRR** (el programa de enrutamiento). Cuando las dos pueden no coincidir, `show route verbose` compara las dos y señala la diferencia.

:::

# Ejemplo

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```

| Columna | Qué significa |
|---------|---------------|
| `Destination` | El destino (prefijo) |
| `Next hop` | A quién va el paquete; `-` en una red conectada |
| `Interface` | Por dónde sale el paquete |
| `Kind`  | El tipo de entrada, por ejemplo `forward` o `connected` |

La última línea cuenta las entradas que llevan tráfico.

# Los comandos

| Comando | Muestra |
|---------|---------|
| `show route` | La tabla de reenvío de VPP: lo que este equipo realmente hace con un paquete |
| `show route verbose` | La FIB de VPP y la RIB de FRR lado a lado, **marcando dónde no coinciden** |
| `show route <prefijo>` | Lo mismo, para un destino |

La **FIB** es la tabla que reenvía, en el dataplane. La **RIB** es la tabla que calculó el enrutamiento.


:::warning
`show ip route` responde por la tabla de **FRR**, no por la que reenvía. En un equipo que está descartando el tráfico, la ruta aparece presente y correcta ahí.

Cuando el tráfico no pasa y la ruta parece correcta, `show route verbose` es el comando: compara las dos tablas y dice qué prefijo está en una y no en la otra.

:::

# Ver también

* [show bgp, ospf e isis: la adyacencia y lo que llegó a reenviarse](/s/wiki-es/doc/show-bgp-ospf-e-isis-la-adyacencia-y-lo-que-llego-a-reenviarse-qxq0644ARW) — cuántos prefijos de cada protocolo llegaron al dataplane
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
