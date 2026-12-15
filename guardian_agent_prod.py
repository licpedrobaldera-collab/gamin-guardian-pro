import os
import time
import json
import hmac
import hashlib
import sqlite3
import logging
from datetime import datetime, timezone
import requests
from sqlalchemy import create_engine, text
logging.basicConfig(
level=logging.INFO,
format="%(asctime)s [GUARDIAN-AGENT] %(levelname)s: %(message)s"
)
CONFIG = {
"tenant_id": "CONSORCIO_CARIBE_01",
"cloud_api_url": "https://tu-api-guardian.onrender.com/api/v1/ingest",
"hmac_secret": "PEGAR_AQUI_TU_CLAVE_HMAC_GENERADA_EN_APP",
"salt": "CLAVE_SECRETA_ANONIMIZACION_CLIENTE",
"modo_extraccion": "SIMULADO",  # Cambiar a "SQL" o "JSON" en el servidor del cliente
"readonly_db_uri": "mssql+pyodbc://user:pass@localhost/CasinoDB?driver=ODBC+Driver+17+for+SQL+Server",
"sql_query": "SELECT TOP 100 ticket_id AS tx_ref, pais AS origin_country, loteria AS game_type, numero AS played_number, apuesta AS bet_amount, premio AS payout_amount, cedula_cliente AS jugador_id FROM jugadas WHERE auditado = 0",
"json_path": "./jugadas_pendientes.json",
"intervalo_segundos": 60
}
BUFFER_DB = "guardian_offline_buffer.db"
def init_buffer():
conn = sqlite3.connect(BUFFER_DB)
conn.execute("CREATE TABLE IF NOT EXISTS cola_envios (id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT, fecha TEXT)")
conn.commit()
conn.close()
def anonimizar(jugador_id: str) -> str:
raw = f"{CONFIG['salt']}:{str(jugador_id).strip().upper()}".encode("utf-8")
return hashlib.sha256(raw).hexdigest()
def extraer_datos_locales() -> list:
modo = CONFIG["modo_extraccion"]
registros = []
if modo == "SQL":
engine = create_engine(CONFIG["readonly_db_uri"])
with engine.connect() as conn:
rows = conn.execute(text(CONFIG["sql_query"])).mappings().all()
for r in rows:
registros.append({
"tx_ref": str(r["tx_ref"]),
"timestamp_utc": datetime.now(timezone.utc).isoformat(),
"origin_country": str(r.get("origin_country", "DO")),
"game_type": str(r.get("game_type", "LOTERIA")),
"played_number": str(r.get("played_number", "")),
"bet_amount": float(r["bet_amount"]),
"payout_amount": float(r["payout_amount"]),
"player_hash": anonimizar(r["jugador_id"])
})
elif modo == "JSON" and os.path.exists(CONFIG["json_path"]):
with open(CONFIG["json_path"], "r", encoding="utf-8") as f:
data = json.load(f)
for item in data:
registros.append({
"tx_ref": str(item["tx_ref"]),
"timestamp_utc": datetime.now(timezone.utc).isoformat(),
"origin_country": str(item.get("origin_country", "DO")),
"game_type": str(item.get("game_type", "LOTERIA")),
"played_number": str(item.get("played_number", "")),
"bet_amount": float(item["bet_amount"]),
"payout_amount": float(item["payout_amount"]),
"player_hash": anonimizar(item["jugador_id"])
})
elif modo == "SIMULADO":
registros.append({
"tx_ref": f"LIVE-{int(time.time())}",
"timestamp_utc": datetime.now(timezone.utc).isoformat(),
"origin_country": "US",
"game_type": "Lotería Nacional",
"played_number": "15",
"bet_amount": 1500.0,
"payout_amount": 0.0,
"player_hash": anonimizar("001-0000000-1")
})
return registros
def sincronizar():
nuevos = extraer_datos_locales()
conn = sqlite3.connect(BUFFER_DB)
if nuevos:
body = json.dumps({"transactions": nuevos}, separators=(",", ":"))
conn.execute("INSERT INTO cola_envios (payload, fecha) VALUES (?, ?)", (body, datetime.now(timezone.utc).isoformat()))
conn.commit()
pendientes = conn.execute("SELECT id, payload FROM cola_envios ORDER BY id ASC LIMIT 20").fetchall()
for row_id, payload_str in pendientes:
sig = hmac.new(CONFIG["hmac_secret"].encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256).hexdigest()
headers = {
"Content-Type": "application/json",
"X-Tenant-ID": CONFIG["tenant_id"],
"X-Guardian-Signature": sig
}
try:
resp = requests.post(CONFIG["cloud_api_url"], data=payload_str, headers=headers, timeout=15)
if resp.status_code == 200:
conn.execute("DELETE FROM cola_envios WHERE id = ?", (row_id,))
conn.commit()
logging.info(f"Lote #{row_id} sincronizado correctamente con la nube.")
else:
logging.warning(f"Servidor respondió HTTP {resp.status_code}: {resp.text}")
break
except Exception as e:
logging.error(f"Sin conexión a la nube (datos resguardados en buffer local): {e}")
break
conn.close()
if name == "main":
init_buffer()
logging.info(f"Agente Guardian iniciado para {CONFIG['tenant_id']} en modo {CONFIG['modo_extraccion']}")
while True:
sincronizar()
time.sleep(CONFIG["intervalo_segundos"])
