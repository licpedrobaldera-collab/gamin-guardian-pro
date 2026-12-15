import os
import re
import json
import hmac
import uuid
import hashlib
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd
import streamlit as st
from bs4 import BeautifulSoup
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker
# ==============================================================================
# 1. CONFIGURACIÓN DE BASE DE DATOS (POSTGRESQL / SQLITE /tmp PRODUCCIÓN)
# ==============================================================================
import tempfile

def get_database_url() -> str:
    # 1. Prioridad: Variable de entorno (Render / Docker)
    db_url = os.getenv("DATABASE_URL")
    # 2. Segunda prioridad: Streamlit Secrets (Streamlit Cloud)
    if not db_url:
        try:
            if "DATABASE_URL" in st.secrets:
                db_url = st.secrets["DATABASE_URL"]
        except Exception:
            pass
    # 3. Fallback seguro con permisos de escritura garantizados (/tmp)
    if not db_url:
        tmp_db_path = os.path.join(tempfile.gettempdir(), "reg_gaming_guardian_prod.db")
        db_url = f"sqlite:///{tmp_db_path}"

    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    return db_url

RAW_DB_URL = get_database_url()
connect_args = {"check_same_thread": False} if RAW_DB_URL.startswith("sqlite") else {}
engine = create_engine(RAW_DB_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class TenantCliente(Base):
    __tablename__ = "tenants_clientes"
    id = Column(Integer, primary_key=True, index=True)
    tenant_code = Column(String(50), unique=True, index=True, nullable=False)
    razon_social = Column(String(200), nullable=False)
    jurisdiccion = Column(String(10), default="RD")
    rnc_ein = Column(String(50), nullable=False)
    estado_dgii = Column(String(100), default="PENDIENTE_VERIFICACION")
    tipo_operacion = Column(String(50), default="CASINO_IGAMING")
    hmac_secret = Column(String(128), nullable=False)
    whatsapp_alerta = Column(String(30), default="18297717390")
    creado_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))

class ProyectoConsultoria(Base):
    __tablename__ = "proyectos_consultoria"
    id = Column(Integer, primary_key=True, index=True)
    tenant_code = Column(String(50), index=True)
    nombre_proyecto = Column(String(200), nullable=False)
    fase = Column(String(100), nullable=False)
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

# ==============================================================================
# 2. CATÁLOGO MAESTRO DE LOTERÍAS (18 SORTEOS RD / EE. UU. CON ALIAS)
# ==============================================================================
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

# ==============================================================================
# 3. MOTORES DE AUDITORÍA: DGII, ORÁCULO DE SORTEOS, LEY 86-26 Y PLAFT 155-17
# ==============================================================================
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
            with urllib.request.urlopen(req_get, timeout=10) as resp:
                soup_get = BeautifulSoup(resp.read(), "html.parser")

            vs = soup_get.find("input", {"id": "__VIEWSTATE"})
            ev = soup_get.find("input", {"id": "__EVENTVALIDATION"})
            vsg = soup_get.find("input", {"id": "__VIEWSTATEGENERATOR"})
            if not vs or not ev:
                return {"valido": algoritmo_ok, "RNC": clean_rnc, "Estado": "VALIDADO_MATEMATICAMENTE_OFFLINE"}

            payload = urllib.parse.urlencode({
                "__VIEWSTATE": vs.get("value", ""),
                "__VIEWSTATEGENERATOR": vsg.get("value", "") if vsg else "",
                "__EVENTVALIDATION": ev.get("value", ""),
                "ctl00$cphMain$txtRNCCedula": clean_rnc,
                "ctl00$cphMain$btnBuscarPorRNC": "BUSCAR"
            }).encode("utf-8")

            req_post = urllib.request.Request(cls.URL_DGII, data=payload, headers=cls.HEADERS)
            with urllib.request.urlopen(req_post, timeout=10) as resp_p:
                soup_p = BeautifulSoup(resp_p.read(), "html.parser")

            tabla = soup_p.find("table", {"id": "cphMain_dvDatosContribuyentes"})
            if not tabla:
                return {"valido": False, "error": "No encontrado en padrón activo de la DGII"}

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
                "Estado": "ACTIVO (Validación Algorítmica Módulo 11)",
                "Nota": "Portal DGII temporalmente inaccesible desde nodo nube"
            }

class LotteryOracleService:
    BASE_URL = "https://loteriasdominicanas.com"
    HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) REG-GAMING-AUDIT/3.0"}

    @classmethod
    def extraer_y_sellar(cls, search_date: str = None, search_name: str = None) -> list:
        date_str = search_date or datetime.now().strftime("%d-%m-%Y")
