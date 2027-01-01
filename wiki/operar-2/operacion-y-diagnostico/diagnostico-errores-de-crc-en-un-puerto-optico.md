# Diagnóstico: errores de CRC en un puerto óptico

Esta página muestra cómo encontrar la causa de errores de CRC en un puerto óptico, comparando la luz que sale de un lado con la que llega al otro.


:::info
**En pocas palabras:** un error de **CRC** es una trama que llegó corrupta. En un puerto óptico, casi siempre es la capa física: fibra sucia, doblada o dañada, conector mal encajado, o un módulo al final de su vida útil, de este lado o del otro.

:::

Este diagnóstico nació de un caso real: un puerto del X520 contaba el 0,58% de las tramas con error de CRC, y nadie podía leer la potencia óptica del lado del equipo para compararla con la del switch.

# Paso a paso


1. **Mire la nota.** `show interface` muestra la nota cuando la tasa supera el 0,01% desde que empezaron los contadores.
2. **Lea la luz de los dos lados.** `show interface <nome> transceiver` da la potencia de RX (luz recibida) de **este** lado, y la de TX (luz transmitida). En el switch del otro lado:
   * Huawei: `display transceiver interface <porta> verbose`
   * Junos: `show interfaces diagnostics optics <porta>`
3. **Compare.** La RX de un lado debe ser la TX del otro menos la pérdida del enlace (fibra y conectores, algunos dB en un enlace corto).
4. **Mire el estado de cada línea.** Dice si el propio módulo considera el valor fuera de rango: `low warn` antes de `low alarm`.

| Lo que usted ve | Qué quiere decir | Qué hacer |
|-----------------|------------------|-----------|
| RX muy por debajo de la TX del otro lado | pérdida en el camino | limpie y vuelva a encajar los conectores, cambie el cordón |
| RX normal en los dos lados, y el CRC sigue | el problema apunta a uno de los módulos | revise los módulos de los dos lados |

# La lectura no detiene el reenvío

No hace falta devolver la placa a Linux para usar `ethtool -m`, que era el único camino antes de la 0.151.15 y tiraba el dataplane. El mismo valor sale por SNMP (`prTransceiver`, con ítems y disparadores en la plantilla de Zabbix) y por la API (`ListTransceivers`).

# Cómo saber si salió bien

Después de la limpieza o del cambio, lea otra vez la luz de los dos lados (paso 2). La RX de cada lado debe ser la TX del otro menos la pérdida del enlace, sin `low warn` ni `low alarm`.

# Ver también

* [Diagnóstico: síntomas conocidos](/s/wiki-es/doc/diagnostico-sintomas-conocidos-voJeTB8ZM6)
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z)
