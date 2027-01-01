# El equipo arrancó y no reenvía

El equipo encendió, responde en la VTY, acepta configuración y no pasa paquetes. Esta página da el orden de diagnóstico para ese caso. Es para quien está en la consola de un equipo nuevo o recién reiniciado.


:::info
**En pocas palabras:** un equipo sin interfaz de **dataplane** (la parte que reenvía los paquetes) parece un equipo funcionando. Por eso el propio equipo dice qué decidió y por qué, en tres lugares: el autotest de arranque, las pantallas `show interface` y `show hardware`, y el archivo del motivo cuando el dataplane se rinde. El diagnóstico consiste en leer esos lugares en orden, corregir la causa y reiniciar el dataplane.

:::

# El orden del diagnóstico

| Paso | Página | Qué responde |
|------|--------|--------------|
| 1    | [No reenvía: leer el autotest de arranque](/s/wiki-es/doc/no-reenvia-leer-el-autotest-de-arranque-Z0y5gue3yd) | Qué quiere decir cada línea `[warn]` y `[FAIL]` de la consola, y qué hacer |
| 2 y 3 | [No reenvía: show interface y show hardware](/s/wiki-es/doc/no-reenvia-show-interface-y-show-hardware-YtwbpS2qqJ) | Qué tiene el dataplane, qué tiene el Linux, y por qué una placa no fue tomada |
| 4    | [No reenvía: el dataplane se rindió](/s/wiki-es/doc/no-reenvia-el-dataplane-se-rindio-KCPqtGcElH) | Qué hace el vigilante de placas y dónde queda el archivo con el motivo |
| 5    | [No reenvía: las causas y la solución](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d) | Hugepages, placa rechazada por el driver, placa no tomada, módulo SFP+, placa ausente |
| 6    | [No reenvía: nombrar la placa y reiniciar el dataplane](/s/wiki-es/doc/no-reenvia-nombrar-la-placa-y-reiniciar-el-dataplane-oYpVPkArOD) | Cómo decir qué placa usar, volver a levantar el dataplane y verificar |


:::info
**Qué placas toma el equipo.** El equipo toma todas las placas PCI que tiene, menos una reservada para el Linux, y nunca la última. La reservada es la de la red de gestión indicada en la instalación. En un equipo con una sola placa, toma esa placa, y la dirección de gestión se va con ella al lado Linux del puerto.

:::

# Cómo saber si salió bien

```
show interface
show hardware
```


:::success
`show interface` lista la placa con el estado `up`, y no la frase `the dataplane has no interface to forward on`; `show hardware` dice que el dataplane tiene la placa. En el arranque siguiente, el autotest muestra `[ ok ]` en la línea de la placa, `[ ok ] every tuning rule this box can read back is in effect` y ningún `[FAIL]`.

:::

# Ver también

* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM): lo que pregunta la instalación, incluida la red de gestión que queda con el Linux
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): memoria, CPU y placas
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I): por dónde empezar cuando el problema no es la placa
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF): cuando la solución es una versión actual
