import os
import platform
import requests
from features.activity import stop_activity
from log import get_file_path, log
from config import get_cached, sync_config
from config import Config
from config import ServerAppPaths

# ============================== TRACKING VALUES ============================= #

PRESSURE = 'weather_air_pressure'
HUM = 'hum_indoor'

LIGHT_EVE = 'light_eve'
LIGHT_NIGHT = 'light_night'
LIGHT_BEFORE_WAKE = 'light_before_wake'
LIGHT_DAWN = 'light_dawn'
IR_DAWN = 'ir_dawn'

TEMP_NIGHT = 'temp_night_indoor'
TEMP_EARLY = 'temp_early_indoor'

# ================================ ENVIRONMENT =============================== #

_TOOLS_URL = os.getenv("TOOLS_URL")
if not _TOOLS_URL:
    raise ValueError("TOOLS_URL environment variable is not set")

_AUTH_TOKEN = os.getenv("A75H")
if not _AUTH_TOKEN:
    raise ValueError("AUTH_TOKEN environment variable is not set")

# ================================== GETTING ================================= #


def get_note_sync_changes() -> list[list[str]] | None:
    headers = {"Authorization": f"Bearer {_AUTH_TOKEN}"}

    try:
        response = requests.get(
            get_path(ServerAppPaths.notesSync), 
            headers=headers,
        )
        response.raise_for_status()

        return response.json()
    except requests.exceptions.RequestException as e:
        log_to_server(f"Failed to fetch note sync changes: {e}")
        return None


def get_routines() -> dict | None:
    headers = {"Authorization": f"Bearer {_AUTH_TOKEN}"}
    params = {"sep": ":", "sec": "false"}

    try:
        response = requests.get(
            get_path(ServerAppPaths.routines),
            params=params,
            headers=headers,
        )
        response.raise_for_status()

        return response.json()["routines"]
    except requests.exceptions.RequestException as e:
        log_to_server(f"Failed to fetch routine: {e}")
        return None


def should_skip_tracking(use_cache=False) -> bool:
    if use_cache:
        config = get_cached()
    else:
        config = sync_config()

    if not config: return False
    if not config.sensor.doTrack: return False

    if use_cache:
        return get_last_is_away()
    else:
        return is_away()


def is_away() -> bool:
    global last_is_away
    headers = {"Authorization": f"Bearer {_AUTH_TOKEN}"}

    try:
        response = requests.get(
            get_path(ServerAppPaths.isAway),
            headers=headers,
        )
        response.raise_for_status()

        is_away = response.text == '1'
        if is_away:
            log('Stopped activities because is away')
            stop_activity(track=False)

        last_is_away = is_away
        return is_away
    except requests.exceptions.RequestException as e:
        log_to_server(f"/is_away - failed to check if away: {e}")
        return True


def get_last_is_away() -> bool:
    if last_is_away is None:
        return is_away()
    else:
        return last_is_away


# ================================== HELPERS ================================= #


def get_path(endpoint: ServerAppPaths):
    config: Config | None = get_cached()
    if not config:
        log("No config available to get server app path")
        return None

    if not config.serverAppPath:
        log("No server app path configuration found")
        return None
    
    path_prefix = getattr(config.serverAppPath, endpoint.value, None)
    if not path_prefix:
        log(f"No path found for endpoint '{endpoint.value}' in server app config")
        return None

    return f"{_TOOLS_URL}/{path_prefix}"


def log_to_server(content: str):
    log(content)
    relative_path = get_file_path(depth=2)
    a(f"local-app - [{relative_path}] - {content} @rm")


def a(content: str, do_exec=True) -> None:
    content = content.strip()

    if not content:
        log("Empty content")
        return

    if not do_exec:
        log(f"Would have added: {content}")
        return

    headers = {"Authorization": f"Bearer {_AUTH_TOKEN}"}
    body = {"content": content, "origin": "local-app", "platform": platform.system()}

    try:
        response = requests.post(get_path(ServerAppPaths.add), headers=headers, json=body)
        response.raise_for_status()
        log(f"Added to server-app: {content}")
    except requests.exceptions.RequestException as e:
        log(f"Failed to add to server-app: {e}")


def complete(id: str) -> None:
    headers = {"Authorization": f"Bearer {_AUTH_TOKEN}"}
    body = {"id": id, "origin": "local-app", "platform": platform.system()}

    try:
        response = requests.post(get_path(ServerAppPaths.complete), headers=headers, json=body)
        response.raise_for_status()
        log(f"/changes/complete - completed id: {id}")
    except Exception as e:
        log_to_server(f"/changes/complete - failed to complete change: {e}")


# ================================= VARIABLES ================================ #

last_is_away = is_away()
