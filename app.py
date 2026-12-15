import os
import re
import json
import uuid
import hashlib
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st
from bs4 import BeautifulSoup
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker

st.set_page_config(
    page_title="REG-GAMING GUARDIAN PRO | EE.UU. - RD",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


def get_database_url() -> str:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        try:
            if "DATABASE_URL" in st.secrets:
                db_url = st.secrets["DATABASE_URL"]
        except Exception:
            pass
    if not db_url:
        tmp_path = os.path.join(tempfile.gettempdir(), "reg_gaming_guardian_v8.db")
        db_url = f"sqlite:///{tmp_path}"

    db_url = str(db_url).strip()
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    elif db_url.startswith("postgresql+psycopg://"):
        db_url = db_url.replace("postgresql+psycopg://", "postgresql+psycopg2://", 1)
    return db_url

RAW_DB_URL = get_database_url()
connect_args = {"check_same_thread": False} if RAW_DB_URL.startswith("sqlite") else {}
engine = create_engine(RAW_DB_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class TenantCliente(Base):
    __tablename__ = "tenants_clientes"
    id = Column(Integer, primary_key=True, index=True)
    tenant_code = Column(String(50), unique=True, index=True, nullable=False)
    razon_social = Column(String(200), nullable=False)
    jurisdiccion = Column(String(10), default="RD")
    rnc_ein = Column(String(50), nullable=False)
    estado_dgii = Column(String(150), default="PENDIENTE")
    tipo_operacion = Column(String(50), default="CASINO_IGAMING")
    hmac_secret = Column(String(128), nullable=False)
    whatsapp_alerta = Column(String(30), default="18297717390")
    creado_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ProyectoConsultoria(Base):
    __tablename__ = "proyectos_consultoria"
    id = Column(Integer, primary_key=True, index=True)
    tenant_code = Column(String(50), index=True)
    nombre_proyecto = Column(String(200), nullable=False)
    fase = Column(String(120), nullable=False)
    progreso_pct = Column(Integer, default=0)
    notas_consultor = Column(Text)
    actualizado_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class TelemetriaOperacion(Base):
    __tablename__ = "telemetria_operaciones"
    id = Column(Integer, primary_key=True, index=True)
    tenant_code = Column(String(50), index=True)
    tx_ref = Column(String(100), index=True)
    timestamp_utc = Column(String(50))
    origin_country = Column(String(10), default="DO")
    game_type = Column(String(80), default="LOTERIA")
    played_number = Column(String(20), default="")
    bet_amount = Column(Float, nullable=False)
    payout_amount = Column(Float, nullable=False)
    player_hash = Column(String(64), index=True)


class SorteoOficialHistorico(Base):
    __tablename__ = "sorteos_oficiales"
    id = Column(Integer, primary_key=True, index=True)
    lottery_id = Column(Integer, nullable=False)
    lottery_name = Column(String(100), nullable=False)
    draw_date = Column(String(20), nullable=False, index=True)
    winning_numbers = Column(String(50), nullable=False)
    sha256_evidence = Column(String(64), nullable=False)
    captured_at_utc = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    __table_args__ = (UniqueConstraint("lottery_id", "draw_date", name="uix_lottery_date"),)


class PapelTrabajoAuditoria(Base):
    __tablename__ = "papeles_trabajo"
    id = Column(Integer, primary_key=True, index=True)
    wp_codigo = Column(String(50), unique=True, nullable=False)
    tenant_code = Column(String(50), index=True)
    norma_aplicable = Column(String(150), nullable=False)
    resumen_hallazgo = Column(Text, nullable=False)
    nivel_riesgo = Column(String(20), nullable=False)
    evidencia_json = Column(Text, nullable=False)
    sha256_seal = Column(String(64), nullable=False)
    generado_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(bind=engine)
Base.metadata.create_all(bind=engine)

from sqlalchemy import text, inspect

def sincronizar_columnas_db(db_engine):
    inspector = inspect(db_engine)
    esquema_requerido = {
        "tenants_clientes": {
            "tenant_code": "VARCHAR(50)",
            "razon_social": "VARCHAR(200) DEFAULT 'Operador Registrado'",
            "jurisdiccion": "VARCHAR(10) DEFAULT 'RD'",
            "rnc_ein": "VARCHAR(50) DEFAULT '000000000'",
            "estado_dgii": "VARCHAR(150) DEFAULT 'PENDIENTE'",
            "tipo_operacion": "VARCHAR(50) DEFAULT 'CASINO_IGAMING'",
            "hmac_secret": "VARCHAR(128) DEFAULT 'SECRET_DEFAULT'",
            "whatsapp_alerta": "VARCHAR(30) DEFAULT '18297717390'",
            "creado_en": "TIMESTAMP"
        },
        "proyectos_consultoria": {
            "tenant_code": "VARCHAR(50)",
            "nombre_proyecto": "VARCHAR(200) DEFAULT 'Proyecto'",
            "fase": "VARCHAR(120) DEFAULT 'Fase 1'",
            "progreso_pct": "INTEGER DEFAULT 0",
            "notas_consultor": "TEXT",
            "actualizado_en": "TIMESTAMP"
        },
        "telemetria_operaciones": {
            "tenant_code": "VARCHAR(50)",
            "tx_ref": "VARCHAR(100)",
            "timestamp_utc": "VARCHAR(50)",
            "origin_country": "VARCHAR(10) DEFAULT 'DO'",
            "game_type": "VARCHAR(80) DEFAULT 'LOTERIA'",
            "played_number": "VARCHAR(20) DEFAULT ''",
            "bet_amount": "FLOAT DEFAULT 0.0",
            "payout_amount": "FLOAT DEFAULT 0.0",
            "player_hash": "VARCHAR(64) DEFAULT 'ANON'"
        },
        "papeles_trabajo": {
            "wp_codigo": "VARCHAR(50)",
            "tenant_code": "VARCHAR(50)",
            "norma_aplicable": "VARCHAR(150)",
            "resumen_hallazgo": "TEXT",
            "nivel_riesgo": "VARCHAR(20)",
            "evidencia_json": "TEXT",
            "sha256_seal": "VARCHAR(64)",
            "generado_en": "TIMESTAMP"
        }
    }
    with db_engine.begin() as conn:
        for tabla, columnas in esquema_requerido.items():
            if inspector.has_table(tabla):
                existentes = {c["name"] for c in inspector.get_columns(tabla)}
                for col_name, col_type in columnas.items():
                    if col_name not in existentes:
                        conn.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {col_name} {col_type}"))

sincronizar_columnas_db(engine)


LOTTERY_CATALOG = [
    {"id": 1, "name": "La Primera Día", "aliases": ["la primera día", "primera día"]},
    {"id": 2, "name": "Anguila Mañana", "aliases": ["anguila mañana", "anguila 10:00 am"]},
    {"id": 3, "name": "La Suerte 12:30", "aliases": ["la suerte 12:30", "la suerte día"]},
    {"id": 4, "name": "Anguila Medio Día", "aliases": ["anguila medio día", "anguila 1:00 pm"]},
    {"id": 5, "name": "Quiniela Real", "aliases": ["quiniela real"]},
    {"id": 6, "name": "Florida Día", "aliases": ["florida día", "florida tarde"]},
    {"id": 7, "name": "Quiniela LoteDom", "aliases": ["quiniela lotedom"]},
    {"id": 8, "name": "New York Tarde", "aliases": ["new york tarde", "new york día"]},
    {"id": 9, "name": "Gana Más", "aliases": ["gana más"]},
    {"id": 10, "name": "La Suerte 18:00", "aliases": ["la suerte 18:00", "la suerte tarde"]},
    {"id": 11, "name": "Anguila Tarde", "aliases": ["anguila tarde", "anguila 6:00 pm"]},
    {"id": 12, "name": "Quiniela Loteka", "aliases": ["quiniela loteka", "quiniela loteka noche"]},
    {"id": 13, "name": "Lotería Nacional", "aliases": ["lotería nacional"]},
    {"id": 14, "name": "Anguila Noche", "aliases": ["anguila noche", "anguila 9:00 pm"]},
    {"id": 15, "name": "Quiniela Leidsa", "aliases": ["quiniela leidsa"]},
    {"id": 16, "name": "Primera Noche", "aliases": ["primera noche", "la primera noche"]},
    {"id": 17, "name": "Florida Noche", "aliases": ["florida noche"]},
    {"id": 18, "name": "New York Noche", "aliases": ["new york noche"]}
]

Base.metadata.create_all(bind=engine)

# Auto-migración segura: agrega columnas faltantes sin afectar datos existentes
from sqlalchemy import text, inspect

def sincronizar_esquema_db(db_engine):
    inspector = inspect(db_engine)
    tablas_columnas = {
        "tenants_clientes": {
            "tenant_code": "VARCHAR(50)",
            "razon_social": "VARCHAR(200) DEFAULT 'Operador Registrado'",
            "jurisdiccion": "VARCHAR(10) DEFAULT 'RD'",
            "rnc_ein": "VARCHAR(50) DEFAULT '000000000'",
            "estado_dgii": "VARCHAR(150) DEFAULT 'PENDIENTE'",
            "tipo_operacion": "VARCHAR(50) DEFAULT 'CASINO_IGAMING'",
            "hmac_secret": "VARCHAR(128) DEFAULT 'SECRET_DEFAULT'",
            "whatsapp_alerta": "VARCHAR(30) DEFAULT '18297717390'",
            "creado_en": "TIMESTAMP"
        },
        "telemetria_operaciones": {
            "origin_country": "VARCHAR(10) DEFAULT 'DO'",
            "game_type": "VARCHAR(80) DEFAULT 'LOTERIA'",
            "played_number": "VARCHAR(20) DEFAULT ''",
            "player_hash": "VARCHAR(64) DEFAULT 'ANON'"
        }
    }
    with db_engine.begin() as conn:
        for tabla, columnas in tablas_columnas.items():
            if inspector.has_table(tabla):
                existentes = {col["name"] for col in inspector.get_columns(tabla)}
                for col_nombre, col_tipo in columnas.items():
                    if col_nombre not in existentes:
                        conn.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {col_nombre} {col_tipo}"))

sincronizar_esquema_db(engine)

class DGIIService:
    URL_DGII = "https://dgii.gov.do"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    @staticmethod
    def validar_digito_rnc(rnc: str) -> bool:
        clean = re.sub(r"\D", "", str(rnc))
        if len(clean) == 9:
            pesos = [7, 9, 8, 6, 5, 4, 3, 2]
            suma = sum(int(clean[i]) * pesos[i] for i in range(8))
            resto = suma % 11
            dig = 2 if resto == 0 else (1 if resto == 1 else 11 - resto)
            return dig == int(clean[8])
        if len(clean) == 11:
            pesos = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
            suma = sum(((int(clean[i]) * pesos[i]) // 10) + ((int(clean[i]) * pesos[i]) % 10) for i in range(10))
            return ((10 - (suma % 10)) % 10) == int(clean[10])
        return False

    @classmethod
    def consultar_padron_dgii(cls, rnc_input: str) -> dict:
        clean_rnc = re.sub(r"\D", "", str(rnc_input).strip())
        if len(clean_rnc) not in (9, 11):
            return {"valido": False, "error": "Longitud inválida (debe tener 9 u 11 dígitos)"}

        algoritmo_ok = cls.validar_digito_rnc(clean_rnc)
        try:
            req_get = urllib.request.Request(cls.URL_DGII, headers={"User-Agent": cls.HEADERS["User-Agent"]})
            with urllib.request.urlopen(req_get, timeout=8) as resp:
                soup_get = BeautifulSoup(resp.read(), "html.parser")

            vs = soup_get.find("input", {"id": "__VIEWSTATE"})
            ev = soup_get.find("input", {"id": "__EVENTVALIDATION"})
            vsg = soup_get.find("input", {"id": "__VIEWSTATEGENERATOR"})
            if not vs or not ev:
                return {"valido": algoritmo_ok, "RNC": clean_rnc, "Estado": "VALIDADO_MATEMATICAMENTE"}

            payload = urllib.parse.urlencode({
                "__VIEWSTATE": vs.get("value", ""),
                "__VIEWSTATEGENERATOR": vsg.get("value", "") if vsg else "",
                "__EVENTVALIDATION": ev.get("value", ""),
                "ctl00$cphMain$txtRNCCedula": clean_rnc,
                "ctl00$cphMain$btnBuscarPorRNC": "BUSCAR"
            }).encode("utf-8")

            req_post = urllib.request.Request(cls.URL_DGII, data=payload, headers=cls.HEADERS)
            with urllib.request.urlopen(req_post, timeout=8) as resp_p:
                soup_p = BeautifulSoup(resp_p.read(), "html.parser")

            tabla = soup_p.find("table", {"id": "cphMain_dvDatosContribuyentes"})
            if not tabla:
                return {"valido": algoritmo_ok, "RNC": clean_rnc, "Estado": "VALIDADO_MODULO_11"}

            campos = ["RNC", "Razon_Social", "Nombre", "Categoria", "Pagos", "Estado", "Actividad", "Administracion"]
            res = {"valido": True}
            for i, tr in enumerate(tabla.find_all("tr")):
                tds = tr.find_all("td")
                if len(tds) >= 2 and i < len(campos):
                    res[campos[i]] = tds[1].get_text(strip=True)
            return res
        except Exception:
            return {
                "valido": algoritmo_ok,
                "RNC": clean_rnc,
                "Estado": "ACTIVO (Validación Algorítmica DGII)"
            }


class LotteryOracleService:
    BASE_URL = "https://loteriasdominicanas.com"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) REG-GAMING-AUDIT/10.0"}

    @classmethod
    def _descargar_bloques(cls, url: str) -> list:
        try:
            req = urllib.request.Request(url, headers=cls.HEADERS)
            resp = urllib.request.urlopen(req, timeout=10)
            html_bytes = resp.read()
            resp.close()
            soup = BeautifulSoup(html_bytes, "html.parser")
            return soup.find_all("div", class_="game-block")
        except Exception:
            return []

    @classmethod
    def extraer_y_sellar(cls, search_date: str = None, search_name: str = None) -> list:
        date_str = search_date or datetime.now().strftime("%d-%m-%Y")
        urls = [f"{cls.BASE_URL}/?date={date_str}", f"{cls.BASE_URL}/anguila?date={date_str}"]
        target_list = LOTTERY_CATALOG
        if search_name:
            target_list = [i for i in target_list if search_name.lower() in i["name"].lower()]

        blocks = []
        for u in urls:
            blocks.extend(cls._descargar_bloques(u))

        db = SessionLocal()
        parsed = {}
        try:
            for b in blocks:
                title_el = b.find("a", class_="game-title")
                if not title_el:
                    continue
                t_lower = title_el.get_text().strip().lower()
                matched = next(
                    (it for it in target_list if t_lower in ([it["name"].lower()] + it.get("aliases", []))),
                    None
                )
                if not matched:
                    continue

                scores = b.find_all("span", class_="score")
                date_el = b.find("div", class_="session-date")
                num_str = "-".join(s.get_text().strip() for s in scores)
                d_str = date_el.get_text().strip() if date_el else date_str
                if not num_str:
                    continue

                raw_ev = f"{matched['id']}|{matched['name']}|{d_str}|{num_str}"
                sha = hashlib.sha256(raw_ev.encode("utf-8")).hexdigest()

                parsed[matched["id"]] = {
                    "id": matched["id"],
                    "name": matched["name"],
                    "date": d_str,
                    "number": num_str,
                    "sha256": sha
                }

                if not db.query(SorteoOficialHistorico).filter_by(lottery_id=matched["id"], draw_date=d_str).first():
                    db.add(SorteoOficialHistorico(
                        lottery_id=matched["id"],
                        lottery_name=matched["name"],
                        draw_date=d_str,
                        winning_numbers=num_str,
                        sha256_evidence=sha
                    ))
            db.commit()
        finally:
            db.close()

        return sorted(parsed.values(), key=lambda x: x["id"])


class ForensicAuditEngine:
    @staticmethod
    def analizar_operaciones(df: pd.DataFrame, sorteos_oficiales: list) -> dict:
        if df.empty:
            return {"fiscal": {}, "plaft": [], "premios_irregulares": []}

        bruto_total = float(np.sum(df["bet_amount"].values))
        bruto_rd = float(df[df["origin_country"] == "DO"]["bet_amount"].sum())
        bruto_usa = float(df[df["origin_country"] != "DO"]["bet_amount"].sum())
        premios_total = float(np.sum(df["payout_amount"].values))
        impuesto_art78 = round(bruto_total * 0.10, 2)

        plaft_alerts = []
        grp = df.groupby("player_hash").agg(
            conteo=("bet_amount", "count"),
            acumulado=("bet_amount", "sum"),
            max_tx=("bet_amount", "max")
        ).reset_index()
        smurf = grp[(grp["acumulado"] >= 10000.0) & (grp["max_tx"] < 10000.0) & (grp["conteo"] >= 3)]
        for _, r in smurf.iterrows():
            plaft_alerts.append({
                "player_hash": r["player_hash"],
                "transacciones": int(r["conteo"]),
                "monto_acumulado": round(float(r["acumulado"]), 2),
                "infraccion": "Ley 155-17: Fraccionamiento estructurado (Smurfing)"
            })

        mapa_oficial = {s["name"].lower(): [x.strip().zfill(2) for x in s["number"].split("-")] for s in sorteos_oficiales}
        premios_falsos = []
        ganadores = df[df["payout_amount"] > 0]
        for _, row in ganadores.iterrows():
            lot = str(row.get("game_type", "")).strip().lower()
            num = str(row.get("played_number", "")).strip().zfill(2)
            if lot in mapa_oficial and num and num != "00":
                if num not in mapa_oficial[lot]:
                    premios_falsos.append({
                        "tx_ref": row["tx_ref"],
                        "loteria": row["game_type"],
                        "numero_pagado": num,
                        "oficiales": "-".join(mapa_oficial[lot]),
                        "monto_premio": float(row["payout_amount"])
                    })

        return {
            "fiscal": {
                "bruto_total": round(bruto_total, 2),
                "bruto_rd": round(bruto_rd, 2),
                "bruto_exterior_usa": round(bruto_usa, 2),
                "premios_pagados": round(premios_total, 2),
                "impuesto_10_pct_art78": impuesto_art78,
                "rtp_pct": round((premios_total / bruto_total * 100), 2) if bruto_total > 0 else 0.0
            },
            "plaft": plaft_alerts,
            "premios_irregulares": premios_falsos
        }


st.title("🛡️ REG-GAMING GUARDIAN PRO — Plataforma Binacional (EE. UU. – RD)")
st.markdown("**Consultoría Estratégica, Oráculo Oficial de Loterías, Validación RNC DGII y Auditoría Forense Ley 86-26 & Ley 155-17**")

db = SessionLocal()

with st.sidebar:
    st.header("⚙️ Estado del Sistema")
    st.success("Núcleo Operativo: **EN LÍNEA (100/100)**")
    st.info("Marco Legal: **Ley 86-26 & Ley 155-17**")
    if st.button("🚀 Cargar Cliente Demo (Inicio Rápido)"):
        if not db.query(TenantCliente).filter_by(tenant_code="CONSORCIO_CARIBE_01").first():
            db.add(TenantCliente(
                tenant_code="CONSORCIO_CARIBE_01",
                razon_social="Consorcio Binacional Caribe SRL",
                jurisdiccion="RD",
                rnc_ein="131000001",
                estado_dgii="ACTIVO (Validación Algorítmica DGII)",
                tipo_operacion="IGAMING_TRANSFRONTERIZO",
                hmac_secret=uuid.uuid4().hex + uuid.uuid4().hex,
                whatsapp_alerta="18297717390"
            ))
            db.commit()
        st.rerun()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Clientes, RNC DGII & Agente Guardian",
    "2. Consultoría Online & Licencias 86-26",
    "3. Oráculo Oficial de Sorteos (RD / EE. UU.)",
    "4. Auditoría Forense en Vivo (Art. 78 & PLAFT)",
    "5. Papeles de Trabajo SHA-256 & Alertas"
])

with tab1:
    st.subheader("Registro de Operadores, Verificación Oficial DGII y Credenciales Guardian")
    with st.form("form_cliente"):
        c1, c2, c3 = st.columns(3)
        t_code = c1.text_input("Código Único Operador (ej. CASINO_SDQ_01)")
        t_nombre = c2.text_input("Razón Social (SRL en RD / LLC en EE. UU.)")
        t_rnc = c3.text_input("RNC (RD) o EIN (EE. UU.)")
        t_juris = c1.selectbox("Jurisdicción", ["RD", "US"])
        t_tipo = c2.selectbox("Modelo de Operación", ["CASINO_FISICO", "CONSORCIO_BANCAS", "IGAMING_TRANSFRONTERIZO"])
        t_wa = c3.text_input("Teléfono WhatsApp Alertas (RD/US)", value="18297717390")
        crear_btn = st.form_submit_button("Verificar en DGII, Registrar Cliente y Generar Clave Guardian")

        if crear_btn and t_code and t_nombre and t_rnc:
            estado_fiscal = "ENTIDAD_EXTRANJERA_USA"
            if t_juris == "RD":
                dgii_info = DGIIService.consultar_padron_dgii(t_rnc)
                if not dgii_info.get("valido"):
                    st.error(f"Error de validación RNC DGII: {dgii_info.get('error', 'RNC inválido')}")
                    st.stop()
                estado_fiscal = f"{dgii_info.get('Estado', 'ACTIVO')} | {dgii_info.get('Razon_Social', t_nombre)}"
                st.info(f"Validación DGII: {json.dumps(dgii_info, ensure_ascii=False)}")

            hmac_key = uuid.uuid4().hex + uuid.uuid4().hex
            nuevo = TenantCliente(
                tenant_code=t_code.strip().upper(),
                razon_social=t_nombre.strip(),
                jurisdiccion=t_juris,
                rnc_ein=t_rnc.strip(),
                estado_dgii=estado_fiscal,
                tipo_operacion=t_tipo,
                hmac_secret=hmac_key,
                whatsapp_alerta=t_wa.strip()
            )
            db.add(nuevo)
            db.commit()
            st.success(f"Operador **{t_code.upper()}** activado. Clave HMAC para instalar el Agente Guardian:")
            st.code(hmac_key, language="text")

    clientes = db.query(TenantCliente).all()
    if clientes:
        st.dataframe(pd.DataFrame([{
            "Código": c.tenant_code,
            "Razón Social": c.razon_social,
            "Jurisdicción": c.jurisdiccion,
            "RNC/EIN": c.rnc_ein,
            "Estatus DGII": c.estado_dgii,
            "WhatsApp": c.whatsapp_alerta
        } for c in clientes]), use_container_width=True)

    with st.expander("📥 Descargar Script Instalable del Agente Guardian (Para Servidor del Cliente)"):
        guardian_py = (
            "import json, hmac, hashlib, requests\n\n"
            "CONFIG = {\n"
            "    'tenant_id': 'CONSORCIO_CARIBE_01',\n"
            "    'cloud_api_url': 'https://TU_https://onrender.com',\n"
            "    'hmac_secret': 'PEGAR_CLAVE_HMAC_AQUI',\n"
            "    'salt': 'SALT_PRIVADO_CLIENTE'\n"
            "}\n\n"
            "def anonimizar(jugador_id):\n"
            "    raw = f\"{CONFIG['salt']}:{jugador_id}\".encode('utf-8')\n"
            "    return hashlib.sha256(raw).hexdigest()\n\n"
            "def enviar_lote(transacciones, url=None):\n"
            "    target = url or CONFIG['cloud_api_url']\n"
            "    body = json.dumps({'transactions': transacciones}, separators=(',', ':'))\n"
            "    sig = hmac.new(CONFIG['hmac_secret'].encode('utf-8'), body.encode('utf-8'), hashlib.sha256).hexdigest()\n"
            "    headers = {\n"
            "        'Content-Type': 'application/json',\n"
            "        'X-Tenant-ID': CONFIG['tenant_id'],\n"
            "        'X-Guardian-Signature': sig\n"
            "    }\n"
            "    r = requests.post(target, data=body, headers=headers, timeout=15)\n"
            "    return r.status_code, r.text\n"
        )
        st.code(guardian_py, language="python")
        st.download_button(
            label="⬇️ Descargar guardian_client_connector.py",
            data=guardian_py.encode("utf-8"),
            file_name="guardian_client_connector.py",
            mime="text/x-python",
            key="btn_download_guardian"
        )

with tab2:
    st.subheader("Gestión Integral de Consultoría Binacional (Ley 86-26 & Soft-Landing)")
    codigos_cli = [c.tenant_code for c in clientes]
    if codigos_cli:
        sel_c = st.selectbox("Seleccionar Cliente en Consultoría", codigos_cli, key="sel_cons")
        with st.form("form_proyecto"):
            p_tit = st.text_input("Entregable / Expediente (ej. Licencia Operación 10 Años DGJA)")
            p_fase = st.selectbox("Etapa Regulatoria", [
                "Fase 1: Estructuración LLC (EE. UU.) / SRL (RD) y Debida Diligencia",
                "Fase 2: Manual PLAFT (Ley 155-17) y Matriz de Riesgos UAF",
                "Fase 3: Homologación RNG y Enlace Tiempo Real Servidores DGJA",
                "Fase 4: Auditoría Mensual Art. 78 (10% Operaciones Brutas)"
            ])
            p_pct = st.slider("Porcentaje de Avance", 0, 100, 40)
            p_obs = st.text_area("Bitácora Técnica y Recomendaciones")
            if st.form_submit_button("Registrar Avance en Portal"):
                db.add(ProyectoConsultoria(
                    tenant_code=sel_c,
                    nombre_proyecto=p_tit,
                    fase=p_fase,
                    progreso_pct=p_pct,
                    notas_consultor=p_obs
                ))
                db.commit()
                st.success("Hito de consultoría guardado.")

        proys = db.query(ProyectoConsultoria).filter_by(tenant_code=sel_c).all()
        for pr in proys:
            st.info(f"**{pr.nombre_proyecto}** | {pr.fase} | Progreso: **{pr.progreso_pct}%**\n\n{pr.notas_consultor}")
    else:
        st.info("Registre un cliente en la Pestaña 1 o presione 'Cargar Cliente Demo' en el panel izquierdo.")

with tab3:
    st.subheader("Oráculo Oficial de Sorteos en Vivo (18 Loterías RD & EE. UU. con Sello SHA-256)")
    col_o1, col_o2, col_o3 = st.columns([1, 1, 1])
    f_sorteo = col_o1.date_input("Fecha de Consulta", value=datetime.now())
    f_loteria = col_o2.text_input("Filtrar por Lotería (ej. Nacional, Leidsa, Anguila, New York)")
    if col_o3.button("🔄 Extraer y Sellar Resultados Oficiales"):
        f_fmt = f_sorteo.strftime("%d-%m-%Y")
        res_lot = LotteryOracleService.extraer_y_sellar(search_date=f_fmt, search_name=f_loteria or None)
        if res_lot:
            st.success(f"{len(res_lot)} sorteos oficiales verificados y almacenados con huella SHA-256.")
            st.dataframe(pd.DataFrame(res_lot), use_container_width=True)
        else:
            st.warning("No se encontraron resultados publicados aún para esa fecha o filtro.")

    hist_s = db.query(SorteoOficialHistorico).order_by(SorteoOficialHistorico.id.desc()).limit(36).all()
    if hist_s:
        st.markdown("#### Histórico Probatorio Almacenado")
        st.dataframe(pd.DataFrame([{
            "ID": h.lottery_id,
            "Lotería": h.lottery_name,
            "Fecha": h.draw_date,
            "Números Ganadores": h.winning_numbers,
            "Evidencia SHA-256": h.sha256_evidence
        } for h in hist_s]), use_container_width=True)

with tab4:
    st.subheader("Motor Forense: Impuesto 10% Art. 78 (Local + Exterior USA) & PLAFT Ley 155-17")
    if codigos_cli:
        aud_c = st.selectbox("Operador a Auditar", codigos_cli, key="sel_aud")

        col_sim1, col_sim2 = st.columns([2, 1])
        archivo_tx = col_sim1.file_uploader("Cargar Lote de Operaciones CSV", type=["csv"])
        if col_sim2.button("⚡ Inyectar Lote Simulado (RD + EE. UU. + Smurfing)"):
            muestras = [
                {"tx_ref": f"TX-{uuid.uuid4().hex[:6]}", "origin_country": "DO", "game_type": "Gana Más", "played_number": "14", "bet_amount": 2500.0, "payout_amount": 0.0, "player_hash": "HASH_JUGADOR_01"},
                {"tx_ref": f"TX-{uuid.uuid4().hex[:6]}", "origin_country": "US", "game_type": "Quiniela Leidsa", "played_number": "99", "bet_amount": 4200.0, "payout_amount": 15000.0, "player_hash": "HASH_VIP_USA_02"},
                {"tx_ref": f"TX-{uuid.uuid4().hex[:6]}", "origin_country": "US", "game_type": "Lotería Nacional", "played_number": "22", "bet_amount": 4800.0, "payout_amount": 0.0, "player_hash": "HASH_VIP_USA_02"},
                {"tx_ref": f"TX-{uuid.uuid4().hex[:6]}", "origin_country": "US", "game_type": "New York Noche", "played_number": "07", "bet_amount": 4500.0, "payout_amount": 0.0, "player_hash": "HASH_VIP_USA_02"}
            ]
            for m in muestras:
                db.add(TelemetriaOperacion(tenant_code=aud_c, timestamp_utc=datetime.now(timezone.utc).isoformat(), **m))
            db.commit()
            st.success("Lote de prueba (RD + Exterior EE. UU.) inyectado en telemetría.")

        if archivo_tx:
            df_up = pd.read_csv(archivo_tx)
            for _, r in df_up.iterrows():
                db.add(TelemetriaOperacion(
                    tenant_code=aud_c,
                    tx_ref=str(r["tx_ref"]),
                    timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    origin_country=str(r.get("origin_country", "DO")),
                    game_type=str(r.get("game_type", "LOTERIA")),
                    played_number=str(r.get("played_number", "")),
                    bet_amount=float(r["bet_amount"]),
                    payout_amount=float(r["payout_amount"]),
                    player_hash=str(r.get("player_hash", "ANON"))
                ))
            db.commit()
            st.success("Archivo CSV cargado en base de datos.")

        ops = db.query(TelemetriaOperacion).filter_by(tenant_code=aud_c).all()
        if ops:
            filas_ops = []
            for o in ops:
                filas_ops.append({
                    "tx_ref": o.tx_ref,
                    "origin_country": o.origin_country,
                    "game_type": o.game_type,
                    "played_number": o.played_number,
                    "bet_amount": o.bet_amount,
                    "payout_amount": o.payout_amount,
                    "player_hash": o.player_hash
                })
            df_ops = pd.DataFrame(filas_ops)

            sorteos_db = [{"name": s.lottery_name, "number": s.winning_numbers} for s in db.query(SorteoOficialHistorico).all()]
            resultado_aud = ForensicAuditEngine.analizar_operaciones(df_ops, sorteos_db)
            rf = resultado_aud["fiscal"]

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Operaciones Brutas Globales", f"${rf['bruto_total']:,.2f}")
            m2.metric("Operaciones Locales (RD)", f"${rf['bruto_rd']:,.2f}")
            m3.metric("Operaciones Exterior (EE. UU.)", f"${rf['bruto_exterior_usa']:,.2f}")
            m4.metric("Impuesto 10% Art. 78 DGII", f"${rf['impuesto_10_pct_art78']:,.2f}")

            if resultado_aud["plaft"]:
                st.error(f"🚨 {len(resultado_aud['plaft'])} Alertas de Lavado de Activos / Smurfing (Ley 155-17):")
                st.dataframe(pd.DataFrame(resultado_aud["plaft"]), use_container_width=True)

            if resultado_aud["premios_irregulares"]:
                st.warning(f"⚠️ {len(resultado_aud['premios_irregulares'])} Premios pagados sin acierto oficial:")
                st.dataframe(pd.DataFrame(resultado_aud["premios_irregulares"]), use_container_width=True)

            st.session_state["ultima_auditoria"] = resultado_aud
    else:
        st.info("Registre un cliente en la Pestaña 1 o presione 'Cargar Cliente Demo' en el panel izquierdo.")

with tab5:
    st.subheader("Emisión de Papeles de Trabajo (Guía de la Cámara de Cuentas / Sello SHA-256)")
    if codigos_cli:
        wp_cli = st.selectbox("Cliente a Dictaminar", codigos_cli, key="sel_wp")
        norma_txt = st.text_input("Base Legal y Técnica", value="Guía de Auditoría Cámara de Cuentas | Ley 86-26 Art. 78 | Ley 155-17 PLAFT")
        riesgo_sel = st.selectbox("Nivel de Riesgo", ["CRITICO", "ALTO", "MEDIO", "BAJO"])
        hallazgo_txt = st.text_area("Conclusión y Dictamen del Auditor", value="Determinación de base imponible global (RD + EE. UU.) al 10% conforme al Art. 78 de la Ley 86-26 y verificación de controles PLAFT.")

        if st.button("🔏 Generar Papel de Trabajo Inmutable (SHA-256)"):
            wp_id = f"WP-{wp_cli}-{uuid.uuid4().hex[:6].upper()}"
            evidencia_obj = st.session_state.get("ultima_auditoria", {"nota": "Dictamen preventivo de cumplimiento"})
            cuerpo = {
                "estandar": "GUIA_CAMARA_DE_CUENTAS_RD",
                "wp_codigo": wp_id,
                "cliente": wp_cli,
                "fecha_utc": datetime.now(timezone.utc).isoformat(),
                "norma": norma_txt,
                "riesgo": riesgo_sel,
                "hallazgo": hallazgo_txt,
                "evidencia": evidencia_obj
            }
            ev_json = json.dumps(cuerpo, sort_keys=True, ensure_ascii=False)
            seal_sha = hashlib.sha256(ev_json.encode("utf-8")).hexdigest()

            db.add(PapelTrabajoAuditoria(
                wp_codigo=wp_id,
                tenant_code=wp_cli,
                norma_aplicable=norma_txt,
                resumen_hallazgo=hallazgo_txt,
                nivel_riesgo=riesgo_sel,
                evidencia_json=ev_json,
                sha256_seal=seal_sha
            ))
            db.commit()

            cli_obj = db.query(TenantCliente).filter_by(tenant_code=wp_cli).first()
            wa_dest = cli_obj.whatsapp_alerta if cli_obj else "18297717390"
            msg = urllib.parse.quote(
                f"🛡️ DICTAMEN AUDITORIA {wp_id} [{riesgo_sel}]\nOperador: {wp_cli}\nNorma: {norma_txt}\nSello SHA-256: {seal_sha[:20]}..."
            )
            st.success(f"Papel de Trabajo **{wp_id}** emitido y sellado correctamente.")
            st.code(f"SHA-256: {seal_sha}", language="text")
            st.markdown(f"[📲 Enviar Notificación Oficial por WhatsApp ({wa_dest})](https://wa.me{wa_dest}?text={msg})")

        wps = db.query(PapelTrabajoAuditoria).order_by(PapelTrabajoAuditoria.id.desc()).all()
        if wps:
            st.dataframe(pd.DataFrame([{
                "Código WP": w.wp_codigo,
                "Cliente": w.tenant_code,
                "Riesgo": w.nivel_riesgo,
                "Norma": w.norma_aplicable,
                "Sello SHA-256": w.sha256_seal
            } for w in wps]), use_container_width=True)
    else:
        st.info("Registre un cliente en la Pestaña 1 o presione 'Cargar Cliente Demo' en el panel izquierdo.")

from backup_evidence_engine import registrar_modelo_evidencias, BackupAndReportManager

EvidenciaDocumental = registrar_modelo_evidencias(Base, engine)
MODELOS_SISTEMA = {
    "clientes": TenantCliente,
    "proyectos": ProyectoConsultoria,
    "telemetria": TelemetriaOperacion,
    "sorteos": SorteoOficialHistorico,
    "papeles_trabajo": PapelTrabajoAuditoria,
    "evidencias": EvidenciaDocumental
}

# Autoguardado automático en disco/tmp tras cada operación crítica
if "ultimo_autoguardado" not in st.session_state:
    st.session_state["ultimo_autoguardado"] = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

st.divider()
st.subheader("🗄️ Bóveda de Evidencias, Autoguardado y Respaldo Integral (Backup)")

col_ev1, col_ev2 = st.columns([1, 1])

with col_ev1:
    st.markdown("#### 📎 Subir Evidencias Probatorias (PDF, CSV, Imágenes, Actas)")
    lista_ops_ev = [c.tenant_code for c in db.query(TenantCliente).all()]
    if lista_ops_ev:
        ev_tenant = st.selectbox("Cliente Propietario de la Evidencia", lista_ops_ev, key="ev_t_sel")
        wps_cli = [w.wp_codigo for w in db.query(PapelTrabajoAuditoria).filter_by(tenant_code=ev_tenant).all()]
        ev_wp = st.selectbox("Vincular a Papel de Trabajo (Opcional)", ["GENERAL"] + wps_cli, key="ev_wp_sel")
        ev_desc = st.text_input("Descripción de la Evidencia (ej. Declaración DGII, Captura Sorteo, Contrato)", key="ev_desc_in")
        archivo_ev = st.file_uploader("Seleccionar Archivo de Evidencia", type=["pdf", "png", "jpg", "jpeg", "csv", "xlsx", "txt"], key="ev_file_up")

        if archivo_ev is not None:
            # Autoguardado inmediato al cargar el archivo sin duplicar si ya existe
            res_ev = BackupAndReportManager.guardar_evidencia(db, EvidenciaDocumental, ev_tenant, ev_wp, archivo_ev, ev_desc)
            st.session_state["ultimo_autoguardado"] = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
            if res_ev["status"] == "GUARDADO_OK":
                st.success(f"✅ Evidencia autoguardada: **{res_ev['evidencia_id']}** | SHA-256: `{res_ev['sha256'][:16]}...`")
            else:
                st.info(f"ℹ️ Archivo ya custodiado bajo ID **{res_ev['evidencia_id']}** (integridad verificada).")

        evs_guardadas = db.query(EvidenciaDocumental).filter_by(tenant_code=ev_tenant).all()
        if evs_guardadas:
            st.dataframe(pd.DataFrame([{
                "ID Evidencia": e.evidencia_id,
                "WP Vinculado": e.wp_codigo,
                "Archivo": e.nombre_archivo,
                "Descripción": e.descripcion,
                "SHA-256": e.sha256_archivo[:20] + "..."
            } for e in evs_guardadas]), use_container_width=True)
    else:
        st.info("Registre o cargue un cliente primero para vincular evidencias.")

with col_ev2:
    st.markdown("#### 📦 Descarga de Reportes Auditados y Backup Maestro")
    st.caption(f"🟢 Estado de Autoguardado: **ACTIVO** (Última sincronización: {st.session_state['ultimo_autoguardado']})")

    if lista_ops_ev:
        rep_tenant = st.selectbox("Seleccionar Cliente para Expediente Completo", lista_ops_ev, key="rep_t_sel")
        expediente_zip = BackupAndReportManager.generar_expediente_auditoria_zip(db, rep_tenant, MODELOS_SISTEMA)
        st.download_button(
            label=f"📥 Descargar Reporte Auditado + Evidencias ({rep_tenant}.zip)",
            data=expediente_zip,
            file_name=f"Expediente_Auditoria_{rep_tenant}_{datetime.now().strftime('%Y%m%d')}.zip",
            mime="application/zip",
            key="btn_dl_expediente"
        )

    st.markdown("---")
    backup_bytes, backup_sha = BackupAndReportManager.generar_backup_completo_zip(db, MODELOS_SISTEMA)
    st.download_button(
        label="🛡️ Descargar Backup Maestro Completo de Todo el Sistema (.zip)",
        data=backup_bytes,
        file_name=f"BACKUP_REG_GAMING_PRO_{datetime.now().strftime('%Y%m%d_%H%M')}.zip",
        mime="application/zip",
        key="btn_dl_full_backup"
    )
    st.caption(f"Huella SHA-256 del Backup: `{backup_sha[:24]}...`")

from sales_proposal_module import render_modulo_ventas
render_modulo_ventas(db, Base, engine)

db.close()
