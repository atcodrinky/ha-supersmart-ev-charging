"""Coordinator for SuperSmart EV Charging – logica replicata dalle automazioni YAML Silla Prism."""
from __future__ import annotations

import asyncio
import logging
import math
from collections import deque
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .calculations import (
    active_soc_target,
    balanced_current,
    charging_time_minutes,
    clamp_voltage,
    night_charge_should_stop,
    pv_current_values,
    scheduled_departure_plan,
    departure_current,
    scheduled_departure_should_override,
    departure_draft_is_valid,
    departure_aware_night_target,
    stabilize_departure_start,
    soc_below_target,
    soc_target_reached,
    wallbox_current_from_power,
    wallbox_reports_solar_charging,
)

from .const import (
    DOMAIN,
    CONF_CONTRACT_POWER_W,
    CONF_BATTERY_CAPACITY_KWH,
    CONF_VEHICLE_SOC_ENTITY,
    CONF_VEHICLE_CHARGE_LIMIT_ENTITY,
    CONF_VEHICLE_CONNECTED_ENTITY,
    CONF_WALLBOX_STATE_ENTITY,
    CONF_WALLBOX_POWER_ENTITY,
    CONF_WALLBOX_VOLTAGE_ENTITY,
    CONF_GRID_POWER_ENTITY,
    CONF_TOTAL_POWER_ENTITY,
    CONF_PV_POWER_ENTITY,
    CONF_TARIFF_ENTITY,
    CONF_TARIFF_OFFPEAK_VALUE,
    CONF_TARIFF_ENABLED,
    CONF_MQTT_ENABLED,
    CONF_MQTT_TOPIC_SET_CURRENT,
    CONF_MQTT_TOPIC_SET_MODE,
    CONF_MQTT_TOPIC_AUTHORIZE,
    CONF_MQTT_TOPIC_REVOKE,
    CONF_MQTT_PAYLOAD_MODE_SOLAR,
    CONF_MQTT_PAYLOAD_MODE_NORMAL,
    CONF_MQTT_PAYLOAD_MODE_PAUSE,
    CONF_BUTTON_AUTHORIZE_ENTITY,
    CONF_BUTTON_REVOKE_ENTITY,
    CONF_ENERGY_PUBLISH_ENABLED,
    CONF_MQTT_TOPIC_POWER_GRID,
    CONF_MQTT_TOPIC_POWER_SOLAR,
    CONF_MQTT_TOPIC_POWER_HOUSE,
    CONF_NOTIFY_SERVICE,
    CONF_NOTIFY_SERVICES,
    CONF_NOTIFICATIONS_ENABLED,
    CONF_NOTIFICATION_LANGUAGE,
    CONF_NOTIFICATION_CUSTOMIZE,
    CONF_NOTIFY_START_TITLE,
    CONF_NOTIFY_START_MESSAGE,
    CONF_NOTIFY_STOP_TITLE,
    CONF_NOTIFY_STOP_MESSAGE,
    CONF_LIVE_ACTIVITY_ENABLED,
    CONF_LIVE_ACTIVITY_SERVICES,
    CONF_LIVE_ACTIVITY_TITLE,
    CONF_LIVE_ACTIVITY_DASHBOARD_URL,
    CONF_LIVE_ACTIVITY_UPDATE_MODE,
    CONF_LIVE_ACTIVITY_SOC_STEP,
    CONF_LIVE_ACTIVITY_END_BEHAVIOR,
    CONF_LIVE_ACTIVITY_CLEAR_MINUTES,
    CONF_LIVE_ACTIVITY_CUSTOMIZE,
    CONF_LIVE_CRITICAL_TEXT,
    CONF_LIVE_MESSAGE_FORCE,
    CONF_LIVE_MESSAGE_DEPARTURE,
    CONF_LIVE_MESSAGE_NIGHT,
    CONF_LIVE_MESSAGE_NO_SOC,
    CONF_LIVE_MESSAGE_PV,
    CONF_LIVE_MESSAGE_UNKNOWN,
    CONF_LIVE_STOP_EXTERNAL,
    CONF_LIVE_STOP_LOW_POWER,
    CONF_LIVE_STOP_MANUAL,
    CONF_LIVE_STOP_MASTER,
    CONF_LIVE_STOP_NONE,
    CONF_LIVE_STOP_PV_LOST,
    CONF_LIVE_STOP_OFFPEAK_ENDED,
    CONF_LIVE_STOP_USER_TARGET,
    CONF_LIVE_STOP_VEHICLE_TARGET,
    LIVE_CHARGING_TEMPLATE_KEYS,
    LIVE_STOP_TEMPLATE_KEYS,
    CONF_WALLBOX_MODE_ENTITY,
    CONF_INITIAL_USER_SOC_TARGET,
    CONF_INITIAL_VEHICLE_SOC_TARGET,
    CONF_ALLOW_CHARGING_WITHOUT_SOC,
    CONF_DEPARTURE_ENABLED,
    CONF_DEPARTURE_RESET_ON_UNPLUG,
    CONF_DEPARTURE_MAXIMIZE_OFFPEAK,
    CONF_DEPARTURE_SAFETY_MARGIN_MIN,
    CONF_DEPARTURE_CHARGING_EFFICIENCY,
    CONF_DEPARTURE_RISK_NOTIFICATIONS,
    CONF_DEPARTURE_RISK_DELAY_MIN,
    CONF_DEPARTURE_RECOVERY_NOTIFICATIONS,
    DEFAULT_CONTRACT_POWER_W,
    DEFAULT_BATTERY_CAPACITY_KWH,
    DEFAULT_ALLOWED_IMPORT_W,
    MIN_ALLOWED_IMPORT_W,
    MAX_ALLOWED_IMPORT_W,
    DEFAULT_MIN_CHARGE_CURRENT_A,
    DEFAULT_MAX_CHARGE_CURRENT_A,
    DEFAULT_MAX_LOAD_CURRENT_A,
    DEFAULT_NIGHT_POWER_LIMIT_W,
    DEFAULT_USER_SOC_TARGET,
    DEFAULT_VEHICLE_SOC_TARGET,
    DEFAULT_TARIFF_OFFPEAK_VALUE,
    DEFAULT_PV_START_CURRENT_A,
    DEFAULT_PV_STOP_CURRENT_A,
    DEFAULT_FV_HYGIENE_CURRENT_A,
    DEFAULT_PV_STOP_CONFIRM_CYCLES,
    DEFAULT_PV_START_CONFIRM_CYCLES,
    DEFAULT_LIVE_ACTIVITY_SOC_STEP,
    DEFAULT_LIVE_ACTIVITY_CLEAR_MINUTES,
    DEFAULT_DEPARTURE_SAFETY_MARGIN_MIN,
    DEFAULT_DEPARTURE_CHARGING_EFFICIENCY,
    DEFAULT_DEPARTURE_RISK_DELAY_MIN,
    DEFAULT_DEPARTURE_MAXIMIZE_OFFPEAK,
    DEPARTURE_RISK_CONFIRM_SECONDS,
    DEPARTURE_LOAD_AVERAGE_MINUTES,
    DEPARTURE_LATER_STABILITY_SECONDS,
    DEPARTURE_START_TOLERANCE_SECONDS,
    LIVE_ACTIVITY_UPDATE_PROGRESS,
    LIVE_ACTIVITY_UPDATE_EVENTS_ONLY,
    LIVE_ACTIVITY_MIN_UPDATE_SECONDS,
    LIVE_ACTIVITY_END_SHIFT_MINUTES,
    LIVE_ACTIVITY_START_DELAY_SECONDS,
    LIVE_ACTIVITY_END_AUTOMATIC,
    LIVE_ACTIVITY_END_IMMEDIATE,
    DEFAULT_MQTT_TOPIC_POWER_GRID,
    DEFAULT_MQTT_TOPIC_POWER_SOLAR,
    DEFAULT_MQTT_TOPIC_POWER_HOUSE,
    WB_STATE_CHARGING,
    WB_STATE_IDLE,
    WB_STATE_WAITING,
    WB_STATES_READY,
    CHARGING_MODE_IDLE,
    CHARGING_MODE_PV_SURPLUS,
    CHARGING_MODE_NIGHT,
    CHARGING_MODE_FORCE,
    CHARGING_MODE_DEPARTURE,
    CHARGING_MODE_MASTER_STOP,
    STOP_REASON_NONE,
    STOP_REASON_MASTER_STOP,
    STOP_REASON_VEHICLE_TARGET,
    STOP_REASON_USER_TARGET,
    STOP_REASON_LOW_POWER,
    STOP_REASON_PV_LOST,
    STOP_REASON_OFFPEAK_ENDED,
    STOP_REASON_EXTERNAL,
    STOP_REASON_MANUAL,
    NOTIFICATION_LANGUAGE_AUTO,
    VEHICLE_DATA_AVAILABLE,
    VEHICLE_DATA_SOC_UNAVAILABLE_BLOCKED,
    VEHICLE_DATA_SOC_UNAVAILABLE_VEHICLE_CONTROL,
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
)
from .live_activity import (
    build_live_payload,
    end_time_shifted,
    live_activity_tag,
    soc_bucket,
)
from .notifications import notification_defaults, render_notification_template

_LOGGER = logging.getLogger(__name__)


class SuperSmartEvChargingCoordinator(DataUpdateCoordinator):
    """
    SuperSmart EV Charging coordinator.

    Replica funzionale delle automazioni YAML per Silla Prism + Skoda Enyaq/Elroq:

    PRIORITÀ (dalla più alta):
      1. MASTER STOP  → revoca auth, blocca tutto
      2. STOP SOC     → stop assoluto se SOC ≥ limite_auto
      3. FORCE CHARGE → mode 2 (normal) + modula entro contratto
      4. SURPLUS FV   → mode 1 (solar), start ≥7A / stop <5.5A per 60s
      5. NOTTE F3     → mode 2 (normal), solo se FV < 7A e SOC < target F3
      6. STOP SOC F3  → stop se SOC ≥ target F3 effettivo
      7. IGIENE FV    → spegne solar_controller_active se FV < 7A per 60s senza caricare

    AUTORIZZAZIONE: via button.press su entità HA (button.silla_prism_autorizza/revoca),
    NON tramite topic MQTT separati – timestamp tracciati in variabili interne.

    MQTT:
      - set_mode:          prism/1/command/set_mode  (payload "1","2","3")
      - set_current_limit: prism/1/command/set_current_limit  (payload "6.0", "7.5", …)

    POTENZA ISTANTANEA (sensor.potenza_istantanea):
      Il sensore è un template: rete_power + fotovoltaico_power
      Se CONF_TOTAL_POWER_ENTITY è configurato, viene letto direttamente.
      Altrimenti viene derivato internamente con la stessa formula:
        potenza_istantanea = grid_w + pv_w
      Entrambi i sensori (rete_power e fotovoltaico_power) devono quindi
      essere sempre configurati come CONF_GRID_POWER_ENTITY e CONF_PV_POWER_ENTITY.

    POTENZA CASA (per la modulazione contratto):
      potenza_casa = potenza_istantanea - wallbox_potenza
      margine_w    = max(limite_w - potenza_casa, 0)
      amp          = margine_w / v_grid
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=entry.title,
        )
        self.entry = entry
        d = {**entry.data, **entry.options}

        # ── Feature flags
        self._mqtt_enabled: bool   = d.get(CONF_MQTT_ENABLED, True)
        self._tariff_enabled: bool = d.get(CONF_TARIFF_ENABLED, True)

        # ── MQTT topics & payloads (solo set_mode e set_current_limit per Silla Prism)
        self._topic_set_current = d.get(CONF_MQTT_TOPIC_SET_CURRENT, "prism/1/command/set_current_limit")
        self._topic_set_mode    = d.get(CONF_MQTT_TOPIC_SET_MODE,    "prism/1/command/set_mode")
        # Per wallbox generici senza button entities HA
        self._topic_authorize   = d.get(CONF_MQTT_TOPIC_AUTHORIZE,   "wallbox/command/authorize")
        self._topic_revoke      = d.get(CONF_MQTT_TOPIC_REVOKE,      "wallbox/command/revoke")
        self._payload_solar     = d.get(CONF_MQTT_PAYLOAD_MODE_SOLAR,   "1")
        self._payload_normal    = d.get(CONF_MQTT_PAYLOAD_MODE_NORMAL,  "2")
        self._payload_pause     = d.get(CONF_MQTT_PAYLOAD_MODE_PAUSE,   "3")
        self._energy_publish_enabled = d.get(CONF_ENERGY_PUBLISH_ENABLED, True)
        self._topic_power_grid  = d.get(CONF_MQTT_TOPIC_POWER_GRID, DEFAULT_MQTT_TOPIC_POWER_GRID)
        self._topic_power_solar = d.get(CONF_MQTT_TOPIC_POWER_SOLAR, DEFAULT_MQTT_TOPIC_POWER_SOLAR)
        self._topic_power_house = d.get(CONF_MQTT_TOPIC_POWER_HOUSE, DEFAULT_MQTT_TOPIC_POWER_HOUSE)

        # ── Entità button Silla Prism (autorizza/revoca via button.press)
        # Se configurate, vengono usate AL POSTO dei topic MQTT dedicati
        self._button_authorize_entity = d.get(CONF_BUTTON_AUTHORIZE_ENTITY, "")
        self._button_revoke_entity    = d.get(CONF_BUTTON_REVOKE_ENTITY,    "")

        # ── Entity IDs
        self._soc_entity             = d.get(CONF_VEHICLE_SOC_ENTITY,          "")
        self._charge_limit_entity    = d.get(CONF_VEHICLE_CHARGE_LIMIT_ENTITY, "")
        self._connected_entity       = d.get(CONF_VEHICLE_CONNECTED_ENTITY,    "")
        self._wallbox_state_entity   = d.get(CONF_WALLBOX_STATE_ENTITY,        "")  # sensor.silla_prism_stato_wallbox
        self._wallbox_power_entity   = d.get(CONF_WALLBOX_POWER_ENTITY,        "")
        self._wallbox_voltage_entity = d.get(CONF_WALLBOX_VOLTAGE_ENTITY,      "")
        self._grid_entity            = d.get(CONF_GRID_POWER_ENTITY,           "")  # sensor.rete_power
        self._pv_entity              = d.get(CONF_PV_POWER_ENTITY,             "")  # sensor.fotovoltaico_power
        # sensor.potenza_istantanea = rete_power + fotovoltaico_power (template HA).
        # Se l'entità è configurata viene letta direttamente; altrimenti viene
        # calcolata con la stessa formula per non richiedere una config entry aggiuntiva.
        self._total_power_entity     = d.get(CONF_TOTAL_POWER_ENTITY,          "")  # opzionale
        self._tariff_entity          = d.get(CONF_TARIFF_ENTITY,               "")  # sensor.pun_fascia_corrente
        self._tariff_offpeak         = d.get(CONF_TARIFF_OFFPEAK_VALUE, DEFAULT_TARIFF_OFFPEAK_VALUE)
        self._wallbox_mode_entity    = d.get(CONF_WALLBOX_MODE_ENTITY, "")
        legacy_notify_service = str(d.get(CONF_NOTIFY_SERVICE, "")).strip()
        notify_services = d.get(CONF_NOTIFY_SERVICES)
        if notify_services is None:
            notify_services = [legacy_notify_service] if legacy_notify_service else []
        elif isinstance(notify_services, str):
            notify_services = [notify_services]
        self._notify_services = [
            str(service).strip() for service in notify_services if str(service).strip()
        ]
        self._notifications_enabled = bool(
            d.get(CONF_NOTIFICATIONS_ENABLED, bool(self._notify_services))
        )
        self._notification_language = d.get(
            CONF_NOTIFICATION_LANGUAGE, NOTIFICATION_LANGUAGE_AUTO
        )
        self._notification_customize = bool(d.get(CONF_NOTIFICATION_CUSTOMIZE, False))
        self._notification_templates = {
            "start_title": d.get(CONF_NOTIFY_START_TITLE),
            "start_message": d.get(CONF_NOTIFY_START_MESSAGE),
            "stop_title": d.get(CONF_NOTIFY_STOP_TITLE),
            "stop_message": d.get(CONF_NOTIFY_STOP_MESSAGE),
        }
        live_services = d.get(CONF_LIVE_ACTIVITY_SERVICES, [])
        if isinstance(live_services, str):
            live_services = [live_services]
        self._live_activity_enabled = bool(
            d.get(CONF_LIVE_ACTIVITY_ENABLED, False)
        )
        self._live_activity_services = [
            str(service).strip()
            for service in live_services
            if str(service).strip()
        ]
        self._live_activity_title = str(
            d.get(CONF_LIVE_ACTIVITY_TITLE, entry.title)
        ).strip() or entry.title
        self._live_activity_dashboard_url = str(
            d.get(CONF_LIVE_ACTIVITY_DASHBOARD_URL, "")
        ).strip()
        self._live_activity_update_mode = str(
            d.get(CONF_LIVE_ACTIVITY_UPDATE_MODE, LIVE_ACTIVITY_UPDATE_PROGRESS)
        )
        self._live_activity_soc_step = int(
            d.get(CONF_LIVE_ACTIVITY_SOC_STEP, DEFAULT_LIVE_ACTIVITY_SOC_STEP)
        )
        self._live_activity_end_behavior = str(
            d.get(CONF_LIVE_ACTIVITY_END_BEHAVIOR, LIVE_ACTIVITY_END_AUTOMATIC)
        )
        self._live_activity_clear_minutes = int(
            d.get(
                CONF_LIVE_ACTIVITY_CLEAR_MINUTES,
                DEFAULT_LIVE_ACTIVITY_CLEAR_MINUTES,
            )
        )
        self._live_activity_customize = bool(
            d.get(CONF_LIVE_ACTIVITY_CUSTOMIZE, False)
        )
        self._live_activity_templates = {
            key: d.get(key) for key in (*LIVE_CHARGING_TEMPLATE_KEYS, *LIVE_STOP_TEMPLATE_KEYS)
        }

        # ── Power / capacity
        self._contract_power_w: float     = d.get(CONF_CONTRACT_POWER_W,     DEFAULT_CONTRACT_POWER_W)
        self._battery_capacity_kwh: float = d.get(CONF_BATTERY_CAPACITY_KWH, DEFAULT_BATTERY_CAPACITY_KWH)

        # ── Stato controllabile (esposto come entità HA)
        self.master_stop: bool             = False   # input_boolean.ev_master_stop
        self.force_charge: bool            = False   # input_boolean.forza_ricarica
        self.solar_controller_active: bool = False   # input_boolean.ev_solar_controller_active
        self.night_charging_enabled: bool  = True    # abilita logica notturna F3

        # Limiti SOC esposti come number entities
        self._default_user_soc_target = float(
            d.get(CONF_INITIAL_USER_SOC_TARGET, DEFAULT_USER_SOC_TARGET)
        )
        self.user_soc_target: float = self._default_user_soc_target
        self.vehicle_soc_target: float = float(
            d.get(CONF_INITIAL_VEHICLE_SOC_TARGET, DEFAULT_VEHICLE_SOC_TARGET)
        )
        self.allow_charging_without_soc: bool = bool(
            d.get(CONF_ALLOW_CHARGING_WITHOUT_SOC, False)
        )
        self.scheduled_departure_enabled: bool = bool(d.get(CONF_DEPARTURE_ENABLED, False))
        self._departure_reset_on_unplug = bool(d.get(CONF_DEPARTURE_RESET_ON_UNPLUG, False))
        self._departure_maximize_offpeak = bool(
            d.get(
                CONF_DEPARTURE_MAXIMIZE_OFFPEAK,
                DEFAULT_DEPARTURE_MAXIMIZE_OFFPEAK,
            )
        )
        self._departure_margin_min = int(d.get(CONF_DEPARTURE_SAFETY_MARGIN_MIN, DEFAULT_DEPARTURE_SAFETY_MARGIN_MIN))
        self._departure_efficiency = float(d.get(CONF_DEPARTURE_CHARGING_EFFICIENCY, DEFAULT_DEPARTURE_CHARGING_EFFICIENCY))
        self._departure_risk_notifications = bool(d.get(CONF_DEPARTURE_RISK_NOTIFICATIONS, False))
        self._departure_risk_delay_min = int(d.get(CONF_DEPARTURE_RISK_DELAY_MIN, DEFAULT_DEPARTURE_RISK_DELAY_MIN))
        self._departure_recovery_notifications = bool(d.get(CONF_DEPARTURE_RECOVERY_NOTIFICATIONS, False))
        self.departure_time: datetime | None = None
        self.departure_time_draft: datetime | None = None
        self.departure_consumed: bool = False
        self.departure_status: str = DEPARTURE_STATUS_NOT_SCHEDULED
        self.scheduled_start_time: datetime | None = None
        self._departure_risk_reason: str | None = None
        self._departure_risk_since: datetime | None = None
        self._departure_risk_notified: bool = False
        self._departure_house_load_samples: deque[tuple[datetime, float]] = deque()
        self._departure_stabilized_start: datetime | None = None
        self._departure_later_candidate_since: datetime | None = None
        self._departure_active_deadline: datetime | None = None
        self.last_valid_vehicle_soc: float | None = None
        self.last_valid_vehicle_soc_at: datetime | None = None

        # Limiti potenza esposti come number entities
        self.allowed_import_w: float    = DEFAULT_ALLOWED_IMPORT_W   # input_number.limite_import_permesso
        self.night_power_limit_w: float = DEFAULT_NIGHT_POWER_LIMIT_W  # input_number.ev_limite_notturno_w

        # ── Contatori isteresi FV (replicano i trigger template con for:)
        # FV stop: trigger YAML for:60s → 2 cicli da 30 s
        self._pv_below_stop_cycles: int  = 0
        # FV start: trigger YAML for:30s → 1 ciclo da 30 s
        self._pv_above_start_cycles: int = 0
        # Igiene controller: for:60s → 2 cicli da 30 s
        self._fv_hygiene_cycles: int     = 0
        self._pv_above_since: datetime | None = None
        self._pv_below_since: datetime | None = None
        self._force_below_since: datetime | None = None
        self._night_below_since: datetime | None = None
        self._hygiene_since: datetime | None = None

        # ── Stato derivato / calcolato
        self.charging_mode: str              = CHARGING_MODE_IDLE
        self.last_stop_reason: str            = STOP_REASON_NONE
        self.amp_fv_surplus: float           = 0.0   # corrente FV calcolata (A)
        self.wallbox_current_target_a: float = 0.0
        self.last_limit_sent_a: float        = 0.0
        self.last_authorization_ts: datetime | None = None
        self.last_revoke_ts: datetime | None        = None
        self.pv_surplus_w: float = 0.0
        self._logic_lock = asyncio.Lock()
        self._state_change_task: asyncio.Task | None = None
        self._notification_tasks: set[asyncio.Task] = set()
        self._live_activity_active = False
        self._live_activity_tag = live_activity_tag(entry.entry_id)
        self._live_last_soc_bucket: int | None = None
        self._live_last_soc_valid: bool | None = None
        self._live_last_mode: str | None = None
        self._live_last_target: int | None = None
        self._live_last_end_time: datetime | None = None
        self._live_last_update_at: datetime | None = None
        self._live_start_task: asyncio.Task | None = None
        self._live_clear_task: asyncio.Task | None = None
        self._live_clear_at: datetime | None = None
        self._last_notified_mode: str = "sconosciuta"
        self._last_notified_target: int | None = None
        self._vehicle_limit_sync_pending = False
        self._vehicle_limit_sync_task: asyncio.Task | None = None
        self._vehicle_limit_requested_value: float | None = None
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._save_task: asyncio.Task | None = None

    async def async_restore_state(self) -> None:
        """Ripristina gli helper interni prima del primo aggiornamento.

        Il caricamento viene richiamato esplicitamente da ``async_setup_entry``
        per non dipendere dall'hook ``DataUpdateCoordinator._async_setup``, che
        non esiste nelle versioni meno recenti di Home Assistant.
        """
        saved = await self._store.async_load()
        if not saved:
            return
        self.master_stop = bool(saved.get("master_stop", self.master_stop))
        self.force_charge = bool(saved.get("force_charge", self.force_charge))
        self.solar_controller_active = bool(
            saved.get("solar_controller_active", self.solar_controller_active)
        )
        self.night_charging_enabled = bool(
            saved.get("night_charging_enabled", self.night_charging_enabled)
        )
        self.user_soc_target = float(saved.get("user_soc_target", self.user_soc_target))
        self.vehicle_soc_target = float(saved.get("vehicle_soc_target", self.vehicle_soc_target))
        saved_allowed_import = float(
            saved.get("allowed_import_w", self.allowed_import_w)
        )
        self.allowed_import_w = max(
            MIN_ALLOWED_IMPORT_W,
            min(saved_allowed_import, MAX_ALLOWED_IMPORT_W),
        )
        self.night_power_limit_w = float(saved.get("night_power_limit_w", self.night_power_limit_w))
        self._contract_power_w = float(saved.get("contract_power_w", self._contract_power_w))
        self.last_limit_sent_a = float(saved.get("last_limit_sent_a", self.last_limit_sent_a))
        self.charging_mode = str(saved.get("charging_mode", self.charging_mode))
        self.last_stop_reason = str(
            saved.get("last_stop_reason", self.last_stop_reason)
        )
        saved_last_soc = saved.get("last_valid_vehicle_soc")
        if isinstance(saved_last_soc, (int, float)):
            self.last_valid_vehicle_soc = float(saved_last_soc)
        saved_last_soc_at = saved.get("last_valid_vehicle_soc_at")
        if isinstance(saved_last_soc_at, str):
            self.last_valid_vehicle_soc_at = dt_util.parse_datetime(saved_last_soc_at)
        saved_clear_at = saved.get("live_clear_at")
        self.scheduled_departure_enabled = bool(
            saved.get("scheduled_departure_enabled", self.scheduled_departure_enabled)
        )
        saved_departure = saved.get("departure_time")
        if isinstance(saved_departure, str):
            self.departure_time = dt_util.parse_datetime(saved_departure)
        saved_departure_draft = saved.get("departure_time_draft")
        if isinstance(saved_departure_draft, str):
            self.departure_time_draft = dt_util.parse_datetime(
                saved_departure_draft
            )
        else:
            self.departure_time_draft = self.departure_time
        saved_stabilized_start = saved.get("departure_stabilized_start")
        if isinstance(saved_stabilized_start, str):
            self._departure_stabilized_start = dt_util.parse_datetime(
                saved_stabilized_start
            )
        saved_active_deadline = saved.get("departure_active_deadline")
        if isinstance(saved_active_deadline, str):
            self._departure_active_deadline = dt_util.parse_datetime(
                saved_active_deadline
            )
        saved_later_candidate_since = saved.get(
            "departure_later_candidate_since"
        )
        if isinstance(saved_later_candidate_since, str):
            self._departure_later_candidate_since = dt_util.parse_datetime(
                saved_later_candidate_since
            )
        self.departure_consumed = bool(saved.get("departure_consumed", False))
        if (
            self._live_activity_end_behavior == LIVE_ACTIVITY_END_AUTOMATIC
            and isinstance(saved_clear_at, str)
        ):
            self._live_clear_at = dt_util.parse_datetime(saved_clear_at)
            if self._live_clear_at is not None:
                self._live_clear_task = self.hass.async_create_task(
                    self._clear_live_activity_after_delay()
                )
        if self._get_state(self._wallbox_state_entity, WB_STATE_IDLE) == WB_STATE_IDLE:
            self.user_soc_target = min(
                self._default_user_soc_target, self.vehicle_soc_target
            )

    # ── DataUpdateCoordinator ──────────────────────────────────────────────────
    async def _async_update_data(self) -> dict[str, Any]:
        """Legge i sensori e calcola tutto lo stato derivato."""
        data: dict[str, Any] = {}
        try:
            # Wallbox
            wb_state   = self._get_state(self._wallbox_state_entity, default=WB_STATE_IDLE)
            wb_w       = abs(self._get_float(self._wallbox_power_entity))
            v_raw      = self._get_float(self._wallbox_voltage_entity, default=0.0)
            voltage    = clamp_voltage(v_raw)

            data["wallbox_state"]   = wb_state
            data["wallbox_power_w"] = wb_w
            data["wallbox_voltage_v"] = voltage
            data["critical_inputs_valid"] = all((
                self._has_value(self._wallbox_state_entity),
                self._has_numeric_value(self._wallbox_power_entity),
                self._has_numeric_value(self._grid_entity),
                self._has_numeric_value(self._pv_entity),
                not self._total_power_entity or self._has_numeric_value(self._total_power_entity),
            ))

            # Rete (+ = import dalla rete, - = export verso rete)
            grid_w = self._get_float(self._grid_entity)
            data["grid_power_w"] = grid_w

            # FV produzione
            pv_w = self._get_float(self._pv_entity)
            data["pv_power_w"] = pv_w

            # Potenza istantanea totale (casa + wallbox).
            # Formula template HA: rete_power + fotovoltaico_power
            # Se il sensore template è configurato viene letto direttamente,
            # altrimenti viene derivato con la stessa identica formula.
            if self._total_power_entity:
                total_w = self._get_float(self._total_power_entity)
            else:
                total_w = grid_w + pv_w   # replica: rete_power + fotovoltaico_power
            house_w = max(0.0, total_w - wb_w)
            data["total_power_w"] = total_w
            data["house_power_w"] = house_w

            # Replica esatta delle variabili del controller FV YAML:
            # delta_a = (-rete + offset) / V
            # amp_new_raw = corrente wallbox attuale + delta_a
            # Durante la carica è amp_new_raw, non delta_a, il nuovo setpoint.
            delta_a, amp_new_raw = pv_current_values(
                wb_w, grid_w, self.allowed_import_w, voltage
            )
            self.amp_fv_surplus = delta_a
            self.pv_surplus_w = max(0.0, -grid_w + self.allowed_import_w)
            data["amp_fv_surplus"] = delta_a
            data["amp_fv_target"] = amp_new_raw
            data["pv_surplus_w"] = self.pv_surplus_w

            # Veicolo
            soc, soc_valid = self._get_valid_float(self._soc_entity)
            data["vehicle_soc"]       = soc
            data["vehicle_soc_valid"] = soc_valid
            if soc_valid:
                soc_state = self.hass.states.get(self._soc_entity)
                observed_at = (
                    soc_state.last_updated if soc_state is not None else dt_util.now()
                )
                if (
                    self.last_valid_vehicle_soc != soc
                    or self.last_valid_vehicle_soc_at != observed_at
                ):
                    self.last_valid_vehicle_soc = soc
                    self.last_valid_vehicle_soc_at = observed_at
                    self._schedule_save()
                vehicle_data_status = VEHICLE_DATA_AVAILABLE
            elif self.allow_charging_without_soc:
                vehicle_data_status = (
                    VEHICLE_DATA_SOC_UNAVAILABLE_VEHICLE_CONTROL
                )
            else:
                vehicle_data_status = VEHICLE_DATA_SOC_UNAVAILABLE_BLOCKED
            data["vehicle_data_status"] = vehicle_data_status

            # Sync Auto -> integrazione. Il verso opposto è gestito dal number.
            if self._charge_limit_entity and not self._vehicle_limit_sync_pending:
                car_limit, car_limit_valid = self._get_valid_float(
                    self._charge_limit_entity
                )
                if car_limit_valid:
                    self.vehicle_soc_target = car_limit
                    if self.user_soc_target > self.vehicle_soc_target:
                        self.user_soc_target = self.vehicle_soc_target

            # Connessione veicolo:
            # Se configurata un'entità dedicata (binary_sensor o sensor), la usa.
            # Altrimenti la deriva dallo stato wallbox: qualsiasi stato != idle = connesso.
            # (Replica logica YAML: il veicolo è connesso se la wallbox non è idle)
            if self._connected_entity:
                connected_state = self._get_state(self._connected_entity, "").lower()
                vehicle_connected = connected_state in (
                    "on", "true", "connected", "yes", "1",
                    WB_STATE_WAITING, "pause", WB_STATE_CHARGING,
                )
            else:
                vehicle_connected = wb_state != WB_STATE_IDLE
            data["vehicle_connected"] = vehicle_connected

            # Fascia tariffaria
            if self._tariff_enabled and self._tariff_entity:
                tariff = self._get_state(self._tariff_entity, default="")
                is_offpeak = tariff == self._tariff_offpeak
            else:
                tariff, is_offpeak = "", False
            data["tariff_value"] = tariff
            data["is_offpeak"]   = is_offpeak

            # Sole sotto orizzonte (sun.sun)
            sun_state         = self._get_state("sun.sun", default="above_horizon")
            sun_below_horizon = sun_state == "below_horizon"
            data["sun_below_horizon"] = sun_below_horizon

            # Pianificazione "Auto pronta entro". La potenza disponibile è
            # sempre quella compatibile con il limite operativo totale.
            self._refresh_departure_plan(data)

            # Target SOC attivo
            target_soc = self._active_soc_target(wb_state)
            data["target_soc_active"] = target_soc

            # Il target è l'ultimo limite realmente inviato alla wallbox,
            # indipendentemente dalla modalità. La corrente effettiva è invece
            # stimata da potenza/tensione e viene esposta separatamente.
            self.wallbox_current_target_a = self.last_limit_sent_a
            data["wallbox_current_target_a"] = self.wallbox_current_target_a
            data["wallbox_current_actual_a"] = wallbox_current_from_power(
                wb_w,
                voltage,
            )

            # Stima tempo rimanente
            remaining_min = (
                charging_time_minutes(
                    soc,
                    target_soc,
                    self._battery_capacity_kwh,
                    wb_w,
                )
                if soc_valid
                else None
            )
            data["remaining_minutes"] = remaining_min
            data["charge_end_time"]   = (
                dt_util.now() + timedelta(minutes=remaining_min)
                if remaining_min is not None else None
            )

            # Diagnostica contatori
            data["pv_below_stop_cycles"]  = self._pv_below_stop_cycles
            data["pv_above_start_cycles"] = self._pv_above_start_cycles
            data["fv_hygiene_cycles"]     = self._fv_hygiene_cycles

            data["charging_mode"]           = self.charging_mode
            data["master_stop"]             = self.master_stop
            data["force_charge"]            = self.force_charge
            data["solar_controller_active"] = self.solar_controller_active

        except Exception as err:
            raise UpdateFailed(f"SuperSmart EV Charging – errore lettura dati: {err}") from err

        return data

    def _refresh_departure_plan(
        self, data: dict[str, Any], now: datetime | None = None
    ) -> None:
        """Aggiorna lo stato diagnostico e decide se forzare la partenza."""
        now = now or dt_util.now()
        status = DEPARTURE_STATUS_NOT_SCHEDULED
        start = projected_end = None
        raw_start = None
        required_kwh = None
        required_minutes = delay_minutes = None
        override = False
        risk_reason = None

        if not self.scheduled_departure_enabled:
            status = DEPARTURE_STATUS_DISABLED
        elif self.departure_time is None:
            status = DEPARTURE_STATUS_NOT_SCHEDULED
        elif self.departure_consumed:
            status = DEPARTURE_STATUS_EXPIRED
        elif self.departure_time <= now and not data.get("vehicle_connected", False):
            self.departure_consumed = True
            status = DEPARTURE_STATUS_EXPIRED
            self._schedule_save()
        elif not data.get("vehicle_soc_valid", False):
            status = DEPARTURE_STATUS_SOC_UNAVAILABLE
            # During a Home Assistant restart, the vehicle integration often
            # needs a few moments before exposing SOC again. Keep following the
            # last stabilized start instead of treating missing SOC as an
            # immediate scheduled-departure override. An already active
            # departure session is still resumed; without a saved estimate,
            # the deadline itself is the conservative last-resort start.
            start = self._departure_stabilized_start or self.departure_time
            active_session = bool(
                self._departure_active_deadline == self.departure_time
            )
            override = bool(
                self.allow_charging_without_soc
                and scheduled_departure_should_override(
                    vehicle_connected=bool(
                        data.get("vehicle_connected", False)
                    ),
                    now=now,
                    scheduled_start=start,
                    active_session=active_session,
                )
            )
            risk_reason = "soc_unavailable"
        elif float(data.get("vehicle_soc", 0)) >= self.vehicle_soc_target:
            status = DEPARTURE_STATUS_READY
            self.departure_consumed = True
            self._departure_active_deadline = None
            self._schedule_save()
        else:
            planning_house_w = self._departure_planning_house_load(data, now)
            available_a = max(
                DEFAULT_MIN_CHARGE_CURRENT_A,
                balanced_current(
                    self._contract_power_w,
                    planning_house_w,
                    0.0,
                    float(data.get("wallbox_voltage_v", 230.0)),
                    DEFAULT_MAX_LOAD_CURRENT_A,
                ),
            )
            plan = scheduled_departure_plan(
                now=now,
                departure_time=self.departure_time,
                current_soc=float(data.get("vehicle_soc", 0)),
                target_soc=self.vehicle_soc_target,
                usable_capacity_kwh=self._battery_capacity_kwh,
                charging_efficiency_percent=self._departure_efficiency,
                available_power_w=available_a * float(data.get("wallbox_voltage_v", 230)),
                safety_margin_minutes=self._departure_margin_min,
            )
            raw_start = plan.scheduled_start
            required_kwh = plan.required_energy_kwh
            previous_start = self._departure_stabilized_start
            previous_later_since = self._departure_later_candidate_since
            stabilized = stabilize_departure_start(
                current_start=self._departure_stabilized_start,
                candidate_start=raw_start,
                later_candidate_since=self._departure_later_candidate_since,
                now=now,
                later_stability_seconds=DEPARTURE_LATER_STABILITY_SECONDS,
                tolerance_seconds=DEPARTURE_START_TOLERANCE_SECONDS,
            )
            start = stabilized.scheduled_start
            self._departure_stabilized_start = start
            self._departure_later_candidate_since = (
                stabilized.later_candidate_since
            )
            if (
                previous_start != self._departure_stabilized_start
                or previous_later_since != self._departure_later_candidate_since
            ):
                self._schedule_save()
            projected_end = plan.projected_end
            required_minutes = plan.required_minutes
            delay_minutes = plan.delay_minutes
            connected = bool(data.get("vehicle_connected", False))
            active_session = bool(
                self._departure_active_deadline == self.departure_time
            )
            override = scheduled_departure_should_override(
                vehicle_connected=connected,
                now=now,
                scheduled_start=start,
                active_session=active_session,
            )
            if override and not self.force_charge and not self.master_stop:
                # Project the modulated session, not a hypothetical full-power run.
                planned_a = self._departure_current(data, now, required_kwh)
                if planned_a > 0:
                    required_minutes = required_kwh * 60000 / (
                        planned_a * data.get("wallbox_voltage_v", 230.0)
                    )
                    projected_end = datetime.fromtimestamp(
                        now.timestamp() + required_minutes * 60, tz=now.tzinfo
                    )
                    delay_minutes = max(
                        0.0, (projected_end.timestamp() - self.departure_time.timestamp()) / 60
                    )
                else:
                    projected_end = required_minutes = None
            if not connected:
                status = DEPARTURE_STATUS_DISCONNECTED
                if start is not None and now >= start:
                    risk_reason = "vehicle_not_connected"
            elif override:
                status = DEPARTURE_STATUS_CHARGING
            elif data.get("wallbox_state") == WB_STATE_CHARGING:
                status = DEPARTURE_STATUS_OPPORTUNISTIC
            else:
                status = DEPARTURE_STATUS_WAITING
            if delay_minutes is not None and delay_minutes >= self._departure_risk_delay_min:
                risk_reason = "late"

        if risk_reason and status != DEPARTURE_STATUS_SOC_UNAVAILABLE:
            status = DEPARTURE_STATUS_AT_RISK
        self.departure_status = status
        self.scheduled_start_time = start
        data.update({
            "departure_status": status,
            "departure_time": self.departure_time,
            "scheduled_start_time": start,
            "scheduled_start_raw": raw_start,
            "departure_projected_end": projected_end,
            "departure_required_minutes": required_minutes,
            "departure_required_kwh": required_kwh,
            "departure_delay_minutes": delay_minutes,
            "departure_override_required": override,
            "departure_risk_reason": risk_reason,
        })

    def _departure_current(
        self, data: dict[str, Any], now: datetime, required_kwh: float | None
    ) -> float:
        """Limit the deadline request by instantaneous household headroom."""
        return departure_current(
            required_kwh,
            self.departure_time.timestamp() - now.timestamp()
            - 60 * self._departure_margin_min,
            data.get("wallbox_voltage_v", 230.0),
            self._contratto_balanced_current(data, use_night_limit=False),
            DEFAULT_MIN_CHARGE_CURRENT_A,
        )

    def _departure_planning_house_load(
        self, data: dict[str, Any], now: datetime
    ) -> float:
        """Smooth planning only. The wallbox still uses instantaneous limits."""
        current = max(0.0, float(data.get("house_power_w", 0.0)))
        cutoff = now - timedelta(minutes=DEPARTURE_LOAD_AVERAGE_MINUTES)
        while (
            self._departure_house_load_samples
            and self._departure_house_load_samples[0][0] < cutoff
        ):
            self._departure_house_load_samples.popleft()

        if (
            self._departure_house_load_samples
            and (now - self._departure_house_load_samples[-1][0]).total_seconds()
            < 20
        ):
            self._departure_house_load_samples[-1] = (
                self._departure_house_load_samples[-1][0], current
            )
        else:
            self._departure_house_load_samples.append((now, current))

        average = sum(
            sample for _, sample in self._departure_house_load_samples
        ) / len(self._departure_house_load_samples)
        return average

    def _reset_departure_planning_state(
        self, *, clear_samples: bool = False
    ) -> None:
        """Reset start stabilization and the active departure-session lock."""
        self._departure_stabilized_start = None
        self._departure_later_candidate_since = None
        self._departure_active_deadline = None
        if clear_samples:
            self._departure_house_load_samples.clear()

    def _departure_plan_is_active(self) -> bool:
        """Return whether a non-consumed scheduled-departure plan exists."""
        return bool(
            self.scheduled_departure_enabled
            and self.departure_time is not None
            and not self.departure_consumed
        )

    def _night_soc_target(self) -> float:
        """Return the SOC target to use for the current off-peak session."""
        return departure_aware_night_target(
            user_target=self.user_soc_target,
            vehicle_target=self.vehicle_soc_target,
            maximize_offpeak=self._departure_maximize_offpeak,
            departure_plan_active=self._departure_plan_is_active(),
        )

    def _wallbox_reports_solar_charging(
        self, wallbox_state: str | None = None
    ) -> bool:
        """Return whether the physical wallbox reports an active solar mode."""
        state = wallbox_state or self._get_state(
            self._wallbox_state_entity, WB_STATE_IDLE
        )
        mode = (
            self._get_state(self._wallbox_mode_entity, "")
            if self._wallbox_mode_entity
            else ""
        )
        return wallbox_reports_solar_charging(state, mode)

    def _active_soc_target(self, wallbox_state: str | None = None) -> float:
        """Return the target from internal state and the actual wallbox mode."""
        actual_solar_session = self._wallbox_reports_solar_charging(
            wallbox_state
        )
        if actual_solar_session:
            return self.vehicle_soc_target
        if self.charging_mode == CHARGING_MODE_NIGHT:
            return self._night_soc_target()
        target = active_soc_target(
            self.charging_mode,
            self.force_charge,
            self.solar_controller_active,
            self.user_soc_target,
            self.vehicle_soc_target,
            actual_solar_session=actual_solar_session,
        )
        return target

    def _reconcile_solar_session_from_wallbox(self, wallbox_state: str) -> bool:
        """Recover a solar session that survived an integration reload."""
        if not self._wallbox_reports_solar_charging(wallbox_state):
            return False
        if (
            self.master_stop
            or self.force_charge
            or self.charging_mode
            in (
                CHARGING_MODE_FORCE,
                CHARGING_MODE_DEPARTURE,
                CHARGING_MODE_MASTER_STOP,
            )
        ):
            return False
        if (
            self.solar_controller_active
            and self.charging_mode == CHARGING_MODE_PV_SURPLUS
        ):
            return False
        _LOGGER.info(
            "[SuperSmart] Wallbox già in Solar: ripristino sessione FV interna"
        )
        self.solar_controller_active = True
        self.charging_mode = CHARGING_MODE_PV_SURPLUS
        self._reset_pv_counters()
        return True

    # ── Loop principale di decisione ───────────────────────────────────────────
    async def async_update_charging_logic(
        self,
        _now: datetime | None = None,
        trigger_entity: str | None = None,
    ) -> None:
        """Serializza le valutazioni avviate dal timer e dagli eventi di stato."""
        async with self._logic_lock:
            await self._async_update_charging_logic(_now, trigger_entity)
        await self._maybe_update_live_activity()

    async def _async_update_charging_logic(
        self,
        _now: datetime | None = None,
        trigger_entity: str | None = None,
    ) -> None:
        """
        Valuta le condizioni di ricarica ogni 30 s e invia comandi MQTT.

        Replica la logica delle automazioni YAML nell'ordine esatto di priorità:
          1. MASTER STOP
          2. SOC ≥ limite_auto → STOP assoluto (Gestione SOC)
          3. FORZA RICARICA (Gestione Carichi)
          4. SURPLUS FV ≥ 7A  → mode solar (Surplus FV)
          5. F3 + notte + SOC < target effettivo → mode normal (Gestione Fascia)
          6. F3 notte + SOC ≥ target effettivo + FV assente → STOP
          7. IGIENE controller FV
        """
        await self.async_refresh()
        if not self.last_update_success:
            return
        data = self.data
        if not data:
            return

        await self._publish_energy_data(data)

        wb_state          = data.get("wallbox_state", WB_STATE_IDLE)
        vehicle_connected = data.get("vehicle_connected", False)
        vehicle_soc       = data.get("vehicle_soc", 0.0)
        soc_valid         = data.get("vehicle_soc_valid", False)
        critical_valid    = data.get("critical_inputs_valid", False)
        is_offpeak        = data.get("is_offpeak", False)           # fascia F3
        sun_below         = data.get("sun_below_horizon", False)
        amp_fv            = data.get("amp_fv_surplus", 0.0)
        amp_fv_target     = data.get("amp_fv_target", 0.0)
        voltage           = data.get("wallbox_voltage_v", 230.0)
        now               = _now or dt_util.now()
        self._refresh_departure_plan(data, now)
        await self._handle_departure_risk_notification(data, now)

        # ── 0. Veicolo scollegato → reset tutto ───────────────────────────────
        # Le automazioni originali eseguono il reset sullo stato ``idle``
        # della wallbox, indipendentemente da un eventuale sensore veicolo.
        if wb_state == WB_STATE_IDLE:
            departure_lock_changed = self._departure_active_deadline is not None
            changed = any((
                self.master_stop,
                self.force_charge,
                self.solar_controller_active,
                self.charging_mode != CHARGING_MODE_IDLE,
            ))
            self.master_stop             = False
            self.solar_controller_active = False
            self.force_charge            = False
            self.charging_mode           = CHARGING_MODE_IDLE
            self._departure_active_deadline = None
            self._reset_pv_counters()
            self._fv_hygiene_cycles = 0
            if departure_lock_changed:
                self._schedule_save()
            if changed:
                _LOGGER.info("[SuperSmart] Veicolo scollegato (wallbox idle) – reset completo")
                self.async_update_listeners()
            return

        # ── 1. MASTER STOP – priorità assoluta ────────────────────────────────
        if self.master_stop:
            departure_lock_changed = self._departure_active_deadline is not None
            self._departure_active_deadline = None
            if departure_lock_changed:
                self._schedule_save()
            if self.charging_mode != CHARGING_MODE_MASTER_STOP:
                _LOGGER.warning("[SuperSmart] Master Stop attivo – revoca autorizzazione")
                self.solar_controller_active = False
                self.force_charge            = False
                await self._set_mode(self._payload_pause)
                await self._delay(2)
                await self._revoke()
                self.last_stop_reason = STOP_REASON_MASTER_STOP
                self.charging_mode = CHARGING_MODE_MASTER_STOP
                self._reset_pv_counters()
                self.async_update_listeners()
            return

        # La wallbox può continuare autonomamente una sessione Solar durante
        # un riavvio o il reload dell'integrazione. Riallinea lo stato interno
        # prima di calcolare target, stime e modulazione.
        if self._reconcile_solar_session_from_wallbox(wb_state):
            data["charging_mode"] = self.charging_mode
            data["solar_controller_active"] = self.solar_controller_active
            self.async_update_listeners()

        # Gli ingressi elettrici e wallbox restano sempre indispensabili per
        # modulare in sicurezza. Il SOC può invece essere facoltativo quando
        # l'utente sceglie esplicitamente di affidare lo stop finale all'auto.
        if not critical_valid:
            _LOGGER.debug("[SuperSmart] Input elettrico critico non valido – skip ciclo")
            return
        if not soc_valid and not self.allow_charging_without_soc:
            _LOGGER.debug("[SuperSmart] SOC non disponibile – ricarica bloccata")
            return

        night_soc_target = self._night_soc_target()
        below_night_target = soc_below_target(
            vehicle_soc,
            soc_valid,
            night_soc_target,
            self.allow_charging_without_soc,
        )

        # ── 2. GESTIONE SOC – stop assoluto se SOC ≥ limite_auto ──────────────
        # Replica: "soc >= limite_auto and stato != 'pause'" → revoca + FV OFF + FORZA OFF
        if (
            soc_target_reached(vehicle_soc, soc_valid, self.vehicle_soc_target)
            and wb_state != "pause"
        ):
            _LOGGER.info(
                "[SuperSmart] SOC %.0f%% ≥ limite_auto %.0f%% – stop assoluto",
                vehicle_soc, self.vehicle_soc_target,
            )
            self.force_charge = False
            await self._set_mode(self._payload_pause)
            await self._delay(1)
            await self._revoke()
            self.last_stop_reason = STOP_REASON_VEHICLE_TARGET
            self.solar_controller_active = False
            self.charging_mode           = CHARGING_MODE_IDLE
            self._departure_active_deadline = None
            self._reset_pv_counters()
            self._fv_hygiene_cycles = 0
            self.async_update_listeners()
            return

        # ── 3. FORZA RICARICA (Gestione Carichi - FORZA ON) ───────────────────
        if self.force_charge:
            self._pv_above_start_cycles = 0
            self._fv_hygiene_cycles = 0

            amp_contratto = self._contratto_balanced_current(data, use_night_limit=False)

            if self.charging_mode != CHARGING_MODE_FORCE:
                # Avvio FORZA: waiting/pause + SOC < limite_auto + amp ≥ 7A
                if wb_state in WB_STATES_READY and amp_contratto >= 7:
                    _LOGGER.info("[SuperSmart] FORZA attivata – avvio ricarica mode 2")
                    await self._send_limit(6.0)
                    await self._set_mode(self._payload_normal)
                    await self._authorize()
                    self.charging_mode = CHARGING_MODE_FORCE
                    self._pv_below_stop_cycles = 0
                    self.async_update_listeners()
                elif wb_state == WB_STATE_CHARGING:
                    _LOGGER.info("[SuperSmart] FORZA attivata durante una carica – passa a mode 2")
                    await self._set_mode(self._payload_normal)
                    self.charging_mode = CHARGING_MODE_FORCE
                    self._force_below_since = None
                    if amp_contratto >= 6:
                        await self._send_limit_if_changed(amp_contratto)
            else:
                # Modulazione FORZA in corso: charging + diff ≥ 0.5A
                if wb_state == WB_STATE_CHARGING and amp_contratto >= 6:
                    self._pv_below_stop_cycles = 0
                    self._force_below_since = None
                    await self._send_limit_if_changed(amp_contratto)
                elif wb_state == WB_STATE_CHARGING and amp_contratto < DEFAULT_PV_STOP_CURRENT_A:
                    now = dt_util.now()
                    self._force_below_since = self._force_below_since or now
                    self._pv_below_stop_cycles = int((now - self._force_below_since).total_seconds() // 30)
                    if (now - self._force_below_since).total_seconds() >= 60:
                        _LOGGER.info("[SuperSmart] FORZA: margine < 5.5A per 60 s – verifica soft-stop")
                        await self._send_limit(6.0)
                        await self._delay_seconds(20)
                        wb_state_now = self._get_state(self._wallbox_state_entity, WB_STATE_IDLE)
                        amp_now = self._contratto_balanced_current_now(self._safe_voltage(), False)
                        if wb_state_now == WB_STATE_CHARGING and amp_now < DEFAULT_PV_STOP_CURRENT_A:
                            await self._set_mode(self._payload_pause)
                            await self._revoke()
                            self.last_stop_reason = STOP_REASON_LOW_POWER
                            self.charging_mode = CHARGING_MODE_IDLE
                        self._reset_pv_counters()
                else:
                    self._force_below_since = None
                    self._pv_below_stop_cycles = 0
            self.async_update_listeners()
            return

        # ── 4. PARTENZA PROGRAMMATA ─────────────────────────────────────────
        # All'ultimo istante utile supera FV/F3, ma continua a rispettare
        # Master Stop, target dell'auto e bilanciamento del carico domestico.
        if (
            data.get("departure_override_required", False)
            and self._departure_plan_is_active()
            and self.departure_time == data.get("departure_time")
        ):
            amp_contratto = self._contratto_balanced_current(
                data, use_night_limit=False
            )
            target_a = self._departure_current(data, now, data.get("departure_required_kwh"))
            if target_a < DEFAULT_MIN_CHARGE_CURRENT_A:
                if wb_state == WB_STATE_CHARGING:
                    await self._set_mode(self._payload_pause)
                    await self._revoke()
                    self.last_stop_reason = STOP_REASON_LOW_POWER
                    self.charging_mode = CHARGING_MODE_IDLE
                    self.solar_controller_active = False
                    self.async_update_listeners()
                return
            if wb_state in WB_STATES_READY and amp_contratto < DEFAULT_PV_START_CURRENT_A:
                return
            self.solar_controller_active = False
            if self._departure_active_deadline != self.departure_time:
                self._departure_active_deadline = self.departure_time
                self._schedule_save()
            if self.charging_mode != CHARGING_MODE_DEPARTURE:
                await self._set_mode(self._payload_normal)
                if wb_state in WB_STATES_READY:
                    await self._send_limit(DEFAULT_MIN_CHARGE_CURRENT_A)
                    await self._authorize()
                self.charging_mode = CHARGING_MODE_DEPARTURE
            if wb_state == WB_STATE_CHARGING:
                if target_a < self.last_limit_sent_a:
                    await self._send_limit(target_a)
                else:
                    await self._send_limit_if_changed(target_a)
            self.async_update_listeners()
            return

        # Una data modificata/disattivata durante la carica programmata esce
        # in modo intelligente e lascia rivalutare subito FV/F3.
        if self.charging_mode == CHARGING_MODE_DEPARTURE:
            self.charging_mode = CHARGING_MODE_IDLE
            self._departure_active_deadline = None
            self._schedule_save()
            if wb_state == WB_STATE_CHARGING:
                await self._set_mode(self._payload_pause)
                await self._revoke()
            self.async_update_listeners()

        # ── 5. SURPLUS FV – lavora in tutte le fasce ──────────────────────────
        # In F3 lascia spazio alla logica notturna fino al target effettivo:
        # target utente normalmente, target veicolo con piano programmato.
        skip_in_f3 = (
            is_offpeak
            and below_night_target
            and amp_fv < DEFAULT_PV_START_CURRENT_A
            and not self.solar_controller_active
        )

        if not skip_in_f3:
            # ── 4a. Stop FV: amp_fv < 5.5 per 60 s mentre carica ─────────────
            if self.solar_controller_active and wb_state == WB_STATE_CHARGING and amp_fv_target < DEFAULT_PV_STOP_CURRENT_A:
                now = dt_util.now()
                self._pv_below_since = self._pv_below_since or now
                self._pv_below_stop_cycles = int((now - self._pv_below_since).total_seconds() // 30)
                self._pv_above_start_cycles = 0
                _LOGGER.debug(
                    "[SuperSmart] FV sotto soglia %.1fA < %.1fA – ciclo %d/%d",
                    amp_fv_target, DEFAULT_PV_STOP_CURRENT_A,
                    self._pv_below_stop_cycles, DEFAULT_PV_STOP_CONFIRM_CYCLES,
                )
                if (now - self._pv_below_since).total_seconds() >= 60:
                    _LOGGER.info("[SuperSmart] FV calato – stop carica + revoca auth")
                    await self._set_mode(self._payload_pause)
                    await self._revoke()
                    self.last_stop_reason = STOP_REASON_PV_LOST
                    self.solar_controller_active = False
                    self.charging_mode           = CHARGING_MODE_IDLE
                    self._reset_pv_counters()
                    self._fv_hygiene_cycles = 0
                    self.async_update_listeners()
                return
            self._pv_below_since = None
            self._pv_below_stop_cycles = 0

            # ── 4b. Avvio FV: amp_fv ≥ 7 per 30 s + waiting/pause ────────────
            if amp_fv_target >= DEFAULT_PV_START_CURRENT_A and wb_state in WB_STATES_READY:
                now = dt_util.now()
                self._pv_above_since = self._pv_above_since or now
                self._pv_above_start_cycles = int((now - self._pv_above_since).total_seconds() // 30)
                self._pv_below_stop_cycles   = 0
                self._fv_hygiene_cycles      = 0
                _LOGGER.debug(
                    "[SuperSmart] FV surplus %.1fA ≥ 7A – ciclo %d/%d",
                    amp_fv_target, self._pv_above_start_cycles, DEFAULT_PV_START_CONFIRM_CYCLES,
                )
                # Le YAML avviano subito sul cambio stato della wallbox (o
                # riattivando il controller FV); negli altri casi richiedono
                # che la soglia resti vera per 30 secondi.
                immediate_start = (
                    trigger_entity == self._wallbox_state_entity
                    or (
                        self.solar_controller_active
                        and trigger_entity == "solar_controller"
                    )
                )
                if immediate_start or (now - self._pv_above_since).total_seconds() >= 30:
                    _LOGGER.info("[SuperSmart] FV stabile – avvio ricarica solare mode 1")
                    self.solar_controller_active = True
                    await self._set_mode(self._payload_solar)
                    await self._send_limit(6.0)
                    await self._delay(2)
                    await self._authorize()
                    self.charging_mode = CHARGING_MODE_PV_SURPLUS
                    self._reset_pv_counters()
                    self._fv_hygiene_cycles = 0
                    self.async_update_listeners()
                return
            self._pv_above_since = None
            self._pv_above_start_cycles = 0

            # ── 4c. Modulazione FV: charging + solar_active + diff ≥ 0.5 ─────
            if self.solar_controller_active and wb_state == WB_STATE_CHARGING:
                self._pv_below_stop_cycles   = 0
                self._pv_above_start_cycles  = 0
                self._fv_hygiene_cycles      = 0
                wb_w = data.get("wallbox_power_w", 0.0)
                amp_limit = min(max(amp_fv_target, 0.0), DEFAULT_MAX_CHARGE_CURRENT_A)
                amp_limit   = round(amp_limit, 1)
                if wb_w > 500 and amp_limit >= 6:
                    await self._send_limit_if_changed(amp_limit)
                self.async_update_listeners()
                return

        # ── 5. FINE FASCIA F3 ────────────────────────────────────────────────
        # Lo switch abilita la funzione in modo permanente e deve restare ON
        # per la notte successiva. È la singola sessione ``night`` a terminare
        # automaticamente quando la fascia configurata non è più attiva.
        if night_charge_should_stop(
            self.charging_mode,
            wb_state == WB_STATE_CHARGING,
            is_offpeak,
            self.force_charge,
            self.solar_controller_active,
        ):
            _LOGGER.info(
                "[SuperSmart] Fine fascia off-peak – stop ricarica notturna"
            )
            await self._set_mode(self._payload_pause)
            await self._delay(1)
            await self._revoke()
            self.last_stop_reason = STOP_REASON_OFFPEAK_ENDED
            self.charging_mode = CHARGING_MODE_IDLE
            self._reset_pv_counters()
            self._fv_hygiene_cycles = 0
            self.async_update_listeners()
            return

        # ── 6. GESTIONE FASCIA F3 NOTTE – avvio notturno ──────────────────────
        # Con una partenza programmata attiva, l'opzione dedicata permette di
        # sfruttare F3 fino al target veicolo invece del normale target utente.
        #                  + amp (contratto) ≥ 7A + amp_fv < 6A + stato in [waiting, pause]
        if (self.night_charging_enabled
                and self._tariff_enabled
                and is_offpeak
                and sun_below
                and not self.solar_controller_active
                and below_night_target
                and wb_state in WB_STATES_READY):

            # L'automazione "Gestione Fascia" usa il limite contrattuale per
            # decidere l'avvio. Solo la modulazione successiva usa il limite
            # notturno ridotto ("Gestione Carichi").
            amp_contratto = self._contratto_balanced_current(data, use_night_limit=False)
            if amp_contratto >= 7 and amp_fv < 6:
                _LOGGER.info(
                    "[SuperSmart] F3 notte – avvio ricarica notturna mode 2 (SOC %.0f%% < %.0f%%)",
                    vehicle_soc, night_soc_target,
                )
                self.solar_controller_active = False
                await self._send_limit(6.0)
                await self._set_mode(self._payload_normal)
                await self._delay(1)
                await self._authorize()
                self.charging_mode = CHARGING_MODE_NIGHT
                self._reset_pv_counters()
                self._fv_hygiene_cycles = 0
                self.async_update_listeners()
                return

        # ── 7. GESTIONE CARICHI NOTTURNA – modulazione in F3 ──────────────────
        # L'alba impedisce nuovi avvii F3, ma una sessione già in corso
        # deve ancora rispettare il limite notturno e il target effettivo.
        night_session = self.charging_mode == CHARGING_MODE_NIGHT
        if (self.night_charging_enabled
                and self._tariff_enabled
                and is_offpeak
                and (sun_below or night_session)
                and not self.solar_controller_active
                and wb_state == WB_STATE_CHARGING
                and below_night_target):

            amp_contratto = self._contratto_balanced_current(data, use_night_limit=True)

            if amp_contratto >= 6:
                self._pv_below_stop_cycles = 0
                self._night_below_since = None
                await self._send_limit_if_changed(amp_contratto)
                self.async_update_listeners()
                return
            elif self._contratto_balanced_current(
                data, use_night_limit=False
            ) < DEFAULT_PV_STOP_CURRENT_A:
                # Il trigger low_margin_60s delle YAML usa il limite
                # contrattuale anche nel ramo notturno. La modulazione sopra,
                # invece, resta correttamente basata sul limite notturno.
                now = dt_util.now()
                self._night_below_since = self._night_below_since or now
                self._pv_below_stop_cycles = int((now - self._night_below_since).total_seconds() // 30)
                if (now - self._night_below_since).total_seconds() >= 60:
                    _LOGGER.info("[SuperSmart] F3: margine potenza esaurito – stop ricarica")
                    await self._send_limit(6.0)
                    await self._delay_seconds(20)
                    # Rileggi stato dopo delay
                    wb_state_now = self._get_state(self._wallbox_state_entity, WB_STATE_IDLE)
                    v_now        = self._safe_voltage()
                    if wb_state_now == WB_STATE_CHARGING:
                        amp_contratto_now = self._contratto_balanced_current_now(
                            v_now, use_night_limit=False
                        )
                        if amp_contratto_now < DEFAULT_PV_STOP_CURRENT_A:
                            await self._set_mode(self._payload_pause)
                            await self._revoke()
                            self.last_stop_reason = STOP_REASON_LOW_POWER
                            self.charging_mode  = CHARGING_MODE_IDLE
                            self._reset_pv_counters()
                            self._fv_hygiene_cycles = 0
                self.async_update_listeners()
                return
            else:
                self._night_below_since = None
                self._pv_below_stop_cycles = 0

        # Una sessione di rete F3 termina anche con surplus: il normale
        # avvio FV da pausa gestirà la nuova sessione in modalità solare.
        if (self.night_charging_enabled
                and self._tariff_enabled
                and is_offpeak
                and (night_session or (sun_below and amp_fv < 6))
                and not self.solar_controller_active
                and not self.force_charge
                and soc_target_reached(
                    vehicle_soc, soc_valid, night_soc_target
                )
                and wb_state == WB_STATE_CHARGING):
            _LOGGER.info(
                "[SuperSmart] F3: SOC %.0f%% ≥ target effettivo %.0f%% – stop ricarica notturna",
                vehicle_soc, night_soc_target,
            )
            await self._set_mode(self._payload_pause)
            await self._delay(1)
            await self._revoke()
            self.last_stop_reason = STOP_REASON_USER_TARGET
            self.solar_controller_active = False
            self.charging_mode           = CHARGING_MODE_IDLE
            self._reset_pv_counters()
            self._fv_hygiene_cycles      = 0
            self.async_update_listeners()
            return

        # ── 9. USCITA INTELLIGENTE DA FORZA (chiamata quando force_charge → OFF)
        # Gestita in ForceChargeSwitch.async_turn_off() → _handle_force_exit()

        # ── 10. IGIENE CONTROLLER FV – spegne solar_active se inutile ─────────
        # Condizioni YAML: (not forza) and solar_active and stato != 'charging' and amp_fv < 7
        if (not self.force_charge
                and self.solar_controller_active
                and wb_state != WB_STATE_CHARGING
                and amp_fv < DEFAULT_FV_HYGIENE_CURRENT_A):
            now = dt_util.now()
            self._hygiene_since = self._hygiene_since or now
            self._fv_hygiene_cycles = int((now - self._hygiene_since).total_seconds() // 30)
            _LOGGER.debug(
                "[SuperSmart] Igiene FV: controller attivo inutilmente – ciclo %d/2",
                self._fv_hygiene_cycles,
            )
            if (now - self._hygiene_since).total_seconds() >= 60:
                _LOGGER.info("[SuperSmart] Igiene FV – spegne solar_controller_active")
                self.solar_controller_active = False
                self._fv_hygiene_cycles      = 0
                self._hygiene_since = None
                if self.charging_mode == CHARGING_MODE_PV_SURPLUS:
                    self.charging_mode = CHARGING_MODE_IDLE
                self.async_update_listeners()
        else:
            self._fv_hygiene_cycles = 0
            self._hygiene_since = None

        self.async_update_listeners()

    # ── Uscita intelligente da FORZA ──────────────────────────────────────────
    async def _handle_force_exit(self) -> None:
        """
        Chiamata quando FORZA viene disattivata.
        Replica EV - Uscita intelligente da FORZA:
          - continua_fv (amp_fv ≥ 7) → attiva solar_controller
          - continua_notturna (F3 + SOC < target effettivo) → prosegue in F3
          - altrimenti → stop carica
        """
        wb_state = self._get_state(self._wallbox_state_entity, WB_STATE_IDLE)
        if wb_state != WB_STATE_CHARGING:
            return
        if self.master_stop:
            return

        soc, soc_valid = self._get_valid_float(self._soc_entity)
        v_raw          = self._get_float(self._wallbox_voltage_entity, 0.0)
        voltage        = float(max(min(v_raw if v_raw > 0 else 230.0, 260.0), 180.0))
        grid_w         = self._get_float(self._grid_entity)
        wb_w           = abs(self._get_float(self._wallbox_power_entity))
        amp_fv_target  = (wb_w / voltage) + ((-grid_w + self.allowed_import_w) / voltage)
        tariff        = self._get_state(self._tariff_entity, "") if self._tariff_enabled else ""
        is_offpeak    = tariff == self._tariff_offpeak
        continua_notturna = (
            self.night_charging_enabled
            and is_offpeak
            and soc_below_target(
                soc,
                soc_valid,
                self._night_soc_target(),
                self.allow_charging_without_soc,
            )
        )
        continua_fv = (
            (soc_valid or self.allow_charging_without_soc)
            and amp_fv_target >= DEFAULT_PV_START_CURRENT_A
        )

        # Stesso ordine del choose YAML: la prosecuzione F3 ha precedenza sul
        # FV quando entrambe le condizioni sono vere.
        if continua_notturna:
            _LOGGER.info("[SuperSmart] Uscita FORZA: F3 notturna – continua ricarica grid")
            self.charging_mode = CHARGING_MODE_NIGHT
        elif continua_fv:
            _LOGGER.info("[SuperSmart] Uscita FORZA: surplus FV disponibile – attiva solar controller")
            self.solar_controller_active = True
            self.charging_mode           = CHARGING_MODE_PV_SURPLUS
        else:
            _LOGGER.info("[SuperSmart] Uscita FORZA: nessuna condizione – stop ricarica")
            self.last_stop_reason = STOP_REASON_MANUAL
            await self._set_mode(self._payload_pause)
            await self._revoke()
            self.solar_controller_active = False
            self.charging_mode           = CHARGING_MODE_IDLE

        self._reset_pv_counters()
        self.async_update_listeners()

    # ── Helpers calcolo corrente ───────────────────────────────────────────────
    def _contratto_balanced_current(self, data: dict[str, Any], use_night_limit: bool) -> float:
        """
        Corrente massima che non supera il limite di potenza.
        Replica la formula YAML di Gestione Fascia e Gestione Carichi:
          margine_w = max(limite_w - potenza_casa, 0)
          amp = margine_w / v_grid
        Potenza casa = potenza_tot - potenza_wallbox (NON usa grid+pv come il coordinatore originale).
        """
        voltage     = data.get("wallbox_voltage_v", 230.0)
        # limite_w: notturno (ev_limite_notturno_w) o contratto completo
        if use_night_limit:
            limite_w = self.night_power_limit_w
        else:
            limite_w = self._contract_power_w
        return balanced_current(
            limite_w,
            data.get("total_power_w", 0.0),
            data.get("wallbox_power_w", 0.0),
            voltage,
            DEFAULT_MAX_LOAD_CURRENT_A,
        )

    def _contratto_balanced_current_now(self, voltage: float, use_night_limit: bool) -> float:
        """
        Versione sincrona per ricalcolo intra-ciclo (dopo delay in stop-soft).
        Usa la stessa formula di _contratto_balanced_current:
          potenza_istantanea = total_power_entity  oppure  grid_w + pv_w
          potenza_casa       = potenza_istantanea - wallbox_potenza
        """
        wallbox_w = abs(self._get_float(self._wallbox_power_entity))
        if self._total_power_entity:
            total_w = self._get_float(self._total_power_entity)
        else:
            grid_w = self._get_float(self._grid_entity)
            pv_w   = self._get_float(self._pv_entity)
            total_w = grid_w + pv_w
        limite_w  = self.night_power_limit_w if use_night_limit else self._contract_power_w
        return balanced_current(
            limite_w, total_w, wallbox_w, voltage, DEFAULT_MAX_LOAD_CURRENT_A
        )

    def _safe_voltage(self) -> float:
        v_raw = self._get_float(self._wallbox_voltage_entity, 0.0)
        return clamp_voltage(v_raw)

    def _reset_pv_counters(self) -> None:
        self._pv_below_stop_cycles  = 0
        self._pv_above_start_cycles = 0
        self._pv_above_since = None
        self._pv_below_since = None
        self._force_below_since = None
        self._night_below_since = None

    def async_update_listeners(self) -> None:
        """Aggiorna le entità e persiste gli helper interni con debounce."""
        self._refresh_target_estimates()
        super().async_update_listeners()
        self._schedule_save()

    def _refresh_target_estimates(self) -> None:
        """Allinea target e stime anche dopo un cambio modalità interno."""
        if not self.data:
            return
        target_soc = self._active_soc_target()
        self.data["target_soc_active"] = target_soc
        if not self.data.get("vehicle_soc_valid", False):
            self.data["remaining_minutes"] = None
            self.data["charge_end_time"] = None
            return
        soc = float(self.data.get("vehicle_soc", 0.0))
        remaining_min = charging_time_minutes(
            soc,
            target_soc,
            self._battery_capacity_kwh,
            float(self.data.get("wallbox_power_w", 0.0)),
        )
        self.data["remaining_minutes"] = remaining_min
        self.data["charge_end_time"] = (
            dt_util.now() + timedelta(minutes=remaining_min)
            if remaining_min is not None
            else None
        )

    async def async_set_battery_capacity(self, value: float) -> None:
        """Update usable battery capacity and persist it in config options."""
        capacity = round(float(value), 1)
        self._battery_capacity_kwh = capacity
        self.async_update_listeners()
        options = {**self.entry.options, CONF_BATTERY_CAPACITY_KWH: capacity}
        self.hass.config_entries.async_update_entry(self.entry, options=options)

    def _schedule_save(self) -> None:
        if self._save_task and not self._save_task.done():
            self._save_task.cancel()
        self._save_task = self.hass.async_create_task(self._delayed_save())

    async def _delayed_save(self) -> None:
        task = asyncio.current_task()
        try:
            await asyncio.sleep(1)
            await self._save_state()
        except asyncio.CancelledError:
            return
        finally:
            if self._save_task is task:
                self._save_task = None

    async def _save_state(self) -> None:
        await self._store.async_save({
            "master_stop": self.master_stop,
            "force_charge": self.force_charge,
            "solar_controller_active": self.solar_controller_active,
            "night_charging_enabled": self.night_charging_enabled,
            "user_soc_target": self.user_soc_target,
            "vehicle_soc_target": self.vehicle_soc_target,
            "allowed_import_w": self.allowed_import_w,
            "night_power_limit_w": self.night_power_limit_w,
            "contract_power_w": self._contract_power_w,
            "last_limit_sent_a": self.last_limit_sent_a,
            "charging_mode": self.charging_mode,
            "last_stop_reason": self.last_stop_reason,
            "last_valid_vehicle_soc": self.last_valid_vehicle_soc,
            "last_valid_vehicle_soc_at": (
                self.last_valid_vehicle_soc_at.isoformat()
                if self.last_valid_vehicle_soc_at is not None
                else None
            ),
            "live_clear_at": (
                self._live_clear_at.isoformat()
                if self._live_clear_at is not None
                else None
            ),
            "scheduled_departure_enabled": self.scheduled_departure_enabled,
            "departure_time": (
                self.departure_time.isoformat() if self.departure_time else None
            ),
            "departure_time_draft": (
                self.departure_time_draft.isoformat()
                if self.departure_time_draft
                else None
            ),
            "departure_stabilized_start": (
                self._departure_stabilized_start.isoformat()
                if self._departure_stabilized_start
                else None
            ),
            "departure_later_candidate_since": (
                self._departure_later_candidate_since.isoformat()
                if self._departure_later_candidate_since
                else None
            ),
            "departure_active_deadline": (
                self._departure_active_deadline.isoformat()
                if self._departure_active_deadline
                else None
            ),
            "departure_consumed": self.departure_consumed,
        })

    async def async_set_departure_time(self, value: datetime) -> None:
        """Imposta una nuova scadenza e riattiva il piano."""
        if value.tzinfo is None:
            value = dt_util.as_local(value.replace(tzinfo=dt_util.UTC))
        if self.departure_time != value:
            self._reset_departure_planning_state(clear_samples=True)
        self.departure_time = value
        self.departure_time_draft = value
        self.departure_consumed = False
        self._departure_risk_reason = None
        self._departure_risk_since = None
        self._departure_risk_notified = False
        await self._save_state()
        await self.async_update_charging_logic(trigger_entity="departure_time")

    async def async_set_departure_time_draft(self, value: datetime) -> None:
        """Memorizza una bozza senza modificare il piano di ricarica."""
        if value.tzinfo is None:
            value = dt_util.as_local(value.replace(tzinfo=dt_util.UTC))
        self.departure_time_draft = value
        await self._save_state()
        self.async_update_listeners()

    async def async_confirm_departure_time(self) -> None:
        """Conferma la bozza e attiva il piano con un solo ricalcolo."""
        now = dt_util.now()
        if not departure_draft_is_valid(self.departure_time_draft, now):
            raise ServiceValidationError(
                "The scheduled departure must be in the future"
            )
        if (
            self.departure_time != self.departure_time_draft
            or not self.scheduled_departure_enabled
        ):
            self._reset_departure_planning_state(clear_samples=True)
        self.departure_time = self.departure_time_draft
        self.scheduled_departure_enabled = True
        self.departure_consumed = False
        self._departure_risk_reason = None
        self._departure_risk_since = None
        self._departure_risk_notified = False
        await self._save_state()
        await self.async_update_charging_logic(
            trigger_entity="departure_time_confirmed"
        )

    async def async_cancel_departure_time_edit(self) -> None:
        """Annulla la modifica e ripristina nella bozza il valore attivo."""
        self.departure_time_draft = self.departure_time
        await self._save_state()
        self.async_update_listeners()

    async def async_set_scheduled_departure_enabled(self, enabled: bool) -> None:
        """Attiva/disattiva la modalità senza richiedere un riavvio."""
        if self.scheduled_departure_enabled != enabled:
            self._reset_departure_planning_state(clear_samples=True)
        self.scheduled_departure_enabled = enabled
        if enabled:
            self.departure_consumed = False
        await self._save_state()
        await self.async_update_charging_logic(trigger_entity="scheduled_departure")

    async def _handle_departure_risk_notification(
        self, data: dict[str, Any], now: datetime
    ) -> None:
        """Invia una sola segnalazione dopo cinque minuti di rischio stabile."""
        reason = data.get("departure_risk_reason")
        if not reason:
            if (
                self._departure_risk_notified
                and self._departure_recovery_notifications
                and self.scheduled_departure_enabled
                and self.departure_time is not None
            ):
                english = (
                    self._notification_language == "en"
                    or (
                        self._notification_language == NOTIFICATION_LANGUAGE_AUTO
                        and str(self.hass.config.language).lower().startswith("en")
                    )
                )
                await self._notify(*(
                    (
                        "Scheduled departure recovered",
                        "The charging plan is compatible with the departure time again.",
                    ) if english else (
                        "Partenza programmata ripristinata",
                        "Il piano di ricarica è nuovamente compatibile con l'orario di partenza.",
                    )
                ))
            self._departure_risk_reason = None
            self._departure_risk_since = None
            self._departure_risk_notified = False
            return
        if reason != self._departure_risk_reason:
            self._departure_risk_reason = reason
            self._departure_risk_since = now
            self._departure_risk_notified = False
            return
        if (
            self._departure_risk_notifications
            and self._notify_services
            and not self._departure_risk_notified
            and self._departure_risk_since is not None
            and (now - self._departure_risk_since).total_seconds()
            >= DEPARTURE_RISK_CONFIRM_SECONDS
        ):
            departure = self.departure_time.astimezone().strftime("%H:%M") if self.departure_time else "N/A"
            english = (
                self._notification_language == "en"
                or (
                    self._notification_language == NOTIFICATION_LANGUAGE_AUTO
                    and str(self.hass.config.language).lower().startswith("en")
                )
            )
            await self._notify(*(
                (
                    "Scheduled departure at risk",
                    f"The {self.vehicle_soc_target:.0f}% target may not be reached by {departure}.",
                ) if english else (
                    "Partenza programmata a rischio",
                    f"Il target {self.vehicle_soc_target:.0f}% potrebbe non essere raggiunto entro le {departure}.",
                )
            ))
            self._departure_risk_notified = True

    # ── Eventi, sync target e notifiche ──────────────────────────────────────
    def _cancel_departure_on_unplug(self) -> None:
        """Discard the current plan only on an explicit unplug transition."""
        self.scheduled_departure_enabled = False
        self.departure_time = self.departure_time_draft = None
        self.departure_consumed = False
        self._reset_departure_planning_state(clear_samples=True)
        self._departure_risk_reason = None
        self._departure_risk_since = None
        self._departure_risk_notified = False
        self._refresh_departure_plan(self.data if self.data is not None else {})
        self.vehicle_soc_target = float(DEFAULT_VEHICLE_SOC_TARGET)
        if self._charge_limit_entity:
            self._queue_vehicle_limit_sync(self.vehicle_soc_target, unplug_reset=True)
        self.async_update_listeners()

    def schedule_state_change(self, entity_id: str, old_state: str, new_state: str) -> None:
        """Debounce degli eventi HA senza cancellare una decisione già in corso."""
        if entity_id == self._wallbox_state_entity and old_state != new_state:
            if new_state == WB_STATE_IDLE:
                if (
                    self._departure_reset_on_unplug
                    and self.scheduled_departure_enabled
                    and self.departure_time is not None
                    and (old_state == WB_STATE_CHARGING or old_state in WB_STATES_READY)
                ):
                    self._cancel_departure_on_unplug()
                reset_target = min(
                    self._default_user_soc_target, self.vehicle_soc_target
                )
                if self.user_soc_target != reset_target:
                    self.user_soc_target = reset_target
                    self.async_update_listeners()
            if new_state == WB_STATE_CHARGING:
                self.last_stop_reason = STOP_REASON_NONE
            elif (
                old_state == WB_STATE_CHARGING
                and self.last_stop_reason == STOP_REASON_NONE
            ):
                self.last_stop_reason = STOP_REASON_EXTERNAL
            self._schedule_charge_notification(old_state, new_state)
            self._schedule_live_activity_transition(old_state, new_state)

        # Auto/MySkoda -> integrazione: nessun ritardo. Se durante l'attesa di
        # un comando HA arriva un valore diverso dall'auto, replica `mode:
        # restart` del vecchio YAML: annulla il comando in attesa e accetta
        # immediatamente il valore dell'auto. Un valore uguale a quello
        # richiesto è invece la conferma del nostro comando.
        if entity_id == self._charge_limit_entity:
            car_limit, car_limit_valid = self._get_valid_float(entity_id)
            if car_limit_valid:
                requested = self._vehicle_limit_requested_value
                if (
                    self._vehicle_limit_sync_pending
                    and requested is not None
                    and car_limit != requested
                ):
                    if (
                        self._vehicle_limit_sync_task
                        and not self._vehicle_limit_sync_task.done()
                    ):
                        self._vehicle_limit_sync_task.cancel()
                    self._vehicle_limit_sync_task = None
                    self._vehicle_limit_sync_pending = False
                    self._vehicle_limit_requested_value = None

                if not self._vehicle_limit_sync_pending or car_limit == requested:
                    self.vehicle_soc_target = car_limit
                    if self.user_soc_target > car_limit:
                        self.user_soc_target = car_limit
                    self.async_update_listeners()

        if self._state_change_task and not self._state_change_task.done():
            self._state_change_task.cancel()
        self._state_change_task = self.hass.async_create_task(
            self._debounced_logic(entity_id)
        )

    async def _debounced_logic(self, trigger_entity: str) -> None:
        task = asyncio.current_task()
        try:
            await asyncio.sleep(0.5)
        except asyncio.CancelledError:
            return
        finally:
            if self._state_change_task is task:
                self._state_change_task = None
        await self.async_update_charging_logic(trigger_entity=trigger_entity)

    async def async_set_vehicle_soc_target(self, value: float) -> None:
        """Schedule HA -> vehicle sync after 3 seconds; latest value wins."""
        self.vehicle_soc_target = value
        if self.user_soc_target > value:
            self.user_soc_target = value

        if self._charge_limit_entity:
            self._queue_vehicle_limit_sync(value)

        self.async_update_listeners()
        self.hass.async_create_task(self.async_update_charging_logic())

    def _queue_vehicle_limit_sync(self, value: float, *, unplug_reset: bool = False) -> None:
        if self._vehicle_limit_sync_task and not self._vehicle_limit_sync_task.done():
            self._vehicle_limit_sync_task.cancel()
        self._vehicle_limit_sync_pending = True
        self._vehicle_limit_requested_value = value
        self._vehicle_limit_sync_task = self.hass.async_create_task(
            self._delayed_vehicle_soc_target_sync(value, unplug_reset=unplug_reset)
        )

    async def _delayed_vehicle_soc_target_sync(
        self, value: float, *, unplug_reset: bool = False
    ) -> None:
        """Send only the latest HA target after the 3-second activation delay."""
        task = asyncio.current_task()
        try:
            await asyncio.sleep(3)
            if unplug_reset:
                current, valid = self._get_valid_float(self._charge_limit_entity)
                if (
                    self._get_state(self._wallbox_state_entity) != WB_STATE_IDLE
                    or self.departure_time is not None
                    or not valid
                ):
                    return
            else:
                current = self._get_float(self._charge_limit_entity, value)
            if current == value:
                return
            domain = self._charge_limit_entity.split(".", 1)[0]
            await self.hass.services.async_call(
                domain,
                "set_value",
                {"entity_id": self._charge_limit_entity, "value": value},
                blocking=True,
            )
        except asyncio.CancelledError:
            return
        finally:
            if self._vehicle_limit_sync_task is task:
                self._vehicle_limit_sync_task = None
                self._vehicle_limit_sync_pending = False
                self._vehicle_limit_requested_value = None

    def _schedule_charge_notification(self, old_state: str, new_state: str) -> None:
        if not self._notifications_enabled or not self._notify_services:
            return
        if new_state == WB_STATE_CHARGING:
            task = self.hass.async_create_task(self._notify_charge_started())
        elif old_state == WB_STATE_CHARGING:
            task = self.hass.async_create_task(self._notify_charge_stopped())
        else:
            return
        self._notification_tasks.add(task)
        task.add_done_callback(self._notification_tasks.discard)

    def _schedule_live_activity_transition(
        self, old_state: str, new_state: str
    ) -> None:
        """Start or finish the phone activity after a stable wallbox transition."""
        if not self._live_activity_enabled or not self._live_activity_services:
            return
        if new_state == WB_STATE_CHARGING and old_state != WB_STATE_CHARGING:
            if self._live_clear_task and not self._live_clear_task.done():
                self._live_clear_task.cancel()
            self._live_clear_at = None
            self._schedule_save()
            if self._live_start_task and not self._live_start_task.done():
                self._live_start_task.cancel()
            self._live_start_task = self.hass.async_create_task(
                self._start_live_activity_after_delay()
            )
        elif old_state == WB_STATE_CHARGING and new_state != WB_STATE_CHARGING:
            if self._live_start_task and not self._live_start_task.done():
                self._live_start_task.cancel()
            task = self.hass.async_create_task(
                self._finish_live_activity_after_delay()
            )
            self._notification_tasks.add(task)
            task.add_done_callback(self._notification_tasks.discard)

    async def _start_live_activity_after_delay(self) -> None:
        """Wait for a stable charge before using the push-to-start budget."""
        task = asyncio.current_task()
        try:
            await asyncio.sleep(LIVE_ACTIVITY_START_DELAY_SECONDS)
            if self._get_state(
                self._wallbox_state_entity, WB_STATE_IDLE
            ) != WB_STATE_CHARGING:
                return
            await self.async_refresh()
            if not self.last_update_success:
                return
            self._live_activity_active = True
            await self._send_live_activity(silent=False)
        except asyncio.CancelledError:
            return
        finally:
            if self._live_start_task is task:
                self._live_start_task = None

    async def _maybe_update_live_activity(self) -> None:
        """Update only on meaningful changes and with a coarse rate limit."""
        if not self._live_activity_enabled or not self._live_activity_services:
            return
        if self._get_state(
            self._wallbox_state_entity, WB_STATE_IDLE
        ) != WB_STATE_CHARGING:
            return

        # Resume an activity after a Home Assistant/integration reload.  The
        # stable tag updates the existing phone activity instead of duplicating it.
        if not self._live_activity_active:
            if not self._live_start_task or self._live_start_task.done():
                self._live_start_task = self.hass.async_create_task(
                    self._start_live_activity_after_delay()
                )
            return

        # In event-only mode the activity is sent when charging starts and
        # when it ends.  Avoid every intermediate push (including silent
        # pushes), which can otherwise be mirrored as alerts by Apple Watch.
        if self._live_activity_update_mode == LIVE_ACTIVITY_UPDATE_EVENTS_ONLY:
            return

        data = self.data or {}
        soc_value = data.get("vehicle_soc")
        soc_valid = bool(data.get("vehicle_soc_valid")) and soc_value is not None
        bucket = (
            soc_bucket(float(soc_value), self._live_activity_soc_step)
            if soc_valid
            else None
        )
        mode = self._notification_mode()
        target = int(data.get("target_soc_active", self.user_soc_target))
        end_time = data.get("charge_end_time")
        meaningful = (
            soc_valid != self._live_last_soc_valid
            or bucket != self._live_last_soc_bucket
            or mode != self._live_last_mode
            or target != self._live_last_target
            or end_time_shifted(
                self._live_last_end_time,
                end_time if isinstance(end_time, datetime) else None,
                LIVE_ACTIVITY_END_SHIFT_MINUTES,
            )
        )
        if not meaningful:
            return

        now = dt_util.now()
        urgent = (
            soc_valid != self._live_last_soc_valid
            or mode != self._live_last_mode
            or target != self._live_last_target
        )
        if (
            not urgent
            and self._live_last_update_at is not None
            and (now - self._live_last_update_at).total_seconds()
            < LIVE_ACTIVITY_MIN_UPDATE_SECONDS
        ):
            return
        await self._send_live_activity(silent=True)

    async def _send_live_activity(self, *, silent: bool) -> None:
        """Send or update the activity on every selected Companion App."""
        data = self.data or {}
        mode = self._notification_mode()
        defaults = notification_defaults(
            self._notification_language, self.hass.config.language
        )
        mode_label = defaults["live_modes"].get(
            mode, defaults["live_modes"]["sconosciuta"]
        )
        soc_valid = bool(data.get("vehicle_soc_valid"))
        soc = int(float(data.get("vehicle_soc", 0))) if soc_valid else None
        target = int(data.get("target_soc_active", self.user_soc_target))
        end_time = data.get("charge_end_time")
        charge_end_time = (
            dt_util.as_local(end_time).strftime("%H:%M")
            if isinstance(end_time, datetime)
            else "N/A"
        )
        context = {
            "instance": self.entry.title,
            "mode": mode_label,
            "soc": soc if soc is not None else "N/A",
            "target": target,
            "time_remaining": "N/A" if not soc_valid else "—",
            "charge_end_time": charge_end_time,
            "reason": "",
        }
        if soc_valid:
            template_key = {
                "fv_surplus": CONF_LIVE_MESSAGE_PV,
                "notturna_f3": CONF_LIVE_MESSAGE_NIGHT,
                "forza": CONF_LIVE_MESSAGE_FORCE,
                "partenza_programmata": CONF_LIVE_MESSAGE_DEPARTURE,
            }.get(mode, CONF_LIVE_MESSAGE_UNKNOWN)
        else:
            template_key = CONF_LIVE_MESSAGE_NO_SOC
        message = self._render_live_template(template_key, context, defaults)
        critical_text = (
            self._render_live_template(CONF_LIVE_CRITICAL_TEXT, context, defaults)
            if soc_valid
            else "SOC N/A"
        )
        payload = build_live_payload(
            title=self._live_activity_title,
            message=message,
            tag=self._live_activity_tag,
            soc=soc,
            target=target,
            mode=mode,
            remaining_minutes=None,
            dashboard_url=self._live_activity_dashboard_url,
            silent=silent,
            critical_text=critical_text,
        )
        await self._notify_services_call(self._live_activity_services, payload)
        self._live_activity_active = True
        self._live_last_soc_bucket = (
            soc_bucket(soc, self._live_activity_soc_step) if soc is not None else None
        )
        self._live_last_soc_valid = soc_valid
        self._live_last_mode = mode
        self._live_last_target = target
        self._live_last_end_time = end_time if isinstance(end_time, datetime) else None
        self._live_last_update_at = dt_util.now()

    async def _finish_live_activity_after_delay(self) -> None:
        await asyncio.sleep(15)
        if self._get_state(
            self._wallbox_state_entity, WB_STATE_IDLE
        ) == WB_STATE_CHARGING:
            return
        if self._live_activity_end_behavior == LIVE_ACTIVITY_END_IMMEDIATE:
            await self._clear_live_activity()
            self._live_activity_active = False
            self._live_clear_at = None
            self._schedule_save()
            return
        data = self.data or {}
        defaults = notification_defaults(
            self._notification_language, self.hass.config.language
        )
        soc_value = data.get("vehicle_soc")
        soc = int(float(soc_value)) if data.get("vehicle_soc_valid") else None
        mode = self._live_last_mode or self._notification_mode()
        target = int(
            self._live_last_target
            if self._live_last_target is not None
            else data.get("target_soc_active", self.user_soc_target)
        )
        reason = defaults["stop_reasons"].get(
            self.last_stop_reason,
            defaults["stop_reasons"][STOP_REASON_NONE],
        )
        context = {
            "instance": self.entry.title,
            "mode": defaults["live_modes"].get(mode, defaults["live_modes"]["sconosciuta"]),
            "soc": soc if soc is not None else "N/A",
            "target": target,
            "time_remaining": "N/A" if soc is None else "—",
            "charge_end_time": "N/A" if soc is None else "—",
            "reason": reason,
        }
        stop_template_key = {
            STOP_REASON_MASTER_STOP: CONF_LIVE_STOP_MASTER,
            STOP_REASON_VEHICLE_TARGET: CONF_LIVE_STOP_VEHICLE_TARGET,
            STOP_REASON_USER_TARGET: CONF_LIVE_STOP_USER_TARGET,
            STOP_REASON_LOW_POWER: CONF_LIVE_STOP_LOW_POWER,
            STOP_REASON_PV_LOST: CONF_LIVE_STOP_PV_LOST,
            STOP_REASON_OFFPEAK_ENDED: CONF_LIVE_STOP_OFFPEAK_ENDED,
            STOP_REASON_EXTERNAL: CONF_LIVE_STOP_EXTERNAL,
            STOP_REASON_MANUAL: CONF_LIVE_STOP_MANUAL,
        }.get(self.last_stop_reason, CONF_LIVE_STOP_NONE)
        payload = build_live_payload(
            title=self._live_activity_title,
            message=self._render_live_template(stop_template_key, context, defaults),
            tag=self._live_activity_tag,
            soc=soc,
            target=target,
            mode=mode,
            remaining_minutes=None,
            dashboard_url=self._live_activity_dashboard_url,
            silent=False,
            critical_text=(
                self._render_live_template(CONF_LIVE_CRITICAL_TEXT, context, defaults)
                if soc is not None
                else "SOC N/A"
            ),
        )
        await self._notify_services_call(self._live_activity_services, payload)
        self._live_activity_active = False
        self._live_clear_at = None
        if self._live_activity_end_behavior == LIVE_ACTIVITY_END_AUTOMATIC:
            self._live_clear_at = dt_util.now() + timedelta(
                minutes=max(1, self._live_activity_clear_minutes)
            )
            self._live_clear_task = self.hass.async_create_task(
                self._clear_live_activity_after_delay()
            )
        self._schedule_save()

    def _render_live_template(
        self, key: str, context: dict[str, Any], defaults: dict[str, Any]
    ) -> str:
        """Render a custom Live Activity message or its localized default."""
        template = defaults["live_templates"][key]
        if self._live_activity_customize:
            template = self._live_activity_templates.get(key) or template
        try:
            return render_notification_template(template, context)
        except ValueError:
            _LOGGER.warning("Template Live Activity non valido; uso il testo predefinito")
            return render_notification_template(defaults["live_templates"][key], context)

    async def _clear_live_activity_after_delay(self) -> None:
        task = asyncio.current_task()
        try:
            if self._live_clear_at is None:
                return
            await asyncio.sleep(
                max(0.0, (self._live_clear_at - dt_util.now()).total_seconds())
            )
            if self._get_state(
                self._wallbox_state_entity, WB_STATE_IDLE
            ) == WB_STATE_CHARGING:
                self._live_clear_at = None
                self._schedule_save()
                return
            await self._clear_live_activity()
            self._live_clear_at = None
            self._schedule_save()
        except asyncio.CancelledError:
            return
        finally:
            if self._live_clear_task is task:
                self._live_clear_task = None

    async def _clear_live_activity(self) -> None:
        """Close the activity on every configured Companion App."""
        await self._notify_services_call(
            self._live_activity_services,
            {
                "message": "clear_notification",
                "data": {"tag": self._live_activity_tag},
            },
        )

    async def _notify_charge_started(self) -> None:
        await asyncio.sleep(10)
        if self._get_state(self._wallbox_state_entity, WB_STATE_IDLE) != WB_STATE_CHARGING:
            return
        mode = self._notification_mode()
        self._last_notified_mode = mode
        soc_value, soc_valid = self._get_valid_float(self._soc_entity)
        soc: int | str = int(soc_value) if soc_valid else "N/A"
        target = int(
            self._night_soc_target()
            if mode == "notturna_f3"
            else self.vehicle_soc_target
        )
        self._last_notified_target = target
        defaults = notification_defaults(
            self._notification_language, self.hass.config.language
        )
        context = self._notification_context(mode, soc, target, defaults)
        await self._notify_from_template(
            "start", context, defaults, soc_valid=soc_valid
        )

    async def _notify_charge_stopped(self) -> None:
        await asyncio.sleep(15)
        if self._get_state(self._wallbox_state_entity, WB_STATE_IDLE) == WB_STATE_CHARGING:
            return
        mode = self._last_notified_mode
        soc_value, soc_valid = self._get_valid_float(self._soc_entity)
        soc: int | str = int(soc_value) if soc_valid else "N/A"
        target = self._last_notified_target
        if target is None:
            target = int(
                self._night_soc_target()
                if mode == "notturna_f3"
                else self.vehicle_soc_target
            )
        defaults = notification_defaults(
            self._notification_language, self.hass.config.language
        )
        context = self._notification_context(mode, soc, target, defaults)
        await self._notify_from_template(
            "stop", context, defaults, soc_valid=soc_valid
        )
        self._last_notified_mode = "sconosciuta"
        self._last_notified_target = None

    def _notification_context(
        self,
        mode: str,
        soc: int | str,
        target: int,
        defaults: dict[str, Any],
    ) -> dict[str, Any]:
        """Build values exposed to optional user notification templates."""
        remaining = (self.data or {}).get("remaining_minutes")
        if remaining is None:
            time_remaining = "—"
        else:
            hours, minutes = divmod(max(0, int(remaining)), 60)
            time_remaining = f"{hours}h {minutes:02d}m" if hours else f"{minutes}m"
        end_time = (self.data or {}).get("charge_end_time")
        charge_end_time = (
            dt_util.as_local(end_time).strftime("%H:%M")
            if isinstance(end_time, datetime)
            else "—"
        )
        labels = defaults["modes"]
        return {
            "instance": self.entry.title,
            "mode": labels.get(mode, labels["sconosciuta"]),
            "soc": soc,
            "target": target,
            "time_remaining": time_remaining,
            "charge_end_time": charge_end_time,
        }

    async def _notify_from_template(
        self,
        event: str,
        context: dict[str, Any],
        defaults: dict[str, Any],
        *,
        soc_valid: bool = True,
    ) -> None:
        """Render localized defaults or the user's optional templates."""
        title_key = f"{event}_title"
        message_key = f"{event}_message"
        title_template = defaults[title_key]
        default_message_key = (
            message_key if soc_valid else f"{message_key}_no_soc"
        )
        message_template = defaults[default_message_key]
        if self._notification_customize:
            title_template = self._notification_templates.get(title_key) or title_template
            message_template = self._notification_templates.get(message_key) or message_template
        try:
            title = render_notification_template(title_template, context)
            message = render_notification_template(message_template, context)
        except ValueError:
            _LOGGER.warning("Template notifica non valido; uso il testo predefinito")
            title = render_notification_template(defaults[title_key], context)
            message = render_notification_template(defaults[default_message_key], context)
        await self._notify(title, message)

    def _notification_mode(self) -> str:
        if self.force_charge or self.charging_mode == CHARGING_MODE_FORCE:
            return "forza"
        if self.charging_mode == CHARGING_MODE_DEPARTURE:
            return "partenza_programmata"
        wb_mode = self._get_state(self._wallbox_mode_entity, "").lower()
        if self.solar_controller_active or wb_mode in ("solar", "solare"):
            return "fv_surplus"
        if self._get_state(self._tariff_entity, "") == self._tariff_offpeak:
            return "notturna_f3"
        return "sconosciuta"

    async def _notify(self, title: str, message: str) -> None:
        await self._notify_services_call(
            self._notify_services,
            {"title": title, "message": message},
        )

    async def _notify_services_call(
        self,
        services: list[str],
        payload: dict[str, Any],
    ) -> None:
        """Call selected notify actions with a standard or live payload."""
        for notify_service in services:
            try:
                domain, service = notify_service.split(".", 1)
            except ValueError:
                _LOGGER.warning("Servizio notifica non valido: %s", notify_service)
                continue
            if domain != "notify" or not self.hass.services.has_service(domain, service):
                _LOGGER.warning("Servizio notifica non disponibile: %s", notify_service)
                continue
            try:
                await self.hass.services.async_call(
                    domain,
                    service,
                    payload,
                    blocking=False,
                )
            except Exception:  # noqa: BLE001 - one phone must not stop the controller
                _LOGGER.exception(
                    "Errore durante l'invio della notifica a %s", notify_service
                )

    async def async_shutdown(self) -> None:
        # An options save reloads the entry.  Clear the old activity only on
        # phones that were disabled or removed; unchanged targets keep the
        # stable tag and are resumed by the new coordinator without flicker.
        latest = {**self.entry.data, **self.entry.options}
        latest_enabled = bool(latest.get(CONF_LIVE_ACTIVITY_ENABLED, False))
        latest_services = latest.get(CONF_LIVE_ACTIVITY_SERVICES, [])
        if isinstance(latest_services, str):
            latest_services = [latest_services]
        retained = set(latest_services) if latest_enabled else set()
        latest_title = str(
            latest.get(CONF_LIVE_ACTIVITY_TITLE, self.entry.title)
        ).strip() or self.entry.title
        # Il titolo è statico per tutta la vita dell'attività. Se cambia,
        # chiudi quella corrente e lascia che il nuovo coordinator la riapra.
        if latest_title != self._live_activity_title:
            retained = set()
        removed_services = [
            service
            for service in self._live_activity_services
            if service not in retained
        ]
        if removed_services:
            await self._notify_services_call(
                removed_services,
                {
                    "message": "clear_notification",
                    "data": {"tag": self._live_activity_tag},
                },
            )
        if self._state_change_task and not self._state_change_task.done():
            self._state_change_task.cancel()
        if (
            self._vehicle_limit_sync_task
            and not self._vehicle_limit_sync_task.done()
        ):
            self._vehicle_limit_sync_task.cancel()
        for task in list(self._notification_tasks):
            task.cancel()
        if self._live_start_task and not self._live_start_task.done():
            self._live_start_task.cancel()
        if self._live_clear_task and not self._live_clear_task.done():
            self._live_clear_task.cancel()
        if self._save_task and not self._save_task.done():
            self._save_task.cancel()
        await self._save_state()
        await super().async_shutdown()

    async def _publish_energy_data(self, data: dict[str, Any]) -> None:
        """Replica i tre publish di "Prism - Invio Dati Energia"."""
        if not (self._mqtt_enabled and self._energy_publish_enabled):
            return
        values = (
            (self._topic_power_grid, data.get("grid_power_w", 0.0)),
            (self._topic_power_solar, data.get("pv_power_w", 0.0)),
            (self._topic_power_house, data.get("total_power_w", 0.0)),
        )
        for topic, value in values:
            if topic:
                try:
                    await mqtt.async_publish(
                        self.hass, topic, str(round(float(value))), qos=0
                    )
                except Exception as err:  # broker non disponibile: prossimo ciclo
                    _LOGGER.warning(
                        "[SuperSmart] Publish telemetria MQTT fallito su %s: %s",
                        topic,
                        err,
                    )

    # ── Comandi MQTT ──────────────────────────────────────────────────────────
    async def _authorize(self) -> None:
        """
        Autorizza ricarica.
        Se configurata un'entità button HA (Silla Prism), usa button.press.
        Altrimenti pubblica su topic MQTT generico.
        """
        self.last_authorization_ts = dt_util.now()
        if self._button_authorize_entity:
            await self._press_button(self._button_authorize_entity)
            _LOGGER.debug("[SuperSmart] Authorize → button.press %s", self._button_authorize_entity)
        elif self._mqtt_enabled:
            await mqtt.async_publish(self.hass, self._topic_authorize, "1", qos=1)
            _LOGGER.debug("[SuperSmart] Authorize → MQTT %s", self._topic_authorize)

    async def _revoke(self) -> None:
        """
        Revoca autorizzazione.
        Se configurata un'entità button HA (Silla Prism), usa button.press.
        Altrimenti pubblica su topic MQTT generico.
        """
        self.last_revoke_ts = dt_util.now()
        if self._button_revoke_entity:
            await self._press_button(self._button_revoke_entity)
            _LOGGER.debug("[SuperSmart] Revoke → button.press %s", self._button_revoke_entity)
        elif self._mqtt_enabled:
            await mqtt.async_publish(self.hass, self._topic_revoke, "1", qos=1)
            _LOGGER.debug("[SuperSmart] Revoke → MQTT %s", self._topic_revoke)

    async def _press_button(self, entity_id: str) -> None:
        """Preme un'entità button in HA (replica action: button.press)."""
        await self.hass.services.async_call(
            "button", "press", {"entity_id": entity_id}, blocking=True
        )

    async def _send_limit(self, current_a: float) -> None:
        """Invia limite corrente via MQTT. Salva last_limit_sent_a."""
        # La YAML usa float con 1 decimale: "6.0", "7.5" ecc. (NON int clamped)
        clamped = round(
            min(DEFAULT_MAX_LOAD_CURRENT_A, max(DEFAULT_MIN_CHARGE_CURRENT_A, current_a)),
            1,
        )
        if self._mqtt_enabled:
            await mqtt.async_publish(
                self.hass, self._topic_set_current, f"{clamped:.1f}", qos=1
            )
        self.last_limit_sent_a = clamped
        self.wallbox_current_target_a = clamped
        if self.data is not None:
            self.data["wallbox_current_target_a"] = clamped
        self.async_update_listeners()
        _LOGGER.debug("[SuperSmart] Corrente %.1fA → %s", clamped, self._topic_set_current)

    async def _send_limit_if_changed(self, current_a: float) -> None:
        """Invia limite solo se cambiato ≥ 0.5A (anti-spam YAML: diff ≥ 0.5)."""
        if abs(current_a - self.last_limit_sent_a) >= 0.5:
            await self._send_limit(current_a)

    async def _set_mode(self, payload: str) -> None:
        if not self._mqtt_enabled or not self._topic_set_mode:
            return
        await mqtt.async_publish(self.hass, self._topic_set_mode, payload, qos=1)
        _LOGGER.debug("[SuperSmart] Mode '%s' → %s", payload, self._topic_set_mode)

    async def _delay(self, seconds: int) -> None:
        """Delay asincrono (replica i 'delay:' nelle sequenze YAML)."""
        import asyncio
        await asyncio.sleep(seconds)

    async def _delay_seconds(self, seconds: int) -> None:
        import asyncio
        await asyncio.sleep(seconds)

    # ── Wrapper pubblici (usati da services e switch) ─────────────────────────
    async def authorize_charging(self) -> None:
        await self._authorize()

    async def revoke_charging(self) -> None:
        await self._revoke()

    async def set_current_limit(self, current_a: float) -> None:
        await self._send_limit(current_a)

    # ── Helpers stato ──────────────────────────────────────────────────────────
    def _get_state(self, entity_id: str, default: str = "unknown") -> str:
        if not entity_id:
            return default
        state = self.hass.states.get(entity_id)
        return state.state if state else default

    def _get_float(self, entity_id: str, default: float = 0.0) -> float:
        if not entity_id:
            return default
        state = self.hass.states.get(entity_id)
        if not state or state.state in ("unknown", "unavailable", ""):
            return default
        try:
            return float(state.state)
        except (ValueError, TypeError):
            return default

    def _get_valid_float(self, entity_id: str) -> tuple[float, bool]:
        """Restituisce un numero finito e la sua validità senza sollevare errori."""
        if not entity_id:
            return 0.0, False
        state = self.hass.states.get(entity_id)
        if not state or state.state.lower() in ("unknown", "unavailable", "none", ""):
            return 0.0, False
        try:
            value = float(state.state)
        except (ValueError, TypeError):
            return 0.0, False
        return (value, True) if math.isfinite(value) else (0.0, False)

    def _get_bool(self, entity_id: str, default: bool = False) -> bool:
        if not entity_id:
            return default
        state = self.hass.states.get(entity_id)
        return state.state in ("on", "true", "connected", "yes", "1") if state else default

    def _has_value(self, entity_id: str) -> bool:
        if not entity_id:
            return False
        state = self.hass.states.get(entity_id)
        return bool(state and state.state not in ("unknown", "unavailable", "none", ""))

    def _has_numeric_value(self, entity_id: str) -> bool:
        return self._get_valid_float(entity_id)[1]

    @staticmethod
    def _w_to_a(watts: float, voltage: float) -> float:
        return (watts / voltage) if voltage > 0 else 0.0
