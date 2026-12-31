<p align="center"><img src="custom_components/day_night_shade/brand/icon.png" width="96" alt="Day Night Shade"></p>
<h1 align="center">Day Night Shade</h1>
<p align="center"><a href="README.zh-CN.md">中文说明</a></p>

Combine two independently positioned rails into one Home Assistant device. The cover controls exposed glass and blackout fabric. A companion select provides five presets. No vendor API, cloud account or dashboard card is required by this integration.

[Open in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=deepjia&repository=ha-day-night-shade&category=integration) · [Add integration](https://my.home-assistant.io/redirect/config_flow_start/?domain=day_night_shade)

<p align="center">
  <img src="docs/images/tilt.jpg" width="360" alt="Native Home Assistant cover dialog with tilt at 50%" />
  <img src="docs/images/presets.jpg" width="314" alt="Earlier preset menu with Half and half selected" />
</p>

The window is fully covered. The 50% tilt means equal parts day and night fabric. The **Mixed** preset defaults to this ratio. The menu shown is from v1.0.

## Before you install

Use only with a day fabric above a night fabric and **hardware that prevents the rails from crossing**. Both rails must accept cover.set_cover_position over the full window height. The bottom rail must report current_position. Commands are ordered but do not wait for the first motor to finish. Do not pair independent blinds or rails that require software collision protection. Check clearance before moving the shade.

## Install and pair

1. In HACS → Custom repositories (or Marketplace → Add by URL), add https://github.com/deepjia/ha-day-night-shade as **Integration** and download. Alternatively copy custom_components/day_night_shade into /config/custom_components/. Requires Home Assistant Core 2026.12.0 or later.
2. Restart Home Assistant. Open Settings → Devices & services → Add integration → Day Night Shade.
3. Select the divider first and the bottom rail second. Invert each axis only if that rail reports 100 at the sill. Select memory if the divider lacks reliable feedback. Set the Mixed shade percentage, Partial opening percentage and preset language. Setup sends no motion commands.
4. Check both values before operating. Use Configure to change the source IDs after a rename. Avoid controlling the two source covers as a group with the virtual cover.

## Upgrading from 1.0

**Half and half** becomes **Mixed** and **Vent** becomes **Partial**. Update option strings in automations. Your previous opening is preserved. Configure both percentages independently from 5 to 95. [Curtain Control Card 1.1+](https://github.com/deepjia/curtain-control-card) reads both targets from the mode selector.

## Controls

| Control | Meaning |
| --- | --- |
| Position | 0 covers the window, 100 exposes all glass |
| Tilt | 0 is day, 50 is half and half, 100 is night within the covered portion |
| Night / Mixed / Day | Cover the glass and set tilt to 100 / configured ratio (default 50) / 0 |
| Partial | Day fabric with a configurable opening (default 74%) |
| Fully open | Raise both rails and remember the mix |
| Custom | Status outside preset tolerances. Selecting it has no effect |

The divider target is opening + (100 − opening) × tilt / 100. Inputs within 350 ms are combined. Stop requires both rails to support it. When almost fully open, a single motor step can change the reported mix substantially.

**Memory mode** starts at 50% and saves the last accepted target. A remote move, interrupted command or motor fault can leave the estimate wrong. Check the physical shade and use the following action with the observed night percentage to recalibrate without motion. Replace the example ID.

```yaml
action: day_night_shade.calibrate
target:
  entity_id: cover.example_shade
data:
  shade: 50
```

Option values are stable until you change preset language. Use the native cover, voice, NSPanel or [Curtain Control Card](https://github.com/deepjia/curtain-control-card) in day/night mode with tilt inversion off. Remote access, latency and availability depend on the source integration.

## Development

Run `python3 -m unittest discover -s tests -v` for offline geometry and simulated controller tests. Verify source feedback and stop behavior on your own hardware.
