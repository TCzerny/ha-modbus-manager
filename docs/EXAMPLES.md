# Examples

Use a sensor or switch from this integration in an automation. Create the automation under **Settings** → **Automations & scenes**. Replace the entity id with the one on your device page. The default Sungrow prefix `SG` gives `sensor.sg_daily_pv_generation`. Daily PV generation is on the Slow group, so the trigger can lag by up to that interval.

## Notify when daily PV generation reaches 10 kWh

- **Trigger**: Numeric state of daily PV generation above 10
- **Condition**: The same sensor is neither unavailable nor unknown
- **Action**: Create a persistent notification

```yaml
alias: Notify when daily PV generation reaches 10 kWh
triggers:
  - trigger: numeric_state
    entity_id: sensor.sg_daily_pv_generation
    above: 10
conditions:
  - condition: template
    value_template: "{{ states('sensor.sg_daily_pv_generation') not in ['unavailable', 'unknown'] }}"
actions:
  - action: persistent_notification.create
    data:
      title: Daily PV generation
      message: Daily PV generation reached 10 kWh.
```

Dashboard samples stay in [Dashboard Examples](../Dashboard-Examples/README.md). Those files are Lovelace cards, not automations.
