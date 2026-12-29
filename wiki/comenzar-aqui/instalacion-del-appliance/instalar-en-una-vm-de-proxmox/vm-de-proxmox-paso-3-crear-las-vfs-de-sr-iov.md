# VM de Proxmox, paso 3: crear las VFs de SR-IOV

Solo para quien eligió SR-IOV en el paso 1. Aquí usted divide la placa física en VFs y prepara la que va a Prisma.

# 1. Cree las VFs

Vea cuántas VFs acepta la placa, y cree las que necesite (en el ejemplo, 4):

```
cat /sys/class/net/enp94s0f0/device/sriov_totalvfs
echo 4 > /sys/class/net/enp94s0f0/device/sriov_numvfs
```

# 2. Prepare la VF de Prisma

```
ip link set enp94s0f0 vf 0 mac 02:00:00:00:5e:00 trust on spoofchk off
```

Qué hace cada opción:

* `mac` fija la dirección MAC de la VF, para que no cambie en cada reinicio del host.
* `trust on` deja que Prisma use recursos que un router necesita, como direcciones MAC extra.
* `spoofchk off` deja que la VF envíe tramas con una MAC distinta de la suya.


:::warning
**Las dos últimas son obligatorias en un par activo/standby.** El par responde con una MAC virtual de VRRP (`00:00:5e:00:01:<vrid>`). Sin `trust on` y `spoofchk off`, la placa descarta ese tráfico y el cambio de equipo no funciona.

:::

No configure VLAN en la VF si Prisma se va a encargar de las VLANs: deje la etiqueta con el router.

# 3. Haga que las VFs vuelvan después de un reinicio

Las VFs desaparecen cuando el host reinicia. Para que se recreen solas, ponga los comandos en `/etc/network/interfaces`, en el puerto físico:

```
auto enp94s0f0
iface enp94s0f0 inet manual
    mtu 9000
    post-up echo 4 > /sys/class/net/enp94s0f0/device/sriov_numvfs
    post-up ip link set enp94s0f0 vf 0 mac 02:00:00:00:5e:00 trust on spoofchk off
```

El puerto físico debe estar activo y con MTU igual o mayor que la usada en Prisma.

# Cómo saber si salió bien

```
lspci -nn | grep -i "virtual function"
```

Las VFs aparecen en la lista. Anote la dirección de la VF de Prisma (algo como `0000:5e:10.0`): se usa en el paso 5.

# Próximo paso

[Paso 4: crear la VM](/s/wiki-es/doc/vm-de-proxmox-paso-4-crear-la-vm-dEfOwVpPK1)
