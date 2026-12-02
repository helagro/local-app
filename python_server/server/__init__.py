from flask import Flask, jsonify, request, abort
from log import log
from config import get_cached
from datetime import date
from features.routines import get_away_for_eve, get_last_routine, get_routine_strings, update_routines
from interfaces.api.server_app import is_away, get_note_sync_changes
from ._readings import all_readings, bp as readings_bp
from ._actions import bp as actions_bp
from ._activity import bp as activity_bp
from ._device import bp as device_bp
from ._files import bp as files_bp
from os import _exit
from config import sync_config
from interfaces.os import shutdown as os_shutdown, restart as os_restart

startup_date = date.today()

app = Flask(__name__)
app.register_blueprint(readings_bp, url_prefix='/sens')
app.register_blueprint(files_bp, url_prefix='/files')
app.register_blueprint(device_bp, url_prefix='/dev')
app.register_blueprint(activity_bp)
app.register_blueprint(actions_bp)

# ================================== ROUTES ================================== #
# Please note that all routes accept GET requests due to convenience, despite the many reasons against it


@app.route('/')
def all():
    return jsonify({
        "version": "1.0",
        "startup_date": startup_date,
        "away_for_eve": get_away_for_eve(),
        "config": get_cached(),
        "routines": get_routine_strings(),
        "readings": all_readings()
    })


@app.route('/logs')
def logs():
    from log import get_logs
    return jsonify({"logs": get_logs()})


@app.route('/last-routine')
def last_routine():
    return get_last_routine() or "none"


@app.route('/quit', methods=['GET', 'POST'])
def quit():
    log("Shutting down server...")
    _exit(0)


@app.route('/sync', methods=['GET', 'POST'])
def sync():
    is_away()
    sync_config()
    update_routines()
    return "ok"


@app.route('/health')
def health():
    return "ok"


@app.route('/shutdown', methods=['GET', 'POST'])
def shutdown():
    log("Shutting down system...")
    err = os_shutdown()
    if err:
        log(f"Shutdown command error: {err}")
        abort(500, description=f"Shutdown command error: {err}")
    return "Shutting down..."


@app.route('/restart', methods=['GET', 'POST'])
def restart():
    log("Restarting system...")
    err = os_restart()
    if err:
        log(f"Restart command error: {err}")
        abort(500, description=f"Restart command error: {err}")
    return "Restarting..."


@app.route('/note-sync/changes')
def note_sync_changes():
    changes = get_note_sync_changes()
    if changes is None:
        abort(500, description="Failed to fetch note sync changes")

    return jsonify(changes)


# ================================ MIDDLEWARE ================================ #


@app.before_request
def before_request_func():
    if request.path in ['/health', '/is-running', '/is-blocking']:
        return

    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    params = request.args.to_dict()

    if params:
        log({"description": "request received", "request_path": request.path, "ip": ip, "params": params})
    else:
        log(f"REQ TO {request.path} FROM {ip}")


# ================================== CONTROL ================================= #


def start():
    app.run(debug=True, host='0.0.0.0', port=8004, use_reloader=False)
