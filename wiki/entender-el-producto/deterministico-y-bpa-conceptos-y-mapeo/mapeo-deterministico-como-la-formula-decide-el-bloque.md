# Mapeo determinístico: cómo la fórmula decide el bloque

Esta página muestra la cuenta que hace el modo determinístico para encontrar la dirección pública y el bloque de cada suscriptor, y las reglas que vienen con ella. Léala antes de tocar prefijos, `block-size`, `policy` o `reserve`.


:::info
**En pocas palabras:** el bloque es una **cuenta**, no una tabla. La cuenta funciona en los dos sentidos (de suscriptor a puerto y de puerto a suscriptor). Por eso no hay log, y por eso cambiar la definición del pool cambia el resultado para todos.

:::

# La cuenta

Un pool define dos **conjuntos de direcciones** (las internas, de los suscriptores, y las públicas) y un tamaño de bloque. Cada conjunto es una lista de prefijos, posiblemente no contiguos. El equipo numera las direcciones de cada conjunto en secuencia, de 0 hasta la cantidad menos uno: es el **índice denso** `[0, cantidad)`.

Observe en el diagrama que el índice del suscriptor se convierte, según la `policy`, en un índice de dirección pública y un índice de bloque. La flecha punteada recuerda que la misma cuenta, hecha al revés, vuelve del puerto al suscriptor.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    A["Suscriptor<br/><small>100.64.0.5</small>"]
    B["Índice denso<br/><small>sub_idx = 5</small>"]
    C{"policy"}
    D["pub_idx = sub_idx mod n_pub<br/>blk_idx = sub_idx div n_pub"]
    E["pub_idx = sub_idx div bloques_por_ip<br/>blk_idx = sub_idx mod bloques_por_ip"]
    F(["<b>Dirección pública<br/>+ rango de puertos</b>"])
    A -- "se vuelve un número" --> B
    B --> C
    C -- "interleaved" --> D
    C -- "blocked" --> E
    D -- "da" --> F
    E -- "da" --> F
    F -. "la misma cuenta, al revés" .-> A
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class F prisma
```

En BPA no existe esa cuenta para el suscriptor: el bloque viene de una lista de bloques libres, y solo el registro exportado vincula el bloque con quien lo recibió.

# Reglas que impone la cuenta

* **Los prefijos dentro de un conjunto no pueden superponerse.** La superposición rompe la **biyección** dirección↔índice (la correspondencia uno a uno). Una biyección rota significa **un suscriptor registrado como otro**: una falla de cumplimiento legal, no solo un bug. Los prefijos superpuestos se rechazan en la configuración.
* Un prefijo `/0` se rechaza: "todas las direcciones" no es un pool.
* `block-size` **debe ser potencia de dos.**
* La capacidad de un pool no supera 2^28 suscriptores.

# `interleaved` o `blocked`

| `policy` | Dónde caen los suscriptores vecinos | Por qué elegirla |
|--------|-------------------------------------|------------------|
| `interleaved` (predeterminado) | En direcciones públicas **diferentes** | Si una dirección pública entra en una blacklist, el daño se reparte de forma fina en lugar de tumbar un barrio entero detrás de una OLT |
| `blocked` | En la **misma** dirección pública   | Útil cuando se quiere concentrar, pero también concentra el riesgo de reputación |

# La reserva: la única excepción

En el determinístico, la fórmula entrega **todos** los bloques a algún suscriptor. No queda bloque para quien llena el suyo: sin nada más, el paquete se descarta.

`reserve <n>` aparta **n bloques de cada dirección pública** de la fórmula y los entrega a suscriptores que llenaron su propio bloque.

* Esos bloques son exactamente los que el algoritmo **no** produce. La configuración no responde por ellos, así que cada uno se exporta como una asignación, igual que un bloque de BPA.
* La `reserve` forma parte de la definición del pool. Cambiarla remapea a los suscriptores, porque le quita capacidad a la fórmula.

# La consecuencia que más tumba redes


:::warning
**El mapeo determinístico es aritmético, no una tabla.** No existe un registro de asignación para consultar, y eso significa que **cambiar la definición del pool cambia la función**.

:::

No tener tabla es el punto central del modo: es lo que evita el log de asignación y, junto con eso, lo que permite repartir las dos direcciones del tráfico entre workers sin ningún lock.

Agregar un prefijo público mueve a **todos** los suscriptores en ese instante y cierra todas las sesiones del pool. Nada se corrompe y las respuestas pasadas siguen siendo resolubles, pero:

* todos los clientes se caen al mismo tiempo;
* la máquina no reporta nada anormal, porque no pasó nada anormal.

Por eso:

* el `commit` rechaza cambios así hasta que se pidan por su nombre, con `commit remap`;
* la cuenta (cuántos suscriptores se mueven, y adónde van algunos de ellos) aparece en el `commit check`, antes de que pase nada, y otra vez en el rechazo del `commit`.

# Próximo paso

* [Workers y handoff: por qué cada suscriptor tiene un dueño](/s/wiki-es/doc/workers-y-handoff-por-que-cada-suscriptor-tiene-un-dueno-908qfmTQBs)
