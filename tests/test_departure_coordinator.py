"""Exercise the departure coordinator without a live HA instance or wallbox."""
from collections import deque
from datetime import datetime, timezone, timedelta
import importlib
import pathlib
import sys
import types
import unittest
from unittest import mock as m

with m.patch.dict(sys.modules):
    pkg = types.ModuleType('ev_test')
    pkg.__path__ = [str(pathlib.Path(__file__).resolve().parents[1]
                        / "custom_components/supersmart_ev_charging")]
    sys.modules['ev_test'] = pkg
    for name in (
        'homeassistant', 'homeassistant.components', 'homeassistant.config_entries',
        'homeassistant.core', 'homeassistant.exceptions', 'homeassistant.helpers',
        'homeassistant.helpers.storage', 'homeassistant.helpers.update_coordinator',
        'homeassistant.util',
    ):
        sys.modules[name] = m.MagicMock()
    sys.modules['homeassistant.helpers.update_coordinator'].DataUpdateCoordinator = object
    c = importlib.import_module("ev_test.coordinator")
    C = c.SuperSmartEvChargingCoordinator

now = datetime(2026, 12, 16, 2, 0, tzinfo=timezone.utc)
c.dt_util.now.return_value = now


def make():
    a = C.__new__(C)
    a._departure_reset_on_unplug = True
    a.scheduled_departure_enabled = True
    a.departure_time = a.departure_time_draft = now + timedelta(hours=5, minutes=30)
    a._departure_active_deadline = a.departure_time
    a._departure_stabilized_start = now
    a._departure_later_candidate_since = None
    a._departure_house_load_samples = deque()
    a._wallbox_state_entity = "sensor.test"
    a._charge_limit_entity = ""
    a._default_user_soc_target = 50
    a.user_soc_target = 50
    a.vehicle_soc_target = 100
    a.departure_consumed = False
    a.last_stop_reason = c.STOP_REASON_NONE
    a._state_change_task = None
    a._schedule_charge_notification = m.Mock()
    a._schedule_live_activity_transition = m.Mock()
    a.async_update_listeners = m.Mock()
    a.hass = m.Mock()
    a.hass.async_create_task = lambda coro: coro.close()
    a.data = {}
    a._departure_margin_min = 30
    a._contract_power_w = 5700
    a._battery_capacity_kwh = 59
    a._departure_efficiency = 90
    a._departure_risk_delay_min = 10
    a._schedule_save = m.Mock()
    a.force_charge = a.master_stop = False
    return a


class DepartureTests(unittest.IsolatedAsyncioTestCase):
    async def test_unplug_with_enabled_plan(self):
        for old, new, opt, expected in (
            ('charging', 'idle', True, True),
            ('waiting', 'idle', True, True),
            ('pause', 'idle', True, True),
            ('unknown', 'idle', True, False),
            ('unavailable', 'idle', True, False),
            ('charging', 'pause', True, False),
            ('charging', 'idle', False, False),
        ):
            a = make()
            a._departure_reset_on_unplug = opt
            a.schedule_state_change("sensor.test", old, new)
            self.assertEqual(a.departure_time is None, expected, (old, new, opt))
            self.assertEqual(a.vehicle_soc_target, 80 if expected else 100)
            self.assertEqual(a.scheduled_departure_enabled, not expected)
            if expected:
                self.assertIsNone(a.departure_time_draft)
                self.assertIsNone(a._departure_active_deadline)
        for previous in (60, 80, 100):
            with self.subTest(previous=previous):
                a = make()
                a.vehicle_soc_target = previous
                a.schedule_state_change('sensor.test', 'charging', 'idle')
                self.assertEqual(a.vehicle_soc_target, 80)
                self.assertEqual(a.user_soc_target, 50)

    async def test_unplug_sync_rechecks_car_and_cable(self):
        a = make()
        a._charge_limit_entity = 'number.car'
        a.hass.services.async_call = m.AsyncMock()
        a.departure_time = None
        a._vehicle_limit_sync_task = None
        with m.patch.object(c.asyncio, 'sleep', new=m.AsyncMock()):
            for state, limit, valid in (
                ('waiting', 100, True), ('idle', 80, True), ('idle', 0, False),
            ):
                a._get_state = m.Mock(return_value=state)
                a._get_valid_float = m.Mock(return_value=(limit, valid))
                await a._delayed_vehicle_soc_target_sync(80, unplug_reset=True)
            a.hass.services.async_call.assert_not_awaited()
            for previous in (60, 100):
                a._get_valid_float.return_value = (previous, True)
                await a._delayed_vehicle_soc_target_sync(80, unplug_reset=True)
                a.hass.services.async_call.assert_awaited_once_with(
                    'number', 'set_value', {'entity_id': 'number.car', 'value': 80},
                    blocking=True,
                )
                a.hass.services.async_call.reset_mock()

    async def test_manual_vehicle_limit_change_cancels_pending_reset(self):
        a = make()
        a._charge_limit_entity = 'number.car'
        a._vehicle_limit_sync_task = m.Mock()
        a._vehicle_limit_sync_task.done.return_value = False
        a._vehicle_limit_sync_pending = True
        a._vehicle_limit_requested_value = 80
        a._get_valid_float = m.Mock(return_value=(65, True))
        pending = a._vehicle_limit_sync_task
        a.schedule_state_change('number.car', '60', '65')
        pending.cancel.assert_called_once()
        self.assertEqual(a.vehicle_soc_target, 65)

    async def test_spike_does_not_replace_the_five_minute_average(self):
        a = make()
        for seconds in range(0, 300, 10):
            a._departure_planning_house_load(
                {'house_power_w': 400}, now + timedelta(seconds=seconds)
            )
        load = a._departure_planning_house_load(
            {'house_power_w': 4400}, now + timedelta(minutes=5)
        )
        self.assertLess(load, 700)
        self.assertGreater(load, 400)

    async def test_house_load_and_resume(self):
        a = make()
        a.last_update_success = True
        a.async_refresh = m.AsyncMock()
        a._publish_energy_data = m.AsyncMock()
        a._handle_departure_risk_notification = m.AsyncMock()
        a._reconcile_solar_session_from_wallbox = m.Mock(return_value=False)
        a._night_soc_target = m.Mock(return_value=50)
        a.allow_charging_without_soc = False
        a.charging_mode = c.CHARGING_MODE_DEPARTURE
        a.last_limit_sent_a = 25
        a._payload_normal = "normal"
        a._payload_pause = "pause"
        for method in ["_send_limit","_send_limit_if_changed","_set_mode","_revoke","_authorize"]:
            setattr(a, method, m.AsyncMock())
        a.data = dict(
            vehicle_connected=True, vehicle_soc_valid=True, vehicle_soc=76,
            wallbox_voltage_v=230, wallbox_power_w=2300, wallbox_state='charging',
            critical_inputs_valid=True,
        )
        for watts in [400, 3860, 400, 4800]:
            a.data.update(total_power_w=watts + 2300, house_power_w=watts)
            await a._async_update_charging_logic(now)
        self.assertEqual(a._send_limit.call_args_list, [m.call(13.7), m.call(8), m.call(13.7)])
        a._revoke.assert_awaited_once()
        a.data.update(wallbox_state='pause', wallbox_power_w=0, total_power_w=400, house_power_w=400)
        await a._async_update_charging_logic(now)
        a._authorize.assert_awaited_once()
