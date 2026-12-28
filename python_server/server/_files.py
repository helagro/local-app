import os
from flask import send_from_directory, abort, Blueprint, redirect, url_for, jsonify, request
from random import choice
from log import log

HOSTED_FOLDER_PATH = '/hosted'

bp = Blueprint('files', __name__)


@bp.route("/", defaults={"filename": ""}, strict_slashes=False)
@bp.route('/<path:filename>')
def files(filename):
    action = request.args.get('action', default=None)

    if action == 'rand':
        return redirect(url_for('files.files', filename=get_random_file_url(filename)))

    elif action == 'rand-path':
        return random_path(filename)

    elif action == 'sync':
        return sync_files()

    elif action != None:
        abort(400, description="Invalid action parameter")

    # normal file serving -------------------------------------------------------- #
    
    if os.path.isdir(HOSTED_FOLDER_PATH):
        full_path = os.path.realpath(os.path.join(HOSTED_FOLDER_PATH, filename))
        is_host_path = full_path == os.path.realpath(HOSTED_FOLDER_PATH)

        if not full_path.startswith(os.path.realpath(HOSTED_FOLDER_PATH) + os.sep) and not is_host_path:
            abort(403, description="Access denied")

        if os.path.isdir(full_path):
            contents = [f for f in os.listdir(full_path) if not f.startswith('.')]
            return jsonify({
                "paths": {
                    "current": filename,
                    "rand": f"{filename}?action=rand",
                    "rand-path": f"{filename}?action=rand-path",
                },
                "count": len(contents),
                "contents": [{
                    f: url_for('files.files', filename=os.path.join(filename, f), _external=True)
                } for f in contents]
            })

        return send_from_directory(HOSTED_FOLDER_PATH, filename)
    else:
        abort(404, description="Host folder not found")


def random_path(filename):
    rand_path = get_random_file_url(filename)
    rand_url = url_for('files.files', filename=rand_path, _external=True)
    return jsonify({"rand_path": rand_url})


def sync_files():
    from features.file_sync import sync_folders
    sync_folders()
    return jsonify({"status": "Sync initiated"})

# ================================== HELPERS ================================= #


def get_random_file_url(filename: str) -> str:
    base_path = os.path.realpath(HOSTED_FOLDER_PATH)

    if not os.path.isdir(base_path):
        abort(404, description="Host folder not found")

    full_path = os.path.realpath(os.path.join(base_path, filename))

    # 🔒 Ensure requested folder is within HOSTED_FOLDER_PATH
    if not full_path.startswith(base_path + os.sep):
        abort(403, description="Access denied")

    if not os.path.isdir(full_path):
        abort(404, description="Folder not found")

    files = [f for f in os.listdir(full_path) if os.path.isfile(os.path.join(full_path, f))]
    files = [f for f in files if not f.startswith('.')]
    if not files:
        abort(404, description="No files found in directory")

    chosen_file = choice(files)
    file_path = os.path.realpath(os.path.join(full_path, chosen_file))

    log(f"Chose random file: {file_path}")

    # 🔒 Double-check chosen file is inside HOSTED_FOLDER_PATH
    if not file_path.startswith(base_path + os.sep):
        abort(403, description="Access denied")

    # Compute relative path (relative to HOSTED_FOLDER_PATH)
    return os.path.relpath(file_path, base_path)
