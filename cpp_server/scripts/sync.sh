#!/bin/bash

ob sync --path /vault || {
  if (( RANDOM % 4 == 0 )); then
    echo "Sync failed. Attempting to re-login and re-setup sync..."

    source /.env

    ob login --email $OBSIDIAN_EMAIL --password $OBSIDIAN_PASSWORD
    ob sync-setup \
      --vault $OBSIDIAN_VAULT \
      --path /vault \
      --device-name cpp_server \
      --password $OBSIDIAN_VAULT_PASSWORD
  else
    echo "Sync failed. Not currently attempting to re-login and re-setup sync."
  fi
}
