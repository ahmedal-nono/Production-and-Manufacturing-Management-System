# Gateway machine integration (FPMS)

Standalone bridge between industrial machines and the FPMS ingest API.

```
PLC / OPC-UA / Modbus / MQTT  -->  machine-gateway  -->  POST /api/workcentre/machine-events/ingest/
                                    (adapters)             (Django, Token auth per machine)
```

The gateway is deliberately **outside Django**: it speaks the industrial
protocols and forwards a single normalised event contract, so the FPMS core
never depends on a PLC vendor.

## Adapters

| Adapter | Requires | Verified here |
|---|---|---|
| `simulator` | nothing | yes (runs against the real ingest API) |
| `mqtt` | `paho-mqtt` | code only (no broker or machine available) |
| `modbus` | `pymodbus>=3` | code only (no PLC available) |
| `opcua` | `asyncua` | code only (no server available) |

The protocol adapters are thin and clearly marked as unverified until tested
against real hardware.

## Install and run

```bat
cd machine-gateway
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy config.example.yaml config.yaml
set FPMS_MACHINE_TOKEN_HAMMER=<token printed by: python manage.py machine_token --machine FM-HAMMER-01>
.venv\Scripts\python.exe -m gateway.main --config config.yaml --duration 60
```

Without `--duration` the gateway runs until Ctrl+C.

## Security

- One API token per machine (`manage.py machine_token`), never in the repo:
  the config only names the environment variable.
- Tokens are redacted from every log line.
- The gateway only calls the ingest endpoint; it has no other permissions.
- Rotate a token with `manage.py machine_token --machine CODE --rotate`.
