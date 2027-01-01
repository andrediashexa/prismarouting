# Receta: atender una orden judicial

La pregunta es siempre la misma: *¿quién estaba usando la IP pública X, puerto Y, en la fecha Z?* Esta receta muestra cómo encontrar la respuesta y cuánto vale como prueba.


:::warning
**La respuesta del equipo no siempre vale para el pasado.** Las dos fuentes (la fórmula y los registros del colector) no valen lo mismo, y confundir una con la otra es el tipo de error que solo aparece en el tribunal.

:::

# Paso a paso


1. **Pregúntele al equipo:**

   ```
   show cgnat translation 203.0.113.7 4200
   ```
2. **Lea el tipo de respuesta.** Dice de dónde vino la respuesta y cuánto vale:
   
   | La respuesta dice | De dónde vino | ¿Vale para el pasado? | Qué adjuntar |
   |-------------------|---------------|-----------------------|--------------|
   | `FORMULA` + `past or present` | del cálculo del modo determinístico, que es estable | **sí**, siempre que usted compruebe qué configuración estaba vigente | la salida de `show cgnat history` correspondiente a la fecha |
   | `BPA` + `NOW ONLY` | el bloque se asignó bajo demanda (un dataplane anterior a la 0.156.3 imprime `DYNAMIC` aquí) | **no**: describe solo el presente | los registros IPFIX que fueron al colector |
   | `DETERMINISTIC RESERVE` + `NOW ONLY` | el puerto es de un bloque de la reserva de un pool determinístico, que la fórmula no atribuye a nadie; el equipo dice quién tiene ese bloque ahora, si alguien lo tiene | **no**                | los registros que fueron al colector, como en el dinámico |
3. **Adjunte el trail de configuración**, cuando la respuesta sea por la fórmula:

   ```
   show cgnat history          qué configuración estaba vigente, y quién la puso ahí
   show cgnat history verify   verifica la cadena de hash del trail y señala la primera entrada que no coincide
   ```


:::info
**Pool determinístico con** `**reserve**`**: el puerto puede no ser de la fórmula.** Los bloques de la reserva se entregan bajo demanda, a suscriptores que llenaron su propio bloque, y la fórmula no responde por ellos. El `show cgnat translation` marca esos puertos como `DETERMINISTIC RESERVE` y dice quién tiene el bloque ahora. Lo que responde por un instante pasado son los registros `natEvent 16` y `natEvent 17` que fueron al colector, como en un pool dinámico.

:::

# Cómo saber si salió bien

Usted tiene, para el puerto pedido, o la respuesta `FORMULA` con el trail de `show cgnat history` de la fecha (y `show cgnat history verify` sin entradas rotas), o los registros de asignación y liberación del colector que cubren el instante.

# Ver también

* [Adónde van los registros: colector, transporte y retención](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V)
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY)
