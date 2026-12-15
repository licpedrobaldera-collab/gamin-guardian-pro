import os
import io
import json
import uuid
import zipfile
import hashlib
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text, LargeBinary
from sqlalchemy.orm import Session

def registrar_modelo_evidencias(Base, engine):
    class EvidenciaDocumental(Base):
        __tablename__ = "evidencias_documentales"
        __table_args__ = {"extend_existing": True}
        id = Column(Integer, primary_key=True, index=True)
        evidencia_id = Column(String(50), unique=True, nullable=False)
        tenant_code = Column(String(50), index=True, nullable=False)
        wp_codigo = Column(String(50), index=True, default="GENERAL")
        nombre_archivo = Column(String(255), nullable=False)
        tipo_mime = Column(String(100), nullable=False)
        descripcion = Column(Text)
        contenido_binario = Column(LargeBinary, nullable=False)
        sha256_archivo = Column(String(64), nullable=False)
        subido_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    Base.metadata.create_all(bind=engine)
    return EvidenciaDocumental

class BackupAndReportManager:
    """
    Gestiona autoguardado incremental, respaldo completo en ZIP (JSON + Evidencias)
    y generación de paquetes de reporte auditado sin alterar la base de datos.
    """

    @staticmethod
    def guardar_evidencia(db: Session, EvidenciaModel, tenant_code: str, wp_codigo: str, uploaded_file, descripcion: str) -> dict:
        raw_bytes = uploaded_file.getvalue()
        sha_file = hashlib.sha256(raw_bytes).hexdigest()
        ev_id = f"EVID-{uuid.uuid4().hex[:8].upper()}"

        # Evitar duplicados exactos por hash en el mismo cliente
        existente = db.query(EvidenciaModel).filter_by(tenant_code=tenant_code, sha256_archivo=sha_file).first()
        if existente:
            return {"status": "DUPLICADO_OMITIDO", "evidencia_id": existente.evidencia_id, "sha256": sha_file}

        nuevo = EvidenciaModel(
            evidencia_id=ev_id,
            tenant_code=tenant_code,
            wp_codigo=wp_codigo or "GENERAL",
            nombre_archivo=uploaded_file.name,
            tipo_mime=uploaded_file.type or "application/octet-stream",
            descripcion=descripcion,
            contenido_binario=raw_bytes,
            sha256_archivo=sha_file
        )
        db.add(nuevo)
        db.commit()
        return {"status": "GUARDADO_OK", "evidencia_id": ev_id, "sha256": sha_file}

    @staticmethod
    def generar_backup_completo_zip(db: Session, modelos: dict) -> tuple:
        """
        Extrae toda la data relacional y archivos binarios en un ZIP sellado con SHA-256.
        Operación 100% de solo lectura (no modifica ni borra registros).
        """
        buffer = io.BytesIO()
        resumen_manifest = {
            "sistema": "REG-GAMING GUARDIAN PRO",
            "fecha_backup_utc": datetime.now(timezone.utc).isoformat(),
            "conteos": {}
        }

        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. Exportar tablas relacionales a JSON
            for nombre_tabla, Modelo in modelos.items():
                if nombre_tabla == "evidencias":
                    continue
                registros = db.query(Modelo).all()
                lista_dicts = []
                for r in registros:
                    item = {c.name: getattr(r, c.name) for c in r.__table__.columns}
                    for k, v in item.items():
                        if isinstance(v, datetime):
                            item[k] = v.isoformat()
                    lista_dicts.append(item)

                resumen_manifest["conteos"][nombre_tabla] = len(lista_dicts)
                zf.writestr(f"datos_db/{nombre_tabla}.json", json.dumps(lista_dicts, indent=2, ensure_ascii=False))

            # 2. Exportar archivos de evidencia adjuntos
            EvidenciaModel = modelos.get("evidencias")
            if EvidenciaModel:
                evidencias = db.query(EvidenciaModel).all()
                resumen_manifest["conteos"]["evidencias_archivos"] = len(evidencias)
                indice_ev = []
                for ev in evidencias:
                    ruta_interna = f"evidencias/{ev.tenant_code}/{ev.evidencia_id}_{ev.nombre_archivo}"
                    zf.writestr(ruta_interna, ev.contenido_binario)
                    indice_ev.append({
                        "evidencia_id": ev.evidencia_id,
                        "tenant_code": ev.tenant_code,
                        "wp_codigo": ev.wp_codigo,
                        "archivo": ev.nombre_archivo,
                        "sha256": ev.sha256_archivo,
                        "descripcion": ev.descripcion
                    })
                zf.writestr("datos_db/indice_evidencias.json", json.dumps(indice_ev, indent=2, ensure_ascii=False))

            # 3. Sellar manifiesto de integridad
            manifest_str = json.dumps(resumen_manifest, indent=2, ensure_ascii=False)
            manifest_sha = hashlib.sha256(manifest_str.encode("utf-8")).hexdigest()
            resumen_manifest["sha256_manifest"] = manifest_sha
            zf.writestr("MANIFEST_INTEGRIDAD_SHA256.json", json.dumps(resumen_manifest, indent=2, ensure_ascii=False))

        buffer.seek(0)
        zip_bytes = buffer.getvalue()
        zip_sha256 = hashlib.sha256(zip_bytes).hexdigest()
        return zip_bytes, zip_sha256

    @staticmethod
    def generar_expediente_auditoria_zip(db: Session, tenant_code: str, modelos: dict) -> bytes:
        """
        Genera un paquete descargable específico por cliente con su Dictamen Ejecutivo (Markdown/TXT),
        Papeles de Trabajo SHA-256, liquidación Art. 78 y todas sus evidencias adjuntas.
        """
        buffer = io.BytesIO()
        TenantModel = modelos["clientes"]
        WPModel = modelos["papeles_trabajo"]
        EvidenciaModel = modelos["evidencias"]

        cliente = db.query(TenantModel).filter_by(tenant_code=tenant_code).first()
        wps = db.query(WPModel).filter_by(tenant_code=tenant_code).all()
        evs = db.query(EvidenciaModel).filter_by(tenant_code=tenant_code).all()

        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            # Informe Ejecutivo Consolidado
            lineas = [
                "====================================================================",
                "EXPEDIENTE OFICIAL DE AUDITORIA FORENSE Y CUMPLIMIENTO (LEY 86-26)",
                "====================================================================",
                f"Fecha de Emisión (UTC): {datetime.now(timezone.utc).isoformat()}",
                f"Operador Auditado: {cliente.razon_social if cliente else tenant_code} ({tenant_code})",
                f"RNC / EIN: {cliente.rnc_ein if cliente else 'N/A'} | Estatus DGII: {cliente.estado_dgii if cliente else 'N/A'}",
                f"Marco Normativo: Ley núm. 86-26 (Art. 78), Ley núm. 155-17 PLAFT y Guía Cámara de Cuentas",
                "--------------------------------------------------------------------\n",
                "1. PAPELES DE TRABAJO EMITIDOS Y SELLADOS (SHA-256):"
            ]
            for w in wps:
                lineas.append(f"\n[Código: {w.wp_codigo}] | Riesgo: {w.nivel_riesgo}")
                lineas.append(f"Norma: {w.norma_aplicable}")
                lineas.append(f"Dictamen: {w.resumen_hallazgo}")
                lineas.append(f"Sello Criptográfico SHA-256: {w.sha256_seal}")
                zf.writestr(f"papeles_trabajo/{w.wp_codigo}_evidencia.json", w.evidencia_json)

            lineas.append("\n--------------------------------------------------------------------")
            lineas.append("2. INDICE DE EVIDENCIAS DOCUMENTALES ADJUNTAS:")
            for e in evs:
                lineas.append(f"- {e.evidencia_id} | Archivo: {e.nombre_archivo} | WP: {e.wp_codigo} | SHA-256: {e.sha256_archivo}")
                zf.writestr(f"evidencias_adjuntas/{e.evidencia_id}_{e.nombre_archivo}", e.contenido_binario)

            zf.writestr(f"INFORME_EJECUTIVO_{tenant_code}.txt", "\n".join(lineas))

        buffer.seek(0)
        return buffer.getvalue()
