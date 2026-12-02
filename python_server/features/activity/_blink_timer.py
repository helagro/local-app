from datetime import datetime
import time
from interfaces.actuators.led import get_lamp
from log import log
from config import get_cached
from interfaces.home import get_device
import threading

_should_run = False
_thread = None

# ================================== PUBLIC ================================== #


def start_blink_timer(blink_frequency=None):
    log({"blink_timer": "starting"})
    global _should_run, _thread
    _should_run = True

    if not _thread or not _thread.is_alive():
        _thread = threading.Thread(target=_blink_timer, args=(blink_frequency, ), daemon=True)
        _thread.start()


def stop_blink_timer():
    log({"blink_timer": "stopping"})
    global _should_run
    _should_run = False


# ================================== PRIVATE ================================= #


def _blink_timer(alert_frequency=None):
    config = get_cached()
    if not config:
        log({"blink_timer": "failed", "reason": "no_config"})
        return

    alert_frequency = alert_frequency or config.alertFrequency

    while _should_run:
        time.sleep(alert_frequency * 60)
        res = _run_scheduled_alert(config)
        if not res:
            log({"blink_timer": "stopping", "reason": "scheduled_alert_failed"})
            get_lamp('yellow').off()
            break


def _run_scheduled_alert(config):
    if not _should_run:
        return False

    do_blink_timer = config.doBlinkTimer
    if not do_blink_timer:
        log({"blink_timer": "failed", "reason": "blink_timer_disabled"})
        return False

    pause_delay = config.pauseDelay
    return _alert(pause_delay)


def _alert(duration):
    config = get_cached()
    if not config:
        log({"blink_timer": "failed", "reason": "no_config"})
        return False

    alert_lamp = config.alertLamp
    if not alert_lamp:
        log({"blink_timer": "failed", "reason": "no_alert_lamp_configured"})
        return False

    cur_hour = datetime.now().hour
    if cur_hour >= 23 or cur_hour <= 4:
        log({"blink_timer": "ignored", "reason": "outside_alert_hours"})
        return False

    device = get_device(alert_lamp)
    if not device:
        log({"blink_timer": "failed", "lamp": alert_lamp, "reason": "lamp_not_found"})
        return False

    device.toggle_individually()
    start_time = time.time()

    time.sleep(duration)

    end_time = time.time()
    device.toggle_individually()

    log({"blink_timer": "ran", "duration_expected": duration, "duration_actual": round(end_time - start_time, 2)})
    return True
