# show traffic by-set: el tráfico por contenido

Esta página muestra cómo ver cuánto del tráfico es de cada contenido (YouTube, Netflix y otros). Úsela para planificar caché, peering o tránsito.


:::info
**En pocas palabras:** el cliente de la API define los conjuntos de prefijos (`SetPrefixSets`). El equipo suma los bytes de descarga y de subida de cada conjunto, en las interfaces del CGNAT, antes de la traducción. Lo que no está en ningún conjunto aparece como `other`, y las partes suman 100%.

:::

# Ejemplo

```
prisma> show traffic by-set
traffic by set (CGNAT interfaces, counted before translation)
  set                      prefixes        down   share          up   share
  YouTube                      3200      3.0 TB   71.4%      1.0 GB    8.7%
  Netflix                      2100      1.0 TB   23.8%    500.0 MB    4.3%
  other                                200.0 GB    4.8%     10.0 GB   87.0%
  down = the packet's source is in the set, up = its destination is;
  bytes from the IP header on, since the sets were loaded
```

# Cómo leerlo

| Columna | Qué significa |
|---------|---------------|
| `set`   | El nombre del conjunto; `other` es lo que no está en ninguno |
| `prefixes` | Cuántos prefijos tiene el conjunto |
| `down`  | Bytes de descarga: el **origen** del paquete está en el conjunto |
| `up`    | Bytes de subida: el **destino** del paquete está en el conjunto |
| `share` | La parte de ese conjunto en el total de cada sentido |

Los bytes cuentan a partir del encabezado IP, desde que se cargaron los conjuntos.

# Cómo cuenta el equipo

* Cada conjunto tiene un nombre y sus prefijos IPv4 e IPv6.
* Para cada paquete que pasa por las interfaces donde corre el CGNAT, el equipo ve en qué conjunto está la dirección **del otro lado**: el origen para lo que llega (descarga), el destino para lo que sale (subida). Después suma los bytes.
* La cuenta ocurre antes de que el CGNAT cambie una dirección.
* Cuando dos conjuntos se superponen, vale el prefijo más largo.

# Lo que se guarda

* El equipo **guarda el último envío aceptado** y lo vuelve a cargar solo después de un restart del dataplane o de un reboot, y registra un evento (`prefix sets restored ...`).
* Un `SetPrefixSets` vacío apaga el conteo y borra lo que se guardó.
* Los contadores solo crecen desde que se cargaron los conjuntos. Las tasas y las ventanas (1 h, 24 h, 7 días) son cosa de quien lee.
* El equipo **no** guarda nada por suscriptor, ni registros de flujo.
* Los conjuntos quedan en la memoria del dataplane: un reinicio del dataplane los pierde, y quien los envió tiene que volver a enviarlos.
* Sin conjuntos cargados, el equipo dice `no prefix sets loaded`, y ningún paquete pasa por ese trabajo.

# Ver también

* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — la guía de estas páginas
