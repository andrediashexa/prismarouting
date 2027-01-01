# Cuánta máquina y cuántas IP necesito

La cuenta rápida para quien evalúa el producto o va a comprar la máquina: el mínimo de hardware, cuántas direcciones públicas exige su número de suscriptores y cuánto log genera eso. El detalle, con núcleos, memoria y buffers, está en [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).


:::info
**En pocas palabras:** 6 GB de RAM (8 GB recomendado), CPU con SSE4.2, una placa de red y 8 GB de raíz más el volumen de log. En el modo determinístico, las direcciones públicas salen de una cuenta simple y el log de asignación es cero.

:::

# La máquina

| Recurso | Mínimo | Por qué |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | Con menos, el equipo arranca y no reenvía: medido con 4 GB, el dataplane queda sin ninguna placa |
| CPU     | **SSE4.2** | El binario de VPP (el motor de reenvío) asume SSE4.2 y usa AVX cuando existe |
| Placas de red | **1**  | Una alcanza: el equipo entrega esa placa al dataplane llevándose la dirección de gestión con ella. Dos es el formato de un appliance en el rack |
| Disco   | **raíz de 8 GB, más el volumen de log** | El instalador nunca deja la raíz con menos de 8 GB. El volumen de log tiene 30 GB por defecto y puede ser menor |


:::warning
**Por debajo de 6 GB el equipo no reenvía.** En una VM de 4 GB arranca en el perfil conservador, sin hugepages (páginas grandes de memoria que usa el dataplane para encontrar cada paquete más rápido), y el dataplane no recibe ninguna placa.

:::

# Cuántas direcciones públicas

Primero elija el modo del CGNAT:

* **¿Tiene dirección pública para todos los suscriptores al mismo tiempo?** Use `mode deterministic`. Cada suscriptor recibe siempre el mismo bloque de puertos, calculado por una cuenta. No hay log de asignación: la prueba de quién usaba cada puerto es la propia configuración.
* **¿No tiene?** Use `mode bpa` (asignación de bloques de puertos, dinámica). Permite sobresuscripción, pero genera un registro IPFIX (el formato estándar de log de flujos) por bloque.

## En el modo determinístico

Cada suscriptor ocupa su bloque, esté en línea o no. La cuenta es directa:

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

## En el modo dinámico

El **modo dinámico** asigna solo a quien está usando. Por eso admite sobresuscripción y la necesidad de direcciones baja bastante, a cambio de volver a generar log. En este modo, dimensione por el número que el equipo garantiza, y no por el techo. [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) explica la diferencia.

# Cuánto log

Las premisas, para orden de magnitud y no para precisión: 200 mil suscriptores, modo dinámico, un bloque renegociado \~5 veces por día por suscriptor activo, \~40 bytes por registro con el encuadre IPFIX.

| Escenario | Registros/día | Volumen bruto/día | Un año |
|-----------|--------------:|------------------:|-------:|
| BPA (asignación + liberación) | \~2 millones  | \~80 MB           | decenas de GB |
| NAT por flujo (referencia) | \~40 millones | \~1,6 GB          | decenas de TB |
| Determinístico | 0             | 0                 | 0      |

Guardar un año de registros pasa de decenas de terabytes a decenas de gigabytes, o a nada. Esto pesa en el disco del **colector** (el servidor que recibe y guarda los logs), no en el de este equipo.

# Cómo saber si salió bien

Después de instalar, el autotest de arranque (self-test) muestra la RAM, el conjunto de instrucciones, VPP, el estado del ajuste, FRR y los pools configurados. Si dice listo, sin aviso de instrucción ausente y sin contador de reinicios subiendo, la máquina está dimensionada para lo que usted le pidió.

# Ver también

* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): núcleos, memoria, buffers y el detalle de cada cuenta
* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ): de la ISO al prompt
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): dónde se eligen `block-size` y el modo
