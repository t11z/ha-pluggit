# Ventilation dashboard

![Ventilation dashboard](../docs/dashboard.png)

A ready-made dashboard for the Pluggit integration. It uses only cards that ship
with Home Assistant; no custom cards are needed.

| Language of your Home Assistant | Dashboard | Template sensors |
| --- | --- | --- |
| English | [en/dashboard.yaml](en/dashboard.yaml) | [en/templates.yaml](en/templates.yaml) |
| German | [de/dashboard.yaml](de/dashboard.yaml) | [de/templates.yaml](de/templates.yaml) |

Home Assistant names entity IDs in the language it runs in when the integration
is set up, so pick the files that match. If you renamed entities, adjust the IDs.

## Setup

1. **Enable the optional sensors.** Under **Settings → Devices & services →
   Pluggit**, enable *filter change interval*, *preheater duty cycle* and both
   *bypass temperatures*. They are disabled by default.
2. **Add the template sensors.** Copy the content of `templates.yaml` into your
   `configuration.yaml` (or a package) and restart Home Assistant. They compute:
   - **Heat recovery efficiency** (exhaust side):
     (extract − exhaust) / (extract − outdoor)
   - **Supply side efficiency**: (supply − outdoor) / (extract − outdoor). This
     value depends a lot on where the supply air sensor sits and is often lower.
   - **Supply air temperature gain**: supply − outdoor.

   Both efficiencies are only calculated while the bypass is closed and the
   extract air is more than 5 °C warmer than the outdoor air.
3. **Create the dashboard.** Go to **Settings → Dashboards → Add dashboard →
   New dashboard from scratch**, open it, choose **Edit dashboard**, then
   **⋮ → Raw configuration editor**, replace the content with `dashboard.yaml`
   and save.

The dashboard needs a wide screen for its four columns; on smaller screens the
sections stack.
