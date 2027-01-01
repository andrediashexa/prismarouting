# No reenvía: leer el autotest de arranque

El primer lugar a mirar es el **autotest de arranque** (self-test): un informe que el equipo imprime en la consola en cada arranque, diciendo qué verificó. Esta página traduce las líneas que responden "por qué no reenvía".

# Dónde verlo

La consola es el puerto serial, el IPMI o la pantalla de la máquina virtual. El bloque empieza con:

```
=============== Prisma Routing: boot self-test ==============
```

Cada línea es `[ ok ]`, `[warn]`, `[FAIL]` o `[info]`. Las fallas traen el motivo en las líneas de abajo.

Algunos términos que aparecen:

* **Hugepages** son páginas grandes de memoria reservadas para el dataplane: el procesador trabaja menos para encontrar cada paquete.
* **DPDK** es la biblioteca que permite que el dataplane hable directamente con la placa de red, sin pasar por el Linux.
* **Workers** son los núcleos de la CPU dedicados a reenviar paquetes.

# Síntoma, significado y qué hacer

| La consola dice | Qué significa | Qué hacer |
|-----------------|---------------|-----------|
| `[warn] running in FIRST BOOT mode: no pinning and no hugepages.` | primer arranque después de la instalación: el ajuste de CPU y de memoria solo vale a partir del siguiente arranque. Hasta entonces, el dataplane arranca en modo conservador, sin DPDK | reinicie el equipo. Es lo esperado, no un defecto |
| `[warn] running between two tuning plans until the next reboot:` | un cambio de ajuste pidió más workers de los que el kernel aisló en este arranque. El equipo reenvía con los workers ya aislados; las dos líneas de abajo dicen cuántos ahora y cuántos después | reinicie cuando pueda, para pasar al plan nuevo. Hasta entonces reenvía, con menos núcleos |
| `[info] DPDK is off until hugepages exist; no NIC can be claimed yet` | el mismo caso del primer arranque, visto desde el lado de la placa | reinicie  |
| `[warn] no dataplane interface: this box has no PCI network card for the` … | el equipo no tiene ninguna placa que el dataplane pueda tomar | vea [show hardware](/s/wiki-es/doc/no-reenvia-show-interface-y-show-hardware-YtwbpS2qqJ). Una placa virtio en una máquina virtual cuenta; una placa que el Linux no ve, no |
| `[warn] no dataplane interface: this box has <n> card(s) and claimed` … | el equipo tiene placas y no tomó ninguna. La única candidata era la placa por la que se lo alcanza, y no fue posible leer de ella dirección, MAC y gateway para devolvérselos al Linux | vea [show hardware](/s/wiki-es/doc/no-reenvia-show-interface-y-show-hardware-YtwbpS2qqJ) y [nombre la placa](/s/wiki-es/doc/no-reenvia-nombrar-la-placa-y-reiniciar-el-dataplane-oYpVPkArOD) |
| `[FAIL] the dataplane has no interface, and one is named` | se entregó una placa al dataplane y él no la tiene; las líneas de abajo dicen a qué driver está ligada | vea [las causas](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d) |
| `[FAIL] the dataplane holds interface(s) its driver refused to start:` | el dataplane tiene el puerto, pero el driver de la placa se negó a iniciarlo; todo lo demás parece correcto | vea [las causas](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d) |
| `[FAIL] rx queues: none opened on <placa>` | lo mismo, visto desde las colas: no se abrió ninguna cola de recepción | vea [las causas](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d) |
| `[warn] rx queues: <n> of <m> on <placa>, <k> requested` | el equipo reenvía, pero la placa abrió menos colas de las que pidió el ajuste: solo `<n>` workers reciben de ella | nada urgente: no impide el reenvío; es capacidad, no un defecto |
| `[warn] requested and NOT in effect: <regra>` | se pidió una regla de ajuste (hugepages, `isolcpus` y otras) y el kernel no la aplicó; la línea de abajo dice qué hacer | vea [las causas](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d), *hugepages* |
| `[FAIL] VPP not responding` | el dataplane no está respondiendo; la pantalla trae las últimas líneas que escribió | vea [el dataplane se rindió](/s/wiki-es/doc/no-reenvia-el-dataplane-se-rindio-KCPqtGcElH) |
| `[FAIL] ... has restarted <n> times: it is looping` | el dataplane arranca y cae en bucle | vea [el dataplane se rindió](/s/wiki-es/doc/no-reenvia-el-dataplane-se-rindio-KCPqtGcElH) |
| `[warn] a card this box has is not on the dataplane` | una placa instalada después del arranque no fue tomada | `system reboot` entrega la placa; vea [show hardware](/s/wiki-es/doc/no-reenvia-show-interface-y-show-hardware-YtwbpS2qqJ) |

# Cómo se ve en un equipo que reenvía

La línea de la placa es `[ ok ]` y dice qué placa tomó el dataplane y por qué:

* `claimed by this box with nobody asked`, cuando el equipo eligió solo;
* el nombre configurado, cuando alguien nombró una.

# Próximo paso

[No reenvía: show interface y show hardware](/s/wiki-es/doc/no-reenvia-show-interface-y-show-hardware-YtwbpS2qqJ)
