"""Where the most-used integrations belong (DL-246 clause 5).

The 200 integrations Home Assistant's public, opt-in usage statistics listed as most used on
2026-12-28, Home Assistant's own parts aside, with the place reviewed for each: for a device
in no Area that Home Assistant does not mark as a service. Integration names are public;
nothing here describes a real household.
"""

from __future__ import annotations

ROOM = (
    "androidtv androidtv_remote apple_tv asuswrt august blink bond braviatv broadlink brother "
    "bthome cast command_line cpuspeed daikin denonavr dlna_dmr ecobee ecovacs ecowitt "
    "esphome ezviz file flux_led freebox fritz fritzbox frontier_silicon fully_kiosk generic "
    "govee_ble govee_light_local gree harmony heos hikvision home_connect "
    "homeassistant_connect_zbt2 homeassistant_sky_connect homeassistant_yellow homekit "
    "homekit_controller homematicip_cloud hp_printer hue ibeacon icloud ifttt influxdb ios "
    "ipp knx lg_thinq lifx linkplay local_file local_ip lutron_caseta matter melcloud miele "
    "mjpeg modbus mqtt nanoleaf nest netatmo nmap_tracker onkyo onvif otbr overkiz philips_js "
    "pi_hole playstation_network private_ble_device prometheus qnap rachio raspberry_pi "
    "reolink rest rest_command ring roborock roku roomba rpi_power samsungtv scrape sensibo "
    "shelly smartthings smlight sonos soundtouch sql switchbot switchbot_cloud synology_dsm "
    "systemmonitor tado tailscale tasmota thread tplink tradfri tuya twinkly unifi "
    "unifiprotect upnp vesync vicare webostv wemo wiim wiz wled xbox xiaomi_ble xiaomi_miio "
    "yale yamaha_musiccast yeelight zha zwave_js"
).split()

HOME = (
    "adguard buienradar cert_expiry co2signal dlna_dms dnsip dsmr dwd_weather_warnings "
    "enphase_envoy forecast_solar fronius github glances google_drive growatt_server "
    "homewizard jellyfin kodi litterrobot met meteo_france music_assistant nina nordpool nut "
    "nws octoprint open_meteo openweathermap plex proxmoxve radarr radio_browser renault sma "
    "solaredge sonarr speedtestdotnet spotify tankerkoenig tesla_fleet tesla_wall_connector "
    "tibber uptime_kuma vlc_telnet wake_on_lan waqi waze_travel_time"
).split()

PERSON = (
    "alexa_devices anthropic bring caldav google google_assistant_sdk "
    "google_generative_ai_conversation google_translate holiday html5 local_calendar "
    "local_todo mcp mcp_server nfandroidtv ollama onedrive openai_conversation oralb pushover "
    "remote_calendar smtp telegram_bot withings wyoming"
).split()
