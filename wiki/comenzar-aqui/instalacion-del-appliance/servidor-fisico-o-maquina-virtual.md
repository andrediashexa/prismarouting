# ¿Servidor físico o máquina virtual?

Prisma Routing corre tanto directo en un servidor (el llamado *bare metal*) como dentro de una máquina virtual. Esta página ayuda a elegir antes de empezar.


:::info
**En pocas palabras:** para producción con mucho tráfico, prefiera servidor físico. Para probar, evaluar o aprovechar un servidor que ya corre Proxmox, una VM bien configurada alcanza.

:::

# La diferencia, sin rodeos

Un router se pasa el día recibiendo paquetes de la placa de red y mandándolos de vuelta. Cuanto menos haya entre el procesador y la placa, más rápido trabaja.

* **En el servidor físico**, Prisma habla directo con la placa. No hay nadie en el medio.
* **En una VM**, está el hipervisor en el medio: reparte el procesador con otras VMs y, según cómo llegue la placa a la VM, los paquetes pasan antes por un switch virtual.

Una VM bien configurada llega muy cerca del servidor físico. Una VM con la configuración por defecto queda bastante atrás.

# Cuál elegir

| Situación | Recomendación |
|-----------|---------------|
| Producción, muchos suscriptores, tráfico alto | **Servidor físico** |
| Producción en un servidor que ya corre Proxmox, con placa dedicada o SR-IOV | **VM**, siguiendo todos los pasos de la guía |
| Laboratorio, evaluación, aprender el producto | **VM**, puede ser con placa virtual común |

# Próximo paso

* ¿Va con servidor físico? Siga [Instalar en un servidor físico](/s/wiki-es/doc/instalar-en-un-servidor-fisico-jOdoIEZ5f6).
* ¿Va con VM? Siga [Instalar en una VM de Proxmox](/s/wiki-es/doc/instalar-en-una-vm-de-proxmox-p29wAdK4Os).
