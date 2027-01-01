# Qué campos deben ser iguales en los dos equipos

Esta página lista los campos de pool que deben coincidir entre los dos equipos de un par y lo que hace la verificación cuando no puede comparar.


:::info
**En pocas palabras:** deben ser iguales los campos que cambian el **mapeo** (la cuenta que da dirección y bloque). Los demás pueden diferir. Cuando la verificación no sabe, dice que no sabe, nunca que concuerda.

:::

# Los campos

En el modo determinístico, la dirección pública y el bloque de puertos del suscriptor son función de la definición del pool. Lo que debe coincidir es exactamente lo que cambia esa cuenta. Es la misma lista de campos que, al modificarse, tumba las sesiones del pool.

| Deben ser iguales en los dos equipos | Pueden diferir |
|--------------------------------------|----------------|
| `prefix-inside`, `prefix-outside`, o lo que resuelven `prefix-list-inside` y `prefix-list-outside` | `timeout ...`  |
| `block-size`, `ports`                | `alg` de cada protocolo, `tcp-mss` |
| `policy`, `mode`                     | `bypass source`, `bypass destination` |
| `reserve`                            | `max-sessions`, `max-session-rate` |
| `vrf`, `outside-vrf`                 | `forward ...`, `block-stride`, `max-blocks`, `utilisation-alarm` |
| `subscriber-length`, `nat64-prefix` (pool NAT64) | `initial-allocation`, `filter` |

La columna de la derecha el dataplane la modifica en un pool que está pasando tráfico, y ninguno de esos ajustes mueve a ningún suscriptor. Dos equipos que difieren solo ahí están correctos. Avisar sobre ellos sería enseñarle al operador a ignorar el aviso que importa.

# Lo que la verificación nunca hace

Puede decir "difieren", "concuerdan" o "no sé", y la tercera respuesta **nunca** se convierte en la segunda.

| Situación | Qué dice el equipo |
|-----------|--------------------|
| No hay archivo del compañero | Que no lo hay, y que eso no es una concordancia |
| El archivo está vacío, truncado o sin ningún pool | El motivo, nunca "iguales" |
| El archivo tiene una línea que esta VTY no sabe leer | Qué línea, porque el pool comparado no sería el que tiene el compañero |
| El dataplane no responde | Que se detuvo ahí: sin él, este equipo no sabe qué mapea él mismo |


:::warning
El archivo del compañero es una **copia**, y una copia tiene antigüedad. Por eso el informe muestra la fecha al lado de la huella digital. Una huella digital que coincide con una configuración que el otro equipo dejó de usar la semana pasada es la misma falsa concordancia que la verificación existe para eliminar. **Vuelva a copiarlo siempre que modifique el compañero.**

:::

# Próximo paso

* [Operar el par en el día a día](/s/wiki-es/doc/operar-el-par-en-el-dia-a-dia-LekXcldPXZ)
