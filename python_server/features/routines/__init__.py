from features.routines._api import sync_routine_times
from features.file_sync import sync_folders
from interfaces.actuators.led import get_lamp
from interfaces.home import get_device
from config import sync_config
import schedule
import time
from interfaces.sensors import *
from threading import Thread
from typing import cast
from log import log
from features.routines._routine import Routine, SyncedRoutine, get_last_routine  # Import forwarding
from interfaces.api.server_app import HUM, \
    IR_DAWN, LIGHT_BEFORE_WAKE, LIGHT_DAWN, LIGHT_EVE, LIGHT_NIGHT, PRESSURE, TEMP_EARLY, \
    TEMP_NIGHT, a, should_skip_tracking, log_to_server

# ------------------------- VARIABLES ------------------------ #

MAX_NIGHT_LIGHT = 0.2

_voc: float | None = None
_detach_led = get_lamp('orange')
_eve_led = get_lamp('red')

# ------------------------- ROUTINES ------------------------ #


def _on_rotate_two():
    get_lamp('red').off()
    get_lamp('orange').off()


def _on_night() -> None:
    if should_skip_tracking(use_cache=True): return

    temp = read_temp(from_hat=False)
    if temp is not None:
        a(f"{TEMP_NIGHT} {temp} s #u")

    # Track light
    config = get_cached()
    if config and config.sensor.trackLight:
        light = read_light(max=MAX_NIGHT_LIGHT)
        if light is not None:
            a(f"{LIGHT_NIGHT} {light} s #u", )


def _on_before_wake() -> None:
    if should_skip_tracking(use_cache=True):
        get_device('all').turn_off()
        return

    temp = read_temp(from_hat=False)
    if temp is not None:
        a(f"{TEMP_EARLY} {temp} s #u")

    callback = lambda x: a(f"{LIGHT_BEFORE_WAKE} {x} s #u")
    Thread(target=read_avg_light, args=(callback, ), kwargs={'max': MAX_NIGHT_LIGHT}).start()


def _on_day() -> None:
    log("routine - day")
    if should_skip_tracking(use_cache=True): return

    # Track light and IR
    config = get_cached()
    if config and config.sensor.trackLight:
        read_avg_light(lambda x: a(f"{LIGHT_DAWN} {x} s #u"))
        ir = read_ir()
        if ir is not None:
            a(f"{IR_DAWN} {ir} s #u")


def _on_do_reduce_temp() -> None:
    if should_skip_tracking(use_cache=False): return

    temp = read_temp(from_hat=False)
    if temp is None: return

    config = get_cached()
    if not config: return

    temp_treshold: float = config.home.reduceHeatThreshold
    is_summer_weather: float = config.isSummerWeather

    if not is_summer_weather and cast(float, temp) > cast(float, temp_treshold):
        a(f"reduce temperature - current: {temp} #b")


def _on_eve() -> None:
    update_routines()
    if should_skip_tracking(use_cache=True): return

    config = get_cached()
    if not config: return

    try:
        sync_folders()
    except Exception as e:
        log_to_server(f"Error during /sync-folders in eve routine: {e}")


def _on_detach():
    log("routine - detach")
    get_device('colored').color('eve')

    if should_skip_tracking(use_cache=True): return

    get_device('plant').toggle()
    time.sleep(0.2)
    get_device('plant').toggle()

    _detach_led.on()


def _on_full_detach() -> None:
    global _voc

    if should_skip_tracking(use_cache=False):
        _voc = None
        return

    get_device('colored').color('night')

    # Called here to maxmize chance that "away" has been tracked
    track_time_independents()

    _detach_led.off()
    _eve_led.on()

    # Track light
    config = get_cached()
    if config and config.sensor.trackLight:
        callback = lambda x: a(f"{LIGHT_EVE} {x} s  #u")
        Thread(target=read_avg_light, args=(callback, )).start()


def _on_bedtime():
    _detach_led.off()
    _eve_led.off()
    get_lamp('green').off()


def _on_rotate_one():
    if should_skip_tracking(use_cache=True): return

    get_lamp('red').on()
    get_lamp('orange').on()


# -------------------------- OTHER ------------------------- #


def track_time_independents():
    hum = read_hum(from_hat=False)
    if hum is not None:
        a(f"{HUM} {hum / 100} s #u")

    pressure = read_pressure()
    if pressure is not None:
        a(f"{PRESSURE} {round(pressure)} s #u")

    config = get_cached()
    if config and config.sensor.trackVoc:
        # NOTE - Must be called last, interfers with other sensors
        _voc = read_voc()
        if _voc is not None:
            a(f"voc {_voc} s #u")

            if _voc > 100:
                a(f"#b open window - voc ({_voc} > 100)")


def update_routines() -> None:
    config = sync_config()

    if (config and config.kill == True):
        log("Killing local app from config")
        exit(0)

    sync_routine_times()

    for routine in _routines.values():
        routine.update()


# --------------------------- SCHEDULES -------------------------- #

_routines: dict[str, Routine] = {
    "night": Routine(name="night", time="01:30", function=_on_night),
    "before_wake": Routine(name="before_wake", time="05:50", function=_on_before_wake),
    "lunch": SyncedRoutine(name="lunch", default_time="09:00", function=_on_day),
    "reduce_temp": SyncedRoutine(name="lower_heating", default_time="16:00", function=_on_do_reduce_temp),
    "eve": SyncedRoutine(name="dinner", default_time="18:00", function=_on_eve),
    "detach": SyncedRoutine(name="detach", default_time="21:00", function=_on_detach),
    "full_detach": SyncedRoutine(name="full_detach", default_time="21:30", function=_on_full_detach),
    "bed_time": SyncedRoutine(name="bed_time", default_time="22:00", function=_on_bedtime),
    "rotate_one": SyncedRoutine(name="rotate_one", default_time="00:00", function=_on_rotate_one),
    "rotate_two": SyncedRoutine(name="rotate_two", default_time="02:00", function=_on_rotate_two),
}

# -------------------------- GETTERS ------------------------- #


def get_away_for_eve() -> bool:
    return should_skip_tracking(use_cache=True)


def get_routines() -> dict[str, Routine]:
    return _routines


def get_routine_strings() -> list[str]:
    return [repr(routine) for routine in _routines.values()]


# --------------------------- START -------------------------- #


def run_schedule():
    while True:
        schedule.run_pending()
        time.sleep(1)
