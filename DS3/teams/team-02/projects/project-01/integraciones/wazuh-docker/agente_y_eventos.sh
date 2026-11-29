#!/usr/bin/env bash
# Arranca un agente de Wazuh en Docker, le hace vigilar /var/log/auth.log y le escribe una secuencia REALISTA (formato exacto de auth.log) para que el pipeline REAL de Wazuh 5.0
# la normalice y genere hallazgos: 12 intentos fallidos de SSH desde 198.51.100.77 (documentacion, no enrutable), un acceso correcto, un sudo y un usuario nuevo.
# Los eventos son sinteticos, pero los hallazgos los produce Wazuh de verdad (decodificadores y reglas Sigma reales). Uso:  bash integraciones/wazuh-docker/agente_y_eventos.sh [--solo-eventos]
set -euo pipefail
DEST="${WAZUH_DIR:-$HOME/sdd/wazuh-aegis}"; SN="$DEST/wazuh-docker/single-node"; IMG="${WAZUH_IMG:-5.0.0-rc2}"
if [ "${1:-}" != "--solo-eventos" ]; then
  docker pull -q "wazuh/wazuh-agent:$IMG" >/dev/null
  TOK=$(cd "$SN" && docker compose exec -T wazuh.manager /var/wazuh-manager/bin/wazuh-manager-authd --create-enrollment-token --address 127.0.0.1 </dev/null 2>/dev/null | tail -1 | tr -d '\r')   # </dev/null: si no, exec se come el script
  docker rm -f aegis-wazuh-agent >/dev/null 2>&1 || true
  docker run -d --name aegis-wazuh-agent --network host --memory 512m --restart unless-stopped -e WAZUH_ENROLLMENT_TOKEN="$TOK" -e WAZUH_AGENT_NAME=aegis-lab-agent "wazuh/wazuh-agent:$IMG" >/dev/null
  sleep 40
  docker exec aegis-wazuh-agent sh -c 'touch /var/log/auth.log; grep -q "/var/log/auth.log" /var/ossec/etc/ossec.conf || sed -i "s#</ossec_config>#  <localfile>\n    <log_format>syslog</log_format>\n    <location>/var/log/auth.log</location>\n  </localfile>\n</ossec_config>#" /var/ossec/etc/ossec.conf'
  docker restart aegis-wazuh-agent >/dev/null; sleep 25
fi
docker exec aegis-wazuh-agent sh -c '
H=aegis-lab; IP=198.51.100.77; PID=2301                    # la imagen del agente no trae el comando hostname: se escribe el nombre a mano
ts() { date "+%b %e %H:%M:%S"; }
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  U=$( [ $((i % 3)) -eq 0 ] && echo root || echo admin )
  echo "$(ts) $H sshd[$PID]: Failed password for invalid user $U from $IP port $((52000+i)) ssh2" >> /var/log/auth.log
  echo "$(ts) $H sshd[$PID]: pam_unix(sshd:auth): authentication failure; logname= uid=0 euid=0 tty=ssh ruser= rhost=$IP  user=$U" >> /var/log/auth.log
  PID=$((PID+1)); sleep 0.4
done
echo "$(ts) $H sshd[2320]: Accepted password for ubuntu from $IP port 52100 ssh2" >> /var/log/auth.log
echo "$(ts) $H sshd[2320]: pam_unix(sshd:session): session opened for user ubuntu(uid=1000) by (uid=0)" >> /var/log/auth.log; sleep 2
echo "$(ts) $H sudo:   ubuntu : TTY=pts/0 ; PWD=/home/ubuntu ; USER=root ; COMMAND=/usr/sbin/useradd labtest" >> /var/log/auth.log
echo "$(ts) $H useradd[2377]: new user: name=labtest, UID=1001, GID=1001, home=/home/labtest, shell=/bin/bash" >> /var/log/auth.log' </dev/null
echo "Escritos. En ~30 s Wazuh genera ~27 hallazgos. Para que AEGIS los lea:  bash integraciones/wazuh-docker/ingerir_en_aegis.sh"
