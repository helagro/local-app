from datetime import datetime
import inspect
import json
from pathlib import Path

MAX_LOGS = 5000
SRC_FOLDER = Path.cwd()

_logs = []


def log(payload):
    relative_path = get_file_path(depth=2)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if isinstance(payload, str):
        print(f"[{relative_path}] - {payload}")
        _logs.append(f"{timestamp} - [{relative_path}] - {payload}")
    else:
        print(f"[{relative_path}] - {json.dumps(payload)}")
        _logs.append({"timestamp": timestamp, "path": str(relative_path), "payload": payload})

    if len(_logs) > MAX_LOGS:
        del _logs[:500]


def get_file_path(depth=1):
    frame_info = inspect.stack()[depth]
    full_path = Path(frame_info.frame.f_code.co_filename).resolve()
    relative_path = full_path.relative_to(SRC_FOLDER)
    return relative_path


def get_logs():
    return _logs
