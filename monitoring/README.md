# Monitoring Prisma Routing

The files an operator imports into Zabbix and Grafana. None of them has to be
edited, and they do not depend on any one installation. They are generated:
regenerate them with the commands below rather than editing them by hand.
`test/test_monitoring_files.py` refuses a file that differs from what its
generator prints.

| File | What it is |
|---|---|
| `zabbix/prisma-routing-zabbix-7.0.json` | The template "Prisma Routing by SNMP", for Zabbix 7.0 or later |
| `zabbix/prisma-routing-zabbix-6.0.json` | The same template, written for Zabbix 6.0 |
| `grafana/prisma-routing-grafana.json` | The dashboard, labelled in English |
| `grafana/prisma-routing-grafana.pt-BR.json` | The same dashboard, labelled in Brazilian Portuguese |

## Zabbix

Import the file for your Zabbix version under *Data collection* >
*Templates* > *Import* (on 6.0, *Configuration* > *Templates* > *Import*).
Then give the host an SNMP interface, the macro `{$SNMP_COMMUNITY}`, and the
template. On the box, the agent has to listen on an address Zabbix reaches,
and the community has to be one the box accepts.

`{$PRISMA.PEN}` is the enterprise number the box serves PRISMA-ROUTING-MIB
under. These files have the product's own number, 67033. On a box that was
given another one with `snmp enterprise-number`, either set the macro on the
host or take the template from the box itself:

```
show snmp zabbix-template
```

It prints the 7.0 template with that box's number filled in.

The 6.0 file differs from the 7.0 one only in what Zabbix 6.0 refused. It has
no `vendor` tag, every preprocessing step carries `parameters`, and the group
is 6.0's own "Templates/Network devices", matched by its UUID.

## Grafana

The dashboard needs Grafana 9.3 or later and the Zabbix plugin
(`alexanderzobnin-zabbix-datasource`) 4.2 or later, with a datasource that
reaches the Zabbix above. Import it under *Dashboards* > *Import*, then
choose the datasource, the host group, the host and the interfaces at the
top of the page. The traffic panel repeats once for each interface you
select.

## Regenerating

```sh
python3 tools/zabbix-template.py --pen 67033              > monitoring/zabbix/prisma-routing-zabbix-7.0.json
python3 tools/zabbix-template.py --pen 67033 --zabbix 6.0 > monitoring/zabbix/prisma-routing-zabbix-6.0.json
python3 tools/grafana-dashboard.py                        > monitoring/grafana/prisma-routing-grafana.json
python3 tools/grafana-dashboard.py --lang pt-BR           > monitoring/grafana/prisma-routing-grafana.pt-BR.json
```

`grafana/labels.pt-BR.json` holds the Portuguese label for each English one.
A new panel needs its labels added there too: the generator refuses a label
that has no translation, and a translation that no label uses.
