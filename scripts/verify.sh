#!/usr/bin/env sh
# Verificación post-despliegue. Uso: ./scripts/verify.sh [URL_BASE]
BASE="${1:-http://localhost:8000}"
echo ">> Comprobando $BASE/health"
curl -fsS "$BASE/health" && echo || { echo "FALLO: /health no responde"; exit 1; }
echo ">> Versión desplegada"
curl -fsS "$BASE/version" && echo
echo ">> Página de login"
CODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/login")
[ "$CODE" = "200" ] && echo "OK ($CODE)" || { echo "FALLO login: $CODE"; exit 1; }
echo "Despliegue verificado correctamente."
