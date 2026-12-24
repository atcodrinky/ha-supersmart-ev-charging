"""Constants for SuperSmart EV Charging integration – aligned with YAML automations."""

DOMAIN = "supersmart_ev_charging"

CONF_INSTANCE_NAME = "instance_name"
CONF_INITIAL_USER_SOC_TARGET = "initial_user_soc_target"
CONF_INITIAL_VEHICLE_SOC_TARGET = "initial_vehicle_soc_target"
CONF_ALLOW_CHARGING_WITHOUT_SOC = "allow_charging_without_soc"
CONF_DEPARTURE_ENABLED = "departure_enabled"
CONF_DEPARTURE_RESET_ON_UNPLUG = "departure_reset_on_unplug"
CONF_DEPARTURE_MAXIMIZE_OFFPEAK = "departure_maximize_offpeak"
CONF_DEPARTURE_SAFETY_MARGIN_MIN = "departure_safety_margin_min"
CONF_DEPARTURE_CHARGING_EFFICIENCY = "departure_charging_efficiency"
CONF_DEPARTURE_RISK_NOTIFICATIONS = "departure_risk_notifications"
CONF_DEPARTURE_RISK_DELAY_MIN = "departure_risk_delay_min"
CONF_DEPARTURE_RECOVERY_NOTIFICATIONS = "departure_recovery_notifications"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"

# ── Config entry keys ──────────────────────────────────────────────────────────

# Wallbox MQTT
CONF_MQTT_TOPIC_SET_CURRENT    = "mqtt_topic_set_current"
CONF_MQTT_TOPIC_SET_MODE       = "mqtt_topic_set_mode"
# Authorize / Revoke sono BUTTON PRESS su Silla Prism, non topic MQTT separati
CONF_MQTT_TOPIC_AUTHORIZE      = "mqtt_topic_authorize"   # kept for generic wallboxes
CONF_MQTT_TOPIC_REVOKE         = "mqtt_topic_revoke"      # kept for generic wallboxes
CONF_MQTT_PAYLOAD_MODE_SOLAR   = "mqtt_payload_mode_solar"
CONF_MQTT_PAYLOAD_MODE_NORMAL  = "mqtt_payload_mode_normal"
CONF_MQTT_PAYLOAD_MODE_PAUSE   = "mqtt_payload_mode_pause"
CONF_MQTT_ENABLED              = "mqtt_enabled"

# Telemetria energia Silla Prism (replica "Prism - Invio Dati Energia")
CONF_ENERGY_PUBLISH_ENABLED    = "energy_publish_enabled"
CONF_MQTT_TOPIC_POWER_GRID     = "mqtt_topic_power_grid"
CONF_MQTT_TOPIC_POWER_SOLAR    = "mqtt_topic_power_solar"
CONF_MQTT_TOPIC_POWER_HOUSE    = "mqtt_topic_power_house"

# Notifiche. CONF_NOTIFY_SERVICE resta supportato per migrare le installazioni
# create prima del selettore multiplo.
CONF_NOTIFY_SERVICE            = "notify_service"
CONF_NOTIFY_SERVICES           = "notify_services"
CONF_NOTIFICATIONS_ENABLED     = "notifications_enabled"
CONF_NOTIFICATION_LANGUAGE     = "notification_language"
CONF_NOTIFICATION_CUSTOMIZE    = "notification_customize"
CONF_NOTIFY_START_TITLE        = "notify_start_title"
CONF_NOTIFY_START_MESSAGE      = "notify_start_message"
CONF_NOTIFY_STOP_TITLE         = "notify_stop_title"
CONF_NOTIFY_STOP_MESSAGE       = "notify_stop_message"
CONF_WALLBOX_MODE_ENTITY       = "wallbox_mode_entity"

# Companion App Live Activity (iOS) / Live Update (Android).  These options
# are deliberately independent from the standard start/stop notifications so
# users can target a single phone without changing their existing recipients.
CONF_LIVE_ACTIVITY_ENABLED       = "live_activity_enabled"
CONF_LIVE_ACTIVITY_SERVICES      = "live_activity_services"
CONF_LIVE_ACTIVITY_TITLE         = "live_activity_title"
CONF_LIVE_ACTIVITY_DASHBOARD_URL = "live_activity_dashboard_url"
CONF_LIVE_ACTIVITY_UPDATE_MODE   = "live_activity_update_mode"
CONF_LIVE_ACTIVITY_SOC_STEP      = "live_activity_soc_step"
CONF_LIVE_ACTIVITY_END_BEHAVIOR  = "live_activity_end_behavior"
CONF_LIVE_ACTIVITY_CLEAR_MINUTES = "live_activity_clear_minutes"
CONF_LIVE_ACTIVITY_CUSTOMIZE     = "live_activity_customize"
CONF_LIVE_MESSAGE_PV             = "live_message_pv"
CONF_LIVE_MESSAGE_NIGHT          = "live_message_night"
CONF_LIVE_MESSAGE_FORCE          = "live_message_force"
CONF_LIVE_MESSAGE_DEPARTURE      = "live_message_departure"
CONF_LIVE_MESSAGE_UNKNOWN        = "live_message_unknown"
CONF_LIVE_MESSAGE_NO_SOC         = "live_message_no_soc"
CONF_LIVE_CRITICAL_TEXT          = "live_critical_text"
CONF_LIVE_STOP_NONE              = "live_stop_none"
CONF_LIVE_STOP_MASTER            = "live_stop_master"
CONF_LIVE_STOP_VEHICLE_TARGET    = "live_stop_vehicle_target"
CONF_LIVE_STOP_USER_TARGET       = "live_stop_user_target"
CONF_LIVE_STOP_LOW_POWER         = "live_stop_low_power"
CONF_LIVE_STOP_PV_LOST           = "live_stop_pv_lost"
CONF_LIVE_STOP_OFFPEAK_ENDED     = "live_stop_offpeak_ended"
CONF_LIVE_STOP_EXTERNAL          = "live_stop_external"
CONF_LIVE_STOP_MANUAL            = "live_stop_manual"

LIVE_CHARGING_TEMPLATE_KEYS = (
    CONF_LIVE_MESSAGE_PV,
    CONF_LIVE_MESSAGE_NIGHT,
    CONF_LIVE_MESSAGE_FORCE,
    CONF_LIVE_MESSAGE_DEPARTURE,
    CONF_LIVE_MESSAGE_UNKNOWN,
    CONF_LIVE_MESSAGE_NO_SOC,
    CONF_LIVE_CRITICAL_TEXT,
)
LIVE_STOP_TEMPLATE_KEYS = (
    CONF_LIVE_STOP_NONE,
    CONF_LIVE_STOP_MASTER,
    CONF_LIVE_STOP_VEHICLE_TARGET,
    CONF_LIVE_STOP_USER_TARGET,
    CONF_LIVE_STOP_LOW_POWER,
    CONF_LIVE_STOP_PV_LOST,
    CONF_LIVE_STOP_OFFPEAK_ENDED,
    CONF_LIVE_STOP_EXTERNAL,
    CONF_LIVE_STOP_MANUAL,
)

DEFAULT_LIVE_ACTIVITY_SOC_STEP = 5
LIVE_ACTIVITY_UPDATE_PROGRESS = "progress"
LIVE_ACTIVITY_UPDATE_EVENTS_ONLY = "events_only"
LIVE_ACTIVITY_MIN_UPDATE_SECONDS = 300
LIVE_ACTIVITY_END_SHIFT_MINUTES = 15
LIVE_ACTIVITY_START_DELAY_SECONDS = 10
DEFAULT_LIVE_ACTIVITY_CLEAR_MINUTES = 60
LIVE_ACTIVITY_END_MANUAL = "manual"
LIVE_ACTIVITY_END_IMMEDIATE = "immediate"
LIVE_ACTIVITY_END_AUTOMATIC = "automatic"

NOTIFICATION_LANGUAGE_AUTO = "auto"
NOTIFICATION_LANGUAGE_IT   = "it"
NOTIFICATION_LANGUAGE_EN   = "en"

# Silla Prism button entities (used for auth/revoke via HA button.press)
CONF_BUTTON_AUTHORIZE_ENTITY   = "button_authorize_entity"
CONF_BUTTON_REVOKE_ENTITY      = "button_revoke_entity"

# Vehicle entities
CONF_VEHICLE_SOC_ENTITY          = "vehicle_soc_entity"
CONF_VEHICLE_CHARGE_LIMIT_ENTITY = "vehicle_charge_limit_entity"
CONF_VEHICLE_CONNECTED_ENTITY    = "vehicle_connected_entity"

# Wallbox entities
CONF_WALLBOX_STATE_ENTITY   = "wallbox_state_entity"   # sensor.silla_prism_stato_wallbox
CONF_WALLBOX_POWER_ENTITY   = "wallbox_power_entity"
CONF_WALLBOX_VOLTAGE_ENTITY = "wallbox_voltage_entity"

# Energy entities
CONF_GRID_POWER_ENTITY     = "grid_power_entity"       # sensor.rete_power (+ = import, - = export)
# sensor.fotovoltaico_power – OBBLIGATORIO.
# Serve per calcolare potenza_istantanea quando CONF_TOTAL_POWER_ENTITY non è configurato:
#   potenza_istantanea = rete_power + fotovoltaico_power
# (replica esatta del template HA sensor.potenza_istantanea)
CONF_PV_POWER_ENTITY       = "pv_power_entity"         # sensor.fotovoltaico_power
# sensor.potenza_istantanea – OPZIONALE.
# Se configurato viene letto direttamente dal sensore template.
# Se omesso, viene calcolato internamente con la stessa formula:
#   {{ (states('sensor.rete_power')|float(0) + states('sensor.fotovoltaico_power')|float(0)) | round(0) }}
CONF_TOTAL_POWER_ENTITY    = "total_power_entity"      # sensor.potenza_istantanea (opzionale)

# Tariff entity (sensor.pun_fascia_corrente)
CONF_TARIFF_ENTITY        = "tariff_entity"
CONF_TARIFF_OFFPEAK_VALUE = "tariff_offpeak_value"     # "F3"
CONF_TARIFF_ENABLED       = "tariff_enabled"

# Power / capacity
CONF_CONTRACT_POWER_W     = "contract_power_w"
CONF_BATTERY_CAPACITY_KWH = "battery_capacity_kwh"

# ── Defaults ───────────────────────────────────────────────────────────────────
DEFAULT_CONTRACT_POWER_W     = 5700       # input_number.limite_potenza_contratto_w
DEFAULT_BATTERY_CAPACITY_KWH = 60.0
DEFAULT_ALLOWED_IMPORT_W     = 200        # input_number.limite_import_permesso
MIN_ALLOWED_IMPORT_W         = -500       # margine massimo di esportazione FV
MAX_ALLOWED_IMPORT_W         = 500        # import massimo tollerato in FV
DEFAULT_SAFETY_MARGIN_W      = 0          # la YAML non usa un margine fisso separato

DEFAULT_NIGHT_POWER_LIMIT_W  = 3000       # input_number.ev_limite_notturno_w
DEFAULT_USER_SOC_TARGET      = 50         # input_number.limite_batteria_manuale
DEFAULT_VEHICLE_SOC_TARGET   = 80         # input_number.limite_batteria_auto
DEFAULT_DEPARTURE_SAFETY_MARGIN_MIN = 30
DEFAULT_DEPARTURE_CHARGING_EFFICIENCY = 90
DEFAULT_DEPARTURE_RISK_DELAY_MIN = 10
DEFAULT_DEPARTURE_MAXIMIZE_OFFPEAK = True
DEPARTURE_RISK_CONFIRM_SECONDS = 300
DEPARTURE_LOAD_AVERAGE_MINUTES = 5
DEPARTURE_LATER_STABILITY_SECONDS = 300
DEPARTURE_START_TOLERANCE_SECONDS = 60

# ── Charging current limits ────────────────────────────────────────────────────
DEFAULT_MIN_CHARGE_CURRENT_A = 6          # minimo assoluto IEC 61851
DEFAULT_MAX_CHARGE_CURRENT_A = 25         # controller FV: YAML usa [amp, 25] | min
DEFAULT_MAX_LOAD_CURRENT_A   = 32         # FORZA/notte: YAML usa [amp, 32] | min

# ── PV surplus soglie – REPLICANO ESATTAMENTE LE YAML ─────────────────────────
# Surplus FV: start se amp_new_raw >= 7 per 30 s (trigger template con for:30s)
DEFAULT_PV_START_CURRENT_A   = 7          # soglia avvio FV
# Surplus FV: stop soft se amp_new_raw < 5.5 per 60 s
DEFAULT_PV_STOP_CURRENT_A    = 5.5        # soglia stop FV  ← era 6, SBAGLIATO
# Igiene controller: spegne ev_solar_controller_active se surplus < 7A per 60 s
DEFAULT_FV_HYGIENE_CURRENT_A = 7          # soglia igiene controller FV

# Cicli di conferma (il coordinatore gira ogni 30 s, come il trigger template)
# start: il trigger YAML ha for:30s → 1 ciclo confermato
DEFAULT_PV_START_CONFIRM_CYCLES = 1
# stop:  il trigger YAML ha for:60s → 2 cicli da 30 s
DEFAULT_PV_STOP_CONFIRM_CYCLES  = 2

# ── Default MQTT topics (Silla Prism) ─────────────────────────────────────────
DEFAULT_MQTT_TOPIC_SET_CURRENT   = "prism/1/command/set_current_limit"
DEFAULT_MQTT_TOPIC_SET_MODE      = "prism/1/command/set_mode"
# Per wallbox generici (senza button entities in HA)
DEFAULT_MQTT_TOPIC_AUTHORIZE     = "wallbox/command/authorize"
DEFAULT_MQTT_TOPIC_REVOKE        = "wallbox/command/revoke"

# Mode payloads Silla Prism
DEFAULT_MQTT_PAYLOAD_MODE_SOLAR  = "1"    # prism mode 1 = solar
DEFAULT_MQTT_PAYLOAD_MODE_NORMAL = "2"    # prism mode 2 = normal/grid
DEFAULT_MQTT_PAYLOAD_MODE_PAUSE  = "3"    # prism mode 3 = pausa/revoca

DEFAULT_MQTT_TOPIC_POWER_GRID    = "prism/energy_data/power_grid"
DEFAULT_MQTT_TOPIC_POWER_SOLAR   = "prism/energy_data/power_solar"
DEFAULT_MQTT_TOPIC_POWER_HOUSE   = "prism/energy_data/power_house"

DEFAULT_TARIFF_OFFPEAK_VALUE     = "F3"

# ── Wallbox state values (sensor.silla_prism_stato_wallbox) ───────────────────
WB_STATE_IDLE     = "idle"
WB_STATE_WAITING  = "waiting"
WB_STATE_PAUSE    = "pause"
WB_STATE_CHARGING = "charging"
WB_STATES_READY   = {WB_STATE_WAITING, WB_STATE_PAUSE}  # pronti a ricevere auth

# ── Charging modes (interni al coordinator) ────────────────────────────────────
CHARGING_MODE_IDLE        = "idle"
CHARGING_MODE_PV_SURPLUS  = "pv_surplus"
CHARGING_MODE_NIGHT       = "night"
CHARGING_MODE_FORCE       = "force"
CHARGING_MODE_DEPARTURE   = "scheduled_departure"
CHARGING_MODE_MASTER_STOP = "master_stop"

CHARGING_MODES = [
    CHARGING_MODE_IDLE,
    CHARGING_MODE_PV_SURPLUS,
    CHARGING_MODE_NIGHT,
    CHARGING_MODE_FORCE,
    CHARGING_MODE_DEPARTURE,
    CHARGING_MODE_MASTER_STOP,
]

DEPARTURE_STATUS_DISABLED = "disabled"
DEPARTURE_STATUS_NOT_SCHEDULED = "not_scheduled"
DEPARTURE_STATUS_EXPIRED = "expired"
DEPARTURE_STATUS_DISCONNECTED = "vehicle_not_connected"
DEPARTURE_STATUS_WAITING = "waiting"
DEPARTURE_STATUS_OPPORTUNISTIC = "charging_opportunistically"
DEPARTURE_STATUS_CHARGING = "charging_for_departure"
DEPARTURE_STATUS_READY = "ready"
DEPARTURE_STATUS_AT_RISK = "at_risk"
DEPARTURE_STATUS_SOC_UNAVAILABLE = "soc_unavailable"

DEPARTURE_STATUSES = [
    DEPARTURE_STATUS_DISABLED,
    DEPARTURE_STATUS_NOT_SCHEDULED,
    DEPARTURE_STATUS_EXPIRED,
    DEPARTURE_STATUS_DISCONNECTED,
    DEPARTURE_STATUS_WAITING,
    DEPARTURE_STATUS_OPPORTUNISTIC,
    DEPARTURE_STATUS_CHARGING,
    DEPARTURE_STATUS_READY,
    DEPARTURE_STATUS_AT_RISK,
    DEPARTURE_STATUS_SOC_UNAVAILABLE,
]

VEHICLE_DATA_AVAILABLE = "available"
VEHICLE_DATA_SOC_UNAVAILABLE_BLOCKED = "soc_unavailable_blocked"
VEHICLE_DATA_SOC_UNAVAILABLE_VEHICLE_CONTROL = (
    "soc_unavailable_vehicle_control"
)

VEHICLE_DATA_STATES = [
    VEHICLE_DATA_AVAILABLE,
    VEHICLE_DATA_SOC_UNAVAILABLE_BLOCKED,
    VEHICLE_DATA_SOC_UNAVAILABLE_VEHICLE_CONTROL,
]

STOP_REASON_NONE = "none"
STOP_REASON_MASTER_STOP = "master_stop"
STOP_REASON_VEHICLE_TARGET = "vehicle_target_reached"
STOP_REASON_USER_TARGET = "user_target_reached"
STOP_REASON_LOW_POWER = "low_power_margin"
STOP_REASON_PV_LOST = "pv_surplus_lost"
STOP_REASON_OFFPEAK_ENDED = "offpeak_ended"
STOP_REASON_EXTERNAL = "wallbox_stopped"
STOP_REASON_MANUAL = "manual_stop"

STOP_REASONS = [
    STOP_REASON_NONE,
    STOP_REASON_MASTER_STOP,
    STOP_REASON_VEHICLE_TARGET,
    STOP_REASON_USER_TARGET,
    STOP_REASON_LOW_POWER,
    STOP_REASON_PV_LOST,
    STOP_REASON_OFFPEAK_ENDED,
    STOP_REASON_EXTERNAL,
    STOP_REASON_MANUAL,
]

# ── Entity unique-ID suffixes ──────────────────────────────────────────────────
SENSOR_CHARGING_MODE          = "charging_mode"
SENSOR_PV_SURPLUS             = "pv_surplus"
SENSOR_TARGET_SOC             = "target_soc"
SENSOR_TIME_REMAINING         = "time_remaining"
SENSOR_CHARGE_END_TIME        = "charge_end_time"
SENSOR_WALLBOX_CURRENT_TARGET = "wallbox_current_target"
SENSOR_WALLBOX_CURRENT_ACTUAL = "wallbox_current_actual"
SENSOR_LAST_STOP_REASON       = "last_stop_reason"
SENSOR_VEHICLE_DATA_STATUS    = "vehicle_data_status"
SENSOR_DEPARTURE_STATUS       = "departure_status"
SENSOR_SCHEDULED_START        = "scheduled_start"

SWITCH_MASTER_STOP      = "master_stop"
SWITCH_FORCE_CHARGE     = "force_charge"
SWITCH_SOLAR_CONTROLLER = "solar_controller"
SWITCH_NIGHT_CHARGING   = "night_charging"
SWITCH_DEPARTURE        = "scheduled_departure"

DATETIME_DEPARTURE_TIME = "departure_time"
DATETIME_DEPARTURE_DRAFT = "departure_time_draft"

BUTTON_CONFIRM_DEPARTURE = "confirm_departure_time"
BUTTON_CANCEL_DEPARTURE = "cancel_departure_time_edit"

NUMBER_USER_SOC_TARGET    = "user_soc_target"
NUMBER_VEHICLE_SOC_TARGET = "vehicle_soc_target"
NUMBER_CONTRACT_POWER     = "contract_power"
NUMBER_ALLOWED_IMPORT     = "allowed_import"
NUMBER_NIGHT_POWER_LIMIT  = "night_power_limit"
NUMBER_BATTERY_CAPACITY   = "battery_capacity"
