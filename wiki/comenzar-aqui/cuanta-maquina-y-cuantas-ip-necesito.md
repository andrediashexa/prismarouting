# Cuánta máquina y cuántas IP necesito

La cuenta rápida para quien evalúa el producto o va a comprar la máquina: el mínimo de hardware, cuántas direcciones públicas exige su número de suscriptores y cuánto log genera. El detalle, con núcleos, memoria y buffers, está en [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).

## La máquina

| Recurso | Mínimo | Por qué |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | con menos, el equipo arranca y no reenvía: medido con 4 GB, el dataplane queda sin ninguna placa |
| CPU     | **SSE4.2** | el binario de VPP asume SSE4.2 y usa AVX cuando existe |
| Placas de red | **1**  | una basta, y el equipo entrega esa misma placa al dataplane llevándose consigo la dirección de gestión; dos es el formato de un appliance en el rack |
| Disco   | **raíz de 8 GB, más el volumen de log** | el instalador nunca deja la raíz con menos de 8 GB; el volumen de log tiene 30 GB por defecto y puede ser menor |


:::warning
**Por debajo de 6 GB el equipo no reenvía.** En una VM de 4 GB arranca en el perfil conservador, sin hugepages, y el dataplane no recibe ninguna placa.

:::

## Cuántas direcciones públicas

En el **modo determinístico** cada suscriptor ocupa su bloque esté en línea o no. La cuenta es directa:

```
endereços públicos = assinantes × block-size ÷ 64512
```

(64512 es el rango útil de puertos, de 1024 a 65535.)

| Suscriptores | Bloque | Direcciones | Prefijo |
|-------------:|-------:|------------:|---------|
| 50\.000      | 512    | \~397       | `/23`   |
| 100\.000     | 512    | \~794       | `/22`   |
| 200\.000     | 512    | \~1.588     | `/21`   |
| 200\.000     | 256    | \~794       | `/22`   |
| 200\.000     | 1024   | \~3.175     | `/20`   |

El **modo dinámico** asigna solo a quien está usando, así que admite sobresuscripción y la necesidad baja bastante — a cambio de volver a generar log. En ese modo, dimensione por el número que el equipo garantiza y no por el techo: [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) explica la diferencia.

```mermaid
flowchart TD
    Q{"¿Tiene dirección pública para<br/>TODOS los suscriptores al mismo tiempo?"}
    Q -->|Sí| DET["mode deterministic<br/>cero log de asignación<br/>la prueba es la configuración"]
    Q -->|No| DIN["mode bpa<br/>sobresuscripción posible<br/>un registro IPFIX por bloque"]
```

## Cuánto log

Premisas explícitas, para orden de magnitud y no para precisión: 200 mil suscriptores, modo dinámico, un bloque renegociado \~5 veces por día por suscriptor activo, \~40 bytes por registro con el encuadre IPFIX.

| Escenario | Registros/día | Volumen bruto/día | Un año |
|-----------|--------------:|------------------:|-------:|
| BPA (asignación + liberación) | \~2 millones  | \~80 MB           | decenas de GB |
| NAT por flujo (referencia) | \~40 millones | \~1,6 GB          | decenas de TB |
| Determinístico | 0             | 0                 | 0      |

Guardar un año de registros pasa de decenas de terabytes a decenas de gigabytes, o a nada. Es un argumento sobre el disco del **colector**, no sobre el de este equipo.

# Cómo verificar

Después de instalar, el self-test del arranque reporta RAM, conjunto de instrucciones, VPP, estado del ajuste, FRR y los pools configurados. Listo, sin aviso de instrucción ausente y sin contador de reinicios que suba: la máquina está dimensionada para lo que le pidió.

# Ver también

* [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — núcleos, memoria, buffers y el detalle de cada cuenta
* [Primeros pasos](/s/wiki/doc/primeros-pasos-1atRsTUyKZ) — de la ISO al prompt
* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — dónde se eligen `block-size` y el modo
