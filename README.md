# Pool Chemistry for Home Assistant

Tracks pool readings, calculates CSI, and adds a **Pool** dashboard to the sidebar.

## Install

### HACS

1. In HACS, open the menu > **Custom repositories**.
2. Add `https://github.com/jdd817/HA_PoolTracker` with type **Integration**.
3. Download **Pool Chemistry** and restart Home Assistant.

### Manual

Copy `custom_components/pool_chemistry` into your Home Assistant `config/custom_components/` and restart.

### Set up

Settings > Devices & services > Add integration > **Pool Chemistry**, then pick your pool temperature entity.
To change it later, use **Configure** on the integration.

## Entities

| Entity | Type |
|---|---|
| Free chlorine, CYA, pH, Total alkalinity, Calcium hardness | `number` (set it to log a reading; `last_measured` attribute) |
| Temperature (mirrors your entity), CSI | `sensor` |

Log readings from the dashboard or with the `number.set_value` action.
Entity IDs are normally `number.pool_*` and `sensor.pool_*`.

## Notes

- Target ranges are in `const.py`. Change them to suit your pool type and sanitizer.
- CSI assumes fresh water (dissolved solids under 1000 ppm). For a salt pool it reads somewhat high.
- CSI is blank until pH, CYA, alkalinity, hardness and temperature are all available.
- History is kept in `config/.storage/pool_chemistry.history`, independent of the recorder's purge,
  and survives removing and re-adding the integration.
- Requires Home Assistant 2025.1 or later.

## Tests

    python -m unittest discover tests
