#!/usr/bin/env bash
set -euo pipefail

# Lance un microservice depuis la racine backend afin que les paquets `app` et
# `services` soient résolus de façon identique pour tous les services.
BACKEND_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SERVICE="${1:-}"

case "$SERVICE" in
  admin)          MODULE="services.admin_services.app";       PORT=7001 ;;
  auth)           MODULE="services.auth_services.app";        PORT=7002 ;;
  categories)     MODULE="services.categorie_services.app";   PORT=7003 ;;
  livreur)        MODULE="services.livreur_services.app";     PORT=7004 ;;
  menu)           MODULE="services.menu_services.app";        PORT=7005 ;;
  order)          MODULE="services.order_services.app";       PORT=7006 ;;
  paiement)       MODULE="services.paiement_services.app";    PORT=7007 ;;
  super-admin)    MODULE="services.super_admin_services.app"; PORT=7008 ;;
  users)          MODULE="services.user_services.app";        PORT=7009 ;;
  settings)       MODULE="services.app_setings_services.app"; PORT=7010 ;;
  *)
    echo "Usage : $0 {admin|auth|categories|livreur|menu|order|paiement|super-admin|users|settings}" >&2
    exit 2
    ;;
esac

cd "$BACKEND_DIR"
exec python3 -m uvicorn "$MODULE:app" --host "${HOST:-127.0.0.1}" --port "$PORT" --reload
