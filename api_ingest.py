import os
import hmac
import hashlib
from datetime import datetime, timezone
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

RAW_DB_URL = os.getenv("DATABASE_URL", "sqlite:///./reg_gaming_guardian_v8.db")
if RAW_DB_URL.startswith("postgres://"):
    RAW_DB_URL = RAW_DB_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(RAW_DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class TenantCliente(Base):
    __tablename__ = "tenants_clientes"
    id = Column(Integer, primary_key=True)
    tenant_code = Column(String(50), unique=True)
    hmac_secret = Column(String(128))

class TelemetriaOperacion(Base):
    __tablename__ = "telemetria_operaciones"
    id = Column(Integer, primary_key=True)
    tenant_code = Column(String(50))
    tx_ref = Column(String(100))
    timestamp_utc = Column(String(50))
    origin_country = Column(String(10))
    game_type = Column(String(80))
    played_number = Column(String(20))
    bet_amount = Column(Float)
    payout_amount = Column(Float)
    player_hash = Column(String(64))

Base.metadata.create_all(bind=engine)

app = FastAPI(title="REG-GAMING GUARDIAN INGEST API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root():
    return {"status": "GUARDIAN_API_ONLINE", "service": "reg-gaming-guardian-api"}

@app.post("/api/v1/ingest")
async def ingest_data(
    request: Request,
    x_tenant_id: str = Header(...),
    x_guardian_signature: str = Header(...)
):
    raw_body = await request.body()
    db = SessionLocal()
    try:
        tenant = db.query(TenantCliente).filter_by(tenant_code=x_tenant_id.upper()).first()
        if not tenant:
            raise HTTPException(status_code=401, detail="Cliente (Tenant) no autorizado")

        expected_sig = hmac.new(
            tenant.hmac_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, x_guardian_signature):
            raise HTTPException(status_code=403, detail="Firma HMAC inválida")

        payload = await request.json()
        txs = payload.get("transactions", [])
        for t in txs:
            db.add(TelemetriaOperacion(
                tenant_code=x_tenant_id.upper(),
                tx_ref=str(t["tx_ref"]),
                timestamp_utc=str(t.get("timestamp_utc", datetime.now(timezone.utc).isoformat())),
                origin_country=str(t.get("origin_country", "DO")),
                game_type=str(t.get("game_type", "LOTERIA")),
                played_number=str(t.get("played_number", "")),
                bet_amount=float(t["bet_amount"]),
                payout_amount=float(t["payout_amount"]),
                player_hash=str(t["player_hash"])
            ))
        db.commit()
        return {"status": "INGESTED_OK", "tenant": x_tenant_id.upper(), "records": len(txs)}
    finally:
        db.close()
