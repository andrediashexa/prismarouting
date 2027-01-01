# Receta: un suscriptor está sin internet

Esta receta separa un problema del CGNAT de un problema de red, de planta o de CPE (el router del cliente).

# Paso a paso


1. **Pregunte por el suscriptor:**

   ```
   show cgnat subscriber 100.64.3.19
   ```
2. **Compare con la tabla:**
   
   | Qué respondió | Qué quiere decir | Qué hacer |
   |---------------|------------------|-----------|
   | `not inside any configured pool` | ningún prefijo interno de pool cubre esa IP | revise el prefijo del pool |
   | bloque y puertos, con `sessions 0` | traduce, pero no pasa nada | ejecute `show cgnat drops` (paso 3) |
   | bloque lleno  | el bloque de puertos se agotó | aumente `max-blocks` o use un `block-size` mayor |
   | todo normal   | el problema no es el CGNAT | mire el enrutamiento, la planta, la CPE |
3. **Si no pasa nada, vea los descartes:**

   ```
   show cgnat drops
   ```
   
   | Descarte | Qué quiere decir |
   |----------|------------------|
   | `no pool for source address` | el prefijo interno del pool está mal |
   | uRPF     | el origen no enruta de vuelta (el **uRPF** descarta paquetes cuyo origen no tiene ruta de vuelta por la misma interfaz) |
4. **Revise el bypass.** Vea si su prefijo no cayó en una lista de `bypass source`. En ese caso sale sin traducción y no aparece consumiendo bloque.

# Ver también

* [Receta: probar si el equipo alcanza un destino](/s/wiki-es/doc/receta-probar-si-el-equipo-alcanza-un-destino-P8grS6eNKA)
* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ)
