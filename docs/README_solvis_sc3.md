# Solvis SC3 Heating Control

> **General documentation (Wiki):** [User Guide](https://github.com/TCzerny/ha-modbus-manager/wiki/User-Guide) · [Template reference](https://github.com/TCzerny/ha-modbus-manager/wiki/Template-Reference) · [Capabilities and limits](https://github.com/TCzerny/ha-modbus-manager/wiki/Capabilities-and-Limits) · [Local customization](https://github.com/TCzerny/ha-modbus-manager/wiki/Local-Customization)

## Template Overview

- **Name**: Solvis SC3 Heating Control
- **Manufacturer**: Solvis
- **Model**: SC3
- **Type**: heating_control
- **Default prefix**: SC3
- **Default slave ID**: 1
- **Firmware**: SC3
- **Template version**: 1.0.6
- **Description**: Template for Solvis SC2/SC3 heating controllers. Supports temperature sensors (S1-S16), flow sensors (S17-S18), pump controls (A1-A9), and heating circuit management via Modbus TCP.

## Dynamic Configuration

| Option | Description | Choices | Default |
| --- | --- | --- | --- |
| selected_model | Solvis device model | SC2, SC3 | SC3 |
| connection_type | Connection type | TCP, RTU | TCP |
| hkr2_enabled | Enable heating circuit 2 (HKR2) registers | true, false | true |
| hkr3_enabled | Enable heating circuit 3 (HKR3) registers | true, false | false |
| solar_enabled | Enable solar collector energy, power, PWM and S17 flow | true, false | true |
| heat_pump_enabled | Enable heat pump energy, power and bivalence registers | true, false | false |
| pv2heat_enabled | Enable PV2Heat energy and power registers (not gas power) | true, false | false |
| heat_meter_enabled | Enable external heat-meter power register 33550 | true, false | false |

<!-- mm-info:solvis_sc3.yaml start -->
`selected_model` is SC2 or SC3. It does not hide registers by itself. `connection_type` is TCP or RTU.

Turn a block off when that equipment is not installed. Heating circuit 2 is on by default. Heating circuit 3 is off. Solar, the heat pump, PV2Heat, and the external heat meter each hide their own registers. PV2Heat power is not gas power. The external heat meter is register 33550.
<!-- mm-info:solvis_sc3.yaml end -->

## Registers

Address is the protocol address stored in the template.

### Sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Anzahl Heizkreise | anzahl_heizkreise | 2 | input | uint16 |  |  |  |
| Version SC3 Raw | version_sc3_raw | 32770 | input | uint16 |  |  |  |
| Version NBG Raw | version_nbg_raw | 32771 | input | uint16 |  |  |  |
| Meldungen Anzahl | meldungen_anzahl | 33792 | input | uint16 |  |  |  |
| Brennermodulation Modus | brennermodulation_modus | 3840 | input | uint16 |  |  |  |
| Wärmepumpe Ladepumpe Modus | warmepumpe_ladepumpe_modus | 3845 | input | uint16 |  |  | heat_pump_enabled == true |
| Analog Out 3 Status | analog_out_3_status | 3850 | input | uint16 |  |  |  |
| Analog Out 4 Status | analog_out_4_status | 3855 | input | uint16 |  |  |  |
| Warmwasserpumpe Modus | warmwasserpumpe_modus | 3860 | input | uint16 |  |  |  |
| Analog Out 6 Status | analog_out_6_status | 3865 | input | uint16 |  |  |  |
| Temperatur S1 | temperatur_s1 | 33024 | input | int16 | °C | 0.1 |  |
| Temperatur S2 | temperatur_s2 | 33025 | input | int16 | °C | 0.1 |  |
| Temperatur S3 | temperatur_s3 | 33026 | input | int16 | °C | 0.1 |  |
| Temperatur S4 | temperatur_s4 | 33027 | input | int16 | °C | 0.1 |  |
| Temperatur S5 | temperatur_s5 | 33028 | input | int16 | °C | 0.1 |  |
| Temperatur S6 | temperatur_s6 | 33029 | input | int16 | °C | 0.1 |  |
| Temperatur S7 | temperatur_s7 | 33030 | input | int16 | °C | 0.1 |  |
| Temperatur S8 | temperatur_s8 | 33031 | input | int16 | °C | 0.1 |  |
| Temperatur S9 | temperatur_s9 | 33032 | input | int16 | °C | 0.1 |  |
| Temperatur S10 | temperatur_s10 | 33033 | input | int16 | °C | 0.1 |  |
| Temperatur S11 | temperatur_s11 | 33034 | input | int16 | °C | 0.1 |  |
| Temperatur S12 | temperatur_s12 | 33035 | input | int16 | °C | 0.1 |  |
| Temperatur S13 | temperatur_s13 | 33036 | input | int16 | °C | 0.1 |  |
| Temperatur S14 | temperatur_s14 | 33037 | input | int16 | °C | 0.1 |  |
| Temperatur S15 | temperatur_s15 | 33038 | input | int16 | °C | 0.1 |  |
| Temperatur S16 | temperatur_s16 | 33039 | input | int16 | °C | 0.1 |  |
| Raumtemperatur 1 | raumtemperatur_1 | 34304 | holding | int16 | °C | 0.1 |  |
| Raumtemperatur 2 | raumtemperatur_2 | 34305 | holding | int16 | °C | 0.1 | hkr2_enabled == true |
| Raumtemperatur 3 | raumtemperatur_3 | 34306 | holding | int16 | °C | 0.1 | hkr3_enabled == true |
| Durchflussmenge S17 | durchflussmenge_s17 | 33040 | input | uint16 | L/min |  | solar_enabled == true |
| Durchflussmenge S18 | durchflussmenge_s18 | 33041 | input | uint16 | L/min |  |  |
| Analog Eingang 1 | analog_eingang_1 | 33042 | input | uint16 | V | 0.1 |  |
| Analog Eingang 2 | analog_eingang_2 | 33043 | input | uint16 | V | 0.1 |  |
| Analog Eingang 3 | analog_eingang_3 | 33044 | input | uint16 | V | 0.1 |  |
| Digital Eingang Störungen | digital_eingang_stoerungen | 33045 | input | uint16 |  |  |  |
| Brennermodulation PWM | brennermodulation_pwm | 33294 | input | uint16 | % |  |  |
| Solarpumpe primär PWM | solarpumpe_primaer_pwm | 33295 | input | uint16 | % |  | solar_enabled == true |
| Solarpumpe sekundär PWM | solarpumpe_sekundaer_pwm | 33296 | input | uint16 | % |  | solar_enabled == true |
| Wärmepumpe Ladepumpe PWM | waermepumpe_ladepumpe_pwm | 33297 | input | uint16 | % |  | heat_pump_enabled == true |
| Warmwasserpumpe PWM | warmwasserpumpe_pwm | 33298 | input | uint16 | % |  |  |
| Analog Out O6 PWM | analog_out_o6_pwm | 33299 | input | uint16 | % |  |  |
| Wärmemenge Solarthermie | waermemenge_solarthermie | 33536 | input | uint16 | kWh | 10 | solar_enabled == true |
| Wärmemenge Wärmepumpe | waermemenge_waermepumpe | 33537 | input | uint16 | kWh | 10 | heat_pump_enabled == true |
| Wärmemenge Brenner | waermemenge_brenner | 33538 | input | uint16 | kWh | 10 |  |
| Wärmemenge PV2Heat | waermemenge_pv2heat | 33539 | input | uint16 | kWh | 10 | pv2heat_enabled == true |
| Wärmemenge Warmwasser | waermemenge_warmwasser | 33540 | input | uint16 | kWh | 10 |  |
| Wärmemenge Heizkreise | waermemenge_heizkreise | 33541 | input | uint16 | kWh | 10 | selected_model == SC3 |
| Leistung Solarthermie | leistung_solarthermie | 33543 | holding | uint16 | kW | 0.1 | solar_enabled == true |
| Leistung Wärmepumpe thermisch | leistung_waermepumpe_thermisch | 33544 | holding | uint16 | kW | 0.1 | heat_pump_enabled == true |
| Leistung Wärmepumpe elektrisch | leistung_waermepumpe_elektrisch | 33545 | holding | uint16 | kW | 0.1 | heat_pump_enabled == true |
| Leistung Wärmeerzeuger 2 thermisch | leistung_waermeerzeuger_2_thermisch | 33546 | input | uint16 | kW | 0.1 | selected_model == SC3 |
| Leistung Wärmeerzeuger 2 elektrisch | leistung_waermeerzeuger_2_elektrisch | 33547 | input | uint16 | kW | 0.1 | selected_model == SC3 |
| Leistung PV2Heat elektrisch | leistung_pv2heat_elektrisch | 33548 | holding | uint16 | kW | 0.1 | pv2heat_enabled == true |
| Leistung Warmwasser thermisch | leistung_warmwasser_thermisch | 33549 | input | uint16 | kW | 0.1 |  |
| Leistung Wärmemengenzähler | leistung_waermemengenzaehler | 33550 | input | uint16 | kW | 0.1 | heat_meter_enabled == true |
| Laufzeit Solarpumpe 1 | laufzeit_solarpumpe_1 | 33552 | input | uint16 | h |  | solar_enabled == true and selected_model == SC3 |
| Laufzeit Solarpumpe 2 | laufzeit_solarpumpe_2 | 33553 | input | uint16 | h |  | solar_enabled == true and selected_model == SC3 |
| WP Bivalenz Warmwasser | wp_bivalenz_warmwasser | 838 | holding | int16 | °C |  | heat_pump_enabled == true |
| WP Bivalenz Heizung | wp_bivalenz_heizung | 839 | holding | int16 | °C |  | heat_pump_enabled == true |
| HKR1 Vorlaufart | hkr1_vorlaufart | 2819 | holding | uint16 |  |  |  |
| HKR2 Vorlaufart | hkr2_vorlaufart | 3075 | holding | uint16 |  |  | hkr2_enabled == true |
| HKR3 Vorlaufart | hkr3_vorlaufart | 3331 | holding | uint16 |  |  | hkr3_enabled == true |

### Controls

| Name | Unique ID | Type | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Zirkulation Betriebsart | zirkulation_betriebsart | select | 2049 | holding | uint16 |  |  |  |
| HKR1 Betriebsart | hkr1_betriebsart | select | 2818 | holding | uint16 |  |  |  |
| HKR2 Betriebsart | hkr2_betriebsart | select | 3074 | holding | uint16 |  |  | hkr2_enabled == true |
| Warmwasser Solltemperatur | warmwasser_solltemperatur | number | 2305 | holding | uint16 | °C |  |  |
| HKR1 Fix Vorlauf Tag-Temperatur | hkr1_fix_vorlauf_tag_temperatur | number | 2820 | holding | uint16 | °C |  |  |
| HKR1 Fix Vorlauf Absenk-Temperatur | hkr1_fix_vorlauf_absenk_temperatur | number | 2821 | holding | uint16 | °C |  |  |
| HKR1 Heizkurve Tag-Temperatur 1 | hkr1_heizkurve_tag_temperatur_1 | number | 2822 | holding | uint16 | °C |  |  |
| HKR1 Heizkurve Tag-Temperatur 2 | hkr1_heizkurve_tag_temperatur_2 | number | 2823 | holding | uint16 | °C |  |  |
| HKR1 Heizkurve Tag-Temperatur 3 | hkr1_heizkurve_tag_temperatur_3 | number | 2824 | holding | uint16 | °C |  |  |
| HKR1 Heizkurve Absenk-Temperatur | hkr1_heizkurve_absenk_temperatur | number | 2825 | holding | uint16 | °C |  |  |
| HKR1 Heizkurve Steilheit | hkr1_heizkurve_steilheit | number | 2826 | holding | uint16 |  | 0.01 |  |
| HKR2 Fix Vorlauf Tag-Temperatur | hkr2_fix_vorlauf_tag_temperatur | number | 3076 | holding | uint16 | °C |  | hkr2_enabled == true |
| HKR2 Fix Vorlauf Absenk-Temperatur | hkr2_fix_vorlauf_absenk_temperatur | number | 3077 | holding | uint16 | °C |  | hkr2_enabled == true |
| HKR2 Heizkurve Tag-Temperatur 1 | hkr2_heizkurve_tag_temperatur_1 | number | 3078 | holding | uint16 | °C |  | hkr2_enabled == true |
| HKR2 Heizkurve Tag-Temperatur 2 | hkr2_heizkurve_tag_temperatur_2 | number | 3079 | holding | uint16 | °C |  | hkr2_enabled == true |
| HKR2 Heizkurve Tag-Temperatur 3 | hkr2_heizkurve_tag_temperatur_3 | number | 3080 | holding | uint16 | °C |  | hkr2_enabled == true |
| HKR2 Heizkurve Absenk-Temperatur | hkr2_heizkurve_absenk_temperatur | number | 3081 | holding | uint16 | °C |  | hkr2_enabled == true |
| HKR2 Heizkurve Steilheit | hkr2_heizkurve_steilheit | number | 3082 | holding | uint16 |  | 0.01 | hkr2_enabled == true |
| HKR1 Warmwasser Vorrang | hkr1_warmwasser_vorrang | switch | 2817 | holding | uint16 |  |  |  |
| HKR2 Warmwasser Vorrang | hkr2_warmwasser_vorrang | switch | 3073 | holding | uint16 |  |  | hkr2_enabled == true |
| Warmwasser Nachheizung Start | warmwasser_nachheizung_start | switch | 2322 | holding | uint16 |  |  |  |
| HKR3 Betriebsart | hkr3_betriebsart | select | 3330 | holding | uint16 |  |  | hkr3_enabled == true |
| HKR3 Fix Vorlauf Tag-Temperatur | hkr3_fix_vorlauf_tag_temperatur | number | 3332 | holding | uint16 | °C |  | hkr3_enabled == true |
| HKR3 Fix Vorlauf Absenk-Temperatur | hkr3_fix_vorlauf_absenk_temperatur | number | 3333 | holding | uint16 | °C |  | hkr3_enabled == true |
| HKR3 Heizkurve Tag-Temperatur 1 | hkr3_heizkurve_tag_temperatur_1 | number | 3334 | holding | uint16 | °C |  | hkr3_enabled == true |
| HKR3 Heizkurve Tag-Temperatur 2 | hkr3_heizkurve_tag_temperatur_2 | number | 3335 | holding | uint16 | °C |  | hkr3_enabled == true |
| HKR3 Heizkurve Tag-Temperatur 3 | hkr3_heizkurve_tag_temperatur_3 | number | 3336 | holding | uint16 | °C |  | hkr3_enabled == true |
| HKR3 Heizkurve Absenk-Temperatur | hkr3_heizkurve_absenk_temperatur | number | 3337 | holding | uint16 | °C |  | hkr3_enabled == true |
| HKR3 Heizkurve Steilheit | hkr3_heizkurve_steilheit | number | 3338 | holding | uint16 |  | 0.01 | hkr3_enabled == true |
| HKR3 Warmwasser Vorrang | hkr3_warmwasser_vorrang | switch | 3329 | holding | uint16 |  |  | hkr3_enabled == true |

### Binary sensors

| Name | Unique ID | Address | Input | Data | Unit | Scale | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DigIn Fehler | digin_fehler | 33045 | input | uint16 |  |  |  |
| Zirkulationspumpe (A1) | zirkulationspumpe_a1 | 33280 | input | uint16 |  |  |  |
| Wärmepumpe Ladepumpe (A2) | warmepumpe_ladepumpe_a2 | 33281 | input | uint16 |  |  | heat_pump_enabled == true |
| HKR1 Pumpe (A3) | hkr1_pumpe_a3 | 33282 | input | uint16 |  |  |  |
| HKR2 Pumpe (A4) | hkr2_pumpe_a4 | 33283 | input | uint16 |  |  | hkr2_enabled == true |
| Ausgang A5 | ausgang_a5 | 33284 | input | uint16 |  |  | hkr3_enabled == true |
| Ausgang A6 | ausgang_a6 | 33285 | input | uint16 |  |  | hkr3_enabled == true |
| Ausgang A7 | ausgang_a7 | 33286 | input | uint16 |  |  | hkr3_enabled == true |
| HKR1 Mischer Heizkreis auf (A8) | hkr1_mischer_heizkreis_auf_a8 | 33287 | input | uint16 |  |  |  |
| HKR1 Mischer Heizkreis zu (A9) | hkr1_mischer_heizkreis_zu_a9 | 33288 | input | uint16 |  |  |  |
| HKR2 Mischer Heizkreis auf (A10) | hkr2_mischer_heizkreis_auf_a10 | 33289 | input | uint16 |  |  | hkr2_enabled == true |
| HKR2 Mischer Heizkreis zu (A11) | hkr2_mischer_heizkreis_zu_a11 | 33290 | input | uint16 |  |  | hkr2_enabled == true |
| Brennerstatus (A12) | brennerstatus_a12 | 33291 | input | uint16 |  |  |  |
| Wärmepumpe Heizstab Stufe 2 & 3 (A13) | warmepumpe_heizstab_stufe_2_3_a13 | 33292 | input | uint16 |  |  | heat_pump_enabled == true |
| Wärmepumpe Umschaltventil (A14) | warmepumpe_umschaltventil_a14 | 33293 | input | uint16 |  |  | heat_pump_enabled == true |
| Analog Ausgang 1 Status | analog_ausgang_1_status | 3840 | input | uint16 |  |  |  |
| Analog Ausgang 2 Status | analog_ausgang_2_status | 3845 | input | uint16 |  |  |  |
| Analog Ausgang 3 Status | analog_ausgang_3_status | 3850 | input | uint16 |  |  |  |
| Analog Ausgang 4 Status | analog_ausgang_4_status | 3855 | input | uint16 |  |  |  |
| Analog Ausgang 5 Status | analog_ausgang_5_status | 3860 | input | uint16 |  |  |  |
| Analog Ausgang 6 Status | analog_ausgang_6_status | 3865 | input | uint16 |  |  |  |

### Calculated sensors

| Name | Unique ID | Unit | Condition |
| --- | --- | --- | --- |
| Version SC3 | version_sc3 |  |  |
| Version NBG | version_nbg |  |  |
| Solarthermie Leistung | solarthermie_leistung | kW | solar_enabled == true |
| Solarkollektor Delta T | solarkollektor_delta_t | °C | solar_enabled == true |
| Heizkreis 1 Delta T | heizkreis_1_delta_t | °C |  |
| Heizkreis 2 Delta T | heizkreis_2_delta_t | °C | hkr2_enabled == true |
| Heizkreis 1 Leistung | heizkreis_1_leistung | kW |  |
| Heizkreis 2 Leistung | heizkreis_2_leistung | kW | hkr2_enabled == true |
| Solar Effizienz | solar_effizienz | % | solar_enabled == true |

## Additional information

<!-- mm-kept start -->
Heating-curve slope is at 2826, 3082, and 3338, scale 0.01. The PDF addresses 2832 and 3088 are not the live slope registers. Energy and power sit at 33536–33553. Analog PWM is at 33294–33299.
<!-- mm-kept end -->
