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

# The community (HACS) integrations among the 130 most used in the same statistics on
# 2026-12-29 whose manifest could be read, by what that manifest declared that day: its
# primary category ("" for none) and its integration type.
COMMUNITY: dict[tuple[str, str | None], list[str]] = {
    ("", "device"): (
        "bermuda better_thermostat hikvision_next landroid_cloud midea_ac_lan "
        "philips_airpurifier_coap samsungtv_smart sigen solarman tapo versatile_thermostat"
    ).split(),
    ("", "hub"): (
        "bhyve eufy_security evcc_intg fusion_solar homematicip_local kia_uvo meross_lan "
        "mypyllant navimow panasonic_cc smartthinq_sensors waste_collection_schedule "
        "xiaomi_home xtend_tuya"
    ).split(),
    ("", "service"): (
        "afvalbeheer chime_tts extended_openai_conversation llmvision mass_queue neonplan3d "
        "network_scanner open_meteo_solar_forecast pirateweather spook spotcast uix"
    ).split(),
    ("", None): (
        "adaptive_lighting alarmo alexa_media auto_backup bambu_lab ble_monitor browser_mod "
        "bubble_card_tools custom_icons dahua dreo dwains_dashboard dwd_pollenflug "
        "dwd_weather dyson_local ecoflow_cloud energidataservice epex_spot f1_sensor "
        "flightradar24 frigate govee ha_washdata hacs haghs home_connect_alt hon huawei_solar "
        "icloud3 localthings localtuya material_symbols meross_cloud moonraker nordpool ocpp "
        "octopus_energy presence_simulation pyscript scheduler sonoff tapo_control "
        "teamtracker tesla_custom tplink_router watchman webrtc wyzeapi "
        "xiaomi_cloud_map_extractor xiaomi_gateway3 xiaomi_miot yandex_smart_home "
        "yandex_station zendure_ha"
    ).split(),
    ("ai_voice", None): "ha_mcp_tools".split(),
    ("ai_voice.voice_assistants", None): "google_home".split(),
    ("appliances_cleaning", "device"): "homeconnect_ws".split(),
    ("appliances_cleaning", "hub"): "connectlife".split(),
    ("appliances_cleaning.cleaning", None): "dreame_vacuum".split(),
    ("climate", None): "midea_ac".split(),
    ("climate.air_purifiers_humidifiers", "hub"): "daikin_onecta".split(),
    ("climate.thermostats_heating", None): "ariston".split(),
    ("computers_network", "device"): "hass_agent".split(),
    ("computers_network.monitoring", None): "proxmoxve_custom".split(),
    ("computers_network.routers_network", "hub"): "asusrouter tplink_deco".split(),
    ("energy", "hub"): "anker_solix".split(),
    ("energy.ev_charging", "hub"): "easee myenergi".split(),
    ("energy.solar_batteries", "hub"): "solaredge_modbus_multi solax_modbus".split(),
    ("energy.solar_batteries", "service"): "solcast_solar".split(),
    ("garden_plants", "device"): "gardena_smart_system mammotion".split(),
    ("garden_plants", None): "openplantbook".split(),
    ("health_wellbeing", "service"): "garmin_connect".split(),
    ("helpers", "service"): "battery_notes".split(),
    ("helpers.calculate_value", None): "powercalc thermal_comfort".split(),
    ("hubs_protocols.smart_home_hubs", "hub"): "remote_homeassistant".split(),
    ("hubs_protocols.wireless_protocols", None): "zha_toolkit".split(),
    ("other_ecosystems", None): "nodered".split(),
    ("vehicles_transport.cars_evs", "hub"): "mbapi2020 vag_connect".split(),
    ("weather_alerts", None): "blitzortung".split(),
    ("weather_alerts.forecasts", "service"): "bureau_of_meteorology".split(),
}

# Those that start under Rooms although they serve the Home or a Person: they declare no
# category, and their devices are not marked as services. A device in an Area is its Room's
# either way, and the household can choose another place (DL-247).
COMMUNITY_STARTS_IN_ROOMS = (
    "ecoflow_cloud energidataservice evcc_intg flightradar24 fusion_solar huawei_solar icloud3 "
    "kia_uvo nordpool ocpp sigen solarman teamtracker tesla_custom zendure_ha"
).split()
