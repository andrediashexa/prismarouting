# capture: los paquetes de un suscriptor

Esta página muestra cómo capturar los paquetes de un suscriptor durante algunos segundos o minutos y leer el resumen. Úsela para ver qué hace realmente el tráfico del cliente, por ejemplo si el puerto de un juego es uno que el CGNAT puede mantener.


:::info
**En pocas palabras:** `capture <dirección-interna>` guarda los encabezados de los paquetes de un suscriptor, de los dos lados del CGNAT, y al final imprime una línea por puerto con una **lectura** (`both-ways`, `inbound-first`, `receive-only` o `send-only`). Solo los administradores pueden usarlo, y solo una captura a la vez.

:::

# La sintaxis

```
capture <A.B.C.D> [packets <n>] [seconds <n>] [port <n>] [proto udp|tcp|icmp] [snaplen <n>] [file <caminho>]
```

| Opción | Qué hace |
|--------|----------|
| `<A.B.C.D>` | La dirección **interna** del suscriptor: un host, nunca una red |
| `packets <n>` | Se detiene en ese número de paquetes (200.000 como máximo) |
| `seconds <n>` | Se detiene después de esos segundos (120 como máximo) |
| `port <n>` | Solo ese puerto |
| `proto udp\|tcp\|icmp` | Solo ese protocolo |
| `snaplen <n>` | Cuántos bytes guardar de cada paquete (hasta 256; sin él, 96) |
| `file <ruta>` | Graba el pcap, para `tcpdump -r` o Wireshark (modo 600) |

También está en la API (`StartCapture`, `GetCapture`, `StreamCapture`, `AnalyzeCapture`), para prisma-web.

# Ejemplo

```
prisma> capture 100.64.0.5 seconds 30
capture 1: running
  subscriber  100.64.0.5
  packets     0 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana
  capturing; Ctrl-C ends it early
capture 1: ended (its bounds were reached)
  subscriber  100.64.0.5
  packets     9 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana

  port         out     in  remotes  remote ports     reading
  udp/3074       6      3        1  30000            both-ways

  both-ways: it sends from the port and receives on it; inbound-first:
  the remote reached it before it sent; receive-only / send-only: one way.
```

# Cómo leerlo

El bloque de arriba muestra la captura en curso y después terminada: el suscriptor, cuántos paquetes se guardaron (y cuántos se perdieron con el anillo lleno), cuántos bytes de cada uno, y quién la pidió.

La tabla de abajo tiene una línea por puerto:

| Columna | Qué significa |
|---------|---------------|
| `port`  | El protocolo y el puerto del suscriptor |
| `out`, `in` | Paquetes de salida y de entrada |
| `remotes` | Cuántos remotos |
| `remote ports` | Sus puertos   |
| `reading` | La lectura del puerto (abajo) |

| Lectura | Quiere decir |
|---------|--------------|
| `both-ways` | El suscriptor envía desde el puerto y recibe en él |
| `inbound-first` | El remoto llegó al puerto antes de que el cliente enviara por él |
| `receive-only`, `send-only` | Solo en un sentido |

**Los dos lados del CGNAT.** Cada paquete se guarda de **los dos** lados: la subida antes de que el CGNAT cambie la dirección, la descarga después. Así lo que usted lee es lo que ve la propia máquina del cliente.

La captura termina en el número de paquetes, en los segundos o con Ctrl-C.

# Lo que no hace, a propósito

* Guarda **los encabezados y los primeros 96 bytes** de cada paquete (hasta 256 con `snaplen`), nunca el resto del contenido.
* Es solo para **administradores**. Cada inicio, parada y eliminación queda en el log del equipo, con quién lo pidió.
* **Una captura a la vez.**
* Se rechaza, o se detiene, si el worker más ocupado pasa del 70%.
* El plano de datos la termina en el plazo aunque el plano de control haya muerto.
* Captura solo IPv4 (el IPv6 se reenvía, no se traduce).
* Pedirla por dirección pública y puerto, o por el nombre del cliente, no está disponible.

# Ver también

* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — la guía de estas páginas
