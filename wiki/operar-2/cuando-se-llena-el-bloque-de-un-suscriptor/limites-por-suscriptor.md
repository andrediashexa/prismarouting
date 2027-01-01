# Límites por suscriptor

Esta página muestra cómo limitar cuántas sesiones mantiene un suscriptor y cuántas abre por segundo, para que un host infectado no agote su propio bloque ni el pool.


:::info
**En pocas palabras:** `max-sessions` limita las sesiones simultáneas y `max-session-rate` limita las sesiones nuevas por segundo. **Cero significa ilimitado.** Los dos se aplican sin tirar a nadie y nunca cierran sesiones que ya existen.

:::

# Configurar los límites

Los dos límites son por pool. Cero significa ilimitado, para que una configuración escrita antes de que existieran estos límites no empiece a rechazar, en una versión nueva, nada que funcionaba ayer.

```
configure
 nat
  cgnat
   pool residencial
    max-sessions 512
    max-session-rate 50
    exit
   exit
  exit
 commit
```

| Límite | Qué cuenta | Qué impide |
|--------|------------|------------|
| `max-sessions` | sesiones simultáneas de un suscriptor | un suscriptor que mantiene más mapeos de los que se le vendieron |
| `max-session-rate` | sesiones nuevas por segundo | un barrido, que queda por debajo de cualquier tope de simultáneas mientras consume el bloque a la velocidad a la que los temporizadores liberan |

* Los dos se aplican **sin reconstruir**, sin tirar a nadie.
* `no max-sessions` o `no max-session-rate` vuelve a ilimitado.
* La prueba ocurre **antes** de sacar un puerto del bloque: un paquete rechazado por límite no consume ningún puerto.

## La tasa es un balde de fichas

La tasa es un **balde de fichas** (*token bucket*), no una ventana de un segundo. Piense en un balde que recibe fichas al ritmo configurado y guarda como máximo el valor de un segundo: cada sesión nueva gasta una ficha.

Una ventana de un segundo dejaría que un escáner gaste el presupuesto de dos ventanas justo en el cambio de segundo, que es exactamente la ráfaga que el límite existe para impedir. Con el balde, la ráfaga permitida es un número que usted eligió, y no un efecto de cuándo cambió el reloj.

# Lo que los límites no rechazan

* **Mapeos abiertos por un ALG.** Un **ALG** es la parte del equipo que entiende protocolos que anuncian puertos dentro de los datos (datos de FTP, puerto de medios anunciado, llamada PPTP). Un mapeo abierto por un ALG en nombre de una conexión de control nunca es rechazado por ninguno de los dos límites: un puerto anunciado que no funciona es justamente la falla que el ALG existe para evitar. Esos mapeos igual **cuentan** para el total simultáneo, porque ocupan puerto como cualquier otro.
* **Sesiones que ya existen.** Un límite nunca cierra una sesión abierta. Limita lo que se puede crear; tirar mapeos anteriores haría que configurar un límite fuera una caída por sí misma.

Para cerrar las sesiones de un suscriptor sin tocar la configuración:

```
clear cgnat subscriber <ip>
```

# Cómo saber si salió bien

```
show cgnat subscriber <ip del suscriptor>
```

Los contadores `session cap` y `rate cap` de la línea de rechazos muestran cuándo actuó cada límite. Un `rate cap` que sube solo suele ser una infección.

# Ver también

* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — la visión general y la tabla de los contadores
* [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu)
