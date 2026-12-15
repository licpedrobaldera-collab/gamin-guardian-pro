import os
import smtplib
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from sqlalchemy import Column, Integer, String, DateTime

CONSULTOR_NOMBRE = "Lic. Pedro Aníbal Baldera Rondón"
CONSULTOR_CORREO = "licpedrobaldera@gmail.com"
CONSULTOR_TELEFONO = "1829-771-7390"
PORTAL_URL = "https://onrender.com"


def registrar_modelo_propuestas(Base, engine):
    class PropuestaComercialEnviada(Base):
        __tablename__ = "propuestas_comerciales_crm"
        __table_args__ = {"extend_existing": True}
        id = Column(Integer, primary_key=True, index=True)
        prospecto_empresa = Column(String(200), nullable=False)
        prospecto_contacto = Column(String(150), nullable=False)
        prospecto_correo = Column(String(150))
        prospecto_whatsapp = Column(String(50))
        canal_envio = Column(String(50), nullable=False)
        modalidad_oferta = Column(String(100), nullable=False)
        estado = Column(String(50), default="ENVIADA")
        enviado_en = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    Base.metadata.create_all(bind=engine)
    return PropuestaComercialEnviada


def construir_texto_propuesta(empresa: str, contacto: str, modalidad: str) -> str:
    fecha_hoy = datetime.now().strftime("%d/%m/%Y")
    return (
        "PROPUESTA EJECUTIVA DE IMPLEMENTACIÓN TECNOLÓGICA Y CUMPLIMIENTO NORMATIVO\n"
        "SISTEMA: REG-GAMING GUARDIAN PRO (EE. UU. – REPÚBLICA DOMINICANA)\n"
        "================================================================================\n"
        f"FECHA: {fecha_hoy}\n"
        f"DIRIGIDO A: {contacto} — {empresa}\n"
        f"PRESENTADO POR: {CONSULTOR_NOMBRE}\n"
        f"CORREO OFICIAL: {CONSULTOR_CORREO} | TELÉFONO / WHATSAPP: {CONSULTOR_TELEFONO}\n"
        f"PLATAFORMA EN VIVO: {PORTAL_URL}\n"
        "================================================================================\n\n"
        "1. DESCRIPCIÓN EJECUTIVA DEL SISTEMA\n"
        "REG-GAMING GUARDIAN PRO es una plataforma integral en la nube de auditoría continua, "
        "inteligencia tributaria y cumplimiento regulatorio diseñada para casinos, consorcios de "
        "bancas de lotería, bancas deportivas y operadores de iGaming con operaciones en República "
        "Dominicana y Estados Unidos.\n\n"
        "2. CAPACIDADES CLAVE Y CUMPLIMIENTO LEGAL (LEY 86-26 & LEY 155-17)\n"
        "- Liquidación Tributaria Transfronteriza (Art. 78, Ley núm. 86-26): Cálculo y conciliación "
        "automatizada del impuesto mensual del 10 % sobre operaciones brutas locales (RD) y en el exterior (EE. UU.).\n"
        "- Debida Diligencia Fiscal en Tiempo Real (DGII): Validación algorítmica y consulta directa "
        "del estatus de RNC/Cédula de operadores y socios ante la Dirección General de Impuestos Internos.\n"
        "- Oráculo Oficial de Sorteos con Cadena de Custodia (SHA-256): Extracción y sellado criptográfico "
        "de los 18 sorteos oficiales de RD y EE. UU. para auditar la legitimidad de premios pagados.\n"
        "- Prevención de Lavado de Activos PLAFT (Ley núm. 155-17): Detección temprana de fraccionamiento "
        "estructurado (Smurfing) y pagos irregulares para reportes ante la UAF.\n"
        "- Agente Guardian No Intrusivo: Conector en modo Solo Lectura que anonimiza datos personales en "
        "origen y transmite telemetría cifrada mediante HMAC-SHA256 sin afectar su sistema actual.\n"
        "- Papeles de Trabajo Inmutables: Dictámenes auditados bajo la Guía de la Cámara de Cuentas de la "
        "República Dominicana con firma digital SHA-256 y bóveda de evidencias.\n\n"
        "3. MODALIDAD DE CONTRATACIÓN SELECCIONADA\n"
        f">> {modalidad}\n\n"
        "4. CONTACTO DIRECTO PARA DEMOSTRACIÓN Y PUESTA EN MARCHA\n"
        f"{CONSULTOR_NOMBRE}\n"
        "Consultor Principal — Auditoría Forense & Cumplimiento Gaming (US / RD)\n"
        f"Teléfono / WhatsApp: {CONSULTOR_TELEFONO}\n"
        f"Correo Electrónico: {CONSULTOR_CORREO}\n"
        f"Demo Interactiva: {PORTAL_URL}\n"
    )


def enviar_correo_smtp(destinatario: str, asunto: str, cuerpo: str, app_password: str) -> tuple:
    try:
        msg = MIMEMultipart()
        msg["From"] = f"{CONSULTOR_NOMBRE} <{CONSULTOR_CORREO}>"
        msg["To"] = destinatario
        msg["Subject"] = asunto
        msg.attach(MIMEText(cuerpo, "plain", "utf-8"))

        with smtplib.SMTP_SSL("https://gmail.com", 465, timeout=15) as server:
            server.login(CONSULTOR_CORREO, app_password.strip())
            server.send_message(msg)
        return True, "Correo enviado exitosamente desde licpedrobaldera@gmail.com."
    except Exception as e:
        return False, f"Error SMTP: {str(e)}"

def render_modulo_ventas(db, Base, engine):
    PropuestaModel = registrar_modelo_propuestas(Base, engine)

    st.divider()
    st.subheader("💼 Módulo Comercial & Notificación de Propuestas en Línea")
    st.markdown(
        f"**Consultor Titular:** {CONSULTOR_NOMBRE} | "
        f"**Correo:** `{CONSULTOR_CORREO}` | "
        f"**WhatsApp / Tel:** `{CONSULTOR_TELEFONO}`"
    )

    col_v1, col_v2 = st.columns([1, 1])

    with col_v1:
        st.markdown("#### 1. Configurar Prospecto y Propuesta")
        p_empresa = st.text_input("Empresa / Consorcio / Entidad Prospecto", placeholder="Ej. Consorcio Loterías del Caribe SRL", key="crm_emp")
        p_contacto = st.text_input("Nombre del Directivo / Encargado", placeholder="Ej. Lic. Carlos Martínez", key="crm_cont")
        p_correo = st.text_input("Correo Electrónico del Prospecto", placeholder="gerencia@empresa.com", key="crm_mail")
        p_wa = st.text_input("WhatsApp del Prospecto (con código país, ej. 18095551234)", placeholder="18095551234", key="crm_wa")
        p_modalidad = st.selectbox(
            "Modalidad Comercial a Ofertar",
            [
                "Licencia SaaS Mensual + Agente Guardian (Operadores / Consorcios)",
                "Consultoría Integral Adecuación Ley 86-26 + Manual PLAFT 155-17",
                "Implementación Institucional / Fiscalización Remota (Entidades Reguladoras)",
                "Plan Piloto 30 Días con Auditoría Forense y Papeles de Trabajo SHA-256"
            ],
            key="crm_mod"
        )

        texto_propuesta = construir_texto_propuesta(
            p_empresa or "[Nombre de la Empresa]",
            p_contacto or "[Nombre del Directivo]",
            p_modalidad
        )

        st.download_button(
            label="📄 Descargar Propuesta Oficial (.txt)",
            data=texto_propuesta.encode("utf-8"),
            file_name=f"Propuesta_REG_GAMING_{datetime.now().strftime('%Y%m%d')}.txt",
            mime="text/plain",
            key="btn_dl_propuesta"
        )

    with col_v2:
        st.markdown("#### 2. Vista Previa y Envío Inmediato (Correo + WhatsApp)")
        st.text_area("Contenido de la Propuesta Profesional", value=texto_propuesta, height=260, key="crm_preview")

        wa_clean = "".join(filter(str.isdigit, p_wa))
        msg_wa_corto = (
            f"Saludos {p_contacto or ''}, le escribe el *{CONSULTOR_NOMBRE}*.\n\n"
            f"Le comparto nuestra propuesta ejecutiva del sistema *REG-GAMING GUARDIAN PRO* "
            f"(Auditoría Forense, Oráculo de Loterías, Validación DGII y Cumplimiento Ley 86-26 & PLAFT 155-17) "
            f"para *{p_empresa or 'su organización'}*.\n\n"
            f"🌐 Demo en vivo: {PORTAL_URL}\n"
            f"📧 Correo: {CONSULTOR_CORREO}\n"
            f"📞 Contacto: {CONSULTOR_TELEFONO}"
        )
        encoded_wa = urllib.parse.quote(msg_wa_corto)
        wa_url = f"https://wa.me{wa_clean}?text={encoded_wa}" if wa_clean else f"https://wa.me{encoded_wa}"

        c_btn1, c_btn2 = st.columns(2)
        c_btn1.markdown(f"[📲 Enviar Propuesta por WhatsApp]({wa_url})")

        mailto_subject = urllib.parse.quote(f"Propuesta Ejecutiva REG-GAMING GUARDIAN PRO — {p_empresa or 'Cumplimiento Ley 86-26'}")
        mailto_body = urllib.parse.quote(texto_propuesta[:1800])
        c_btn2.markdown(f"[✉️ Abrir en App de Correo](mailto:{p_correo}?subject={mailto_subject}&body={mailto_body})")

        with st.expander("🚀 Enviar Correo Directo en Línea desde el Sistema (SMTP Gmail)"):
            smtp_pass = os.getenv("GMAIL_APP_PASSWORD") or st.text_input(
                "Contraseña de Aplicación de Google (16 caracteres)",
                type="password",
                help="Configura GMAIL_APP_PASSWORD en las variables de entorno de Render para envío automático sin escribirla.",
                key="crm_smtp_pass"
            )
            if st.button("📤 Enviar Propuesta por Correo Ahora", key="btn_send_smtp"):
                if not p_correo or not p_empresa:
                    st.warning("Completa el nombre de la empresa y el correo del prospecto.")
                elif not smtp_pass:
                    st.warning("Ingresa tu Contraseña de Aplicación de Google o usa el botón 'Abrir en App de Correo'.")
                else:
                    ok, info_msg = enviar_correo_smtp(
                        p_correo.strip(),
                        f"Propuesta Ejecutiva REG-GAMING GUARDIAN PRO — {p_empresa}",
                        texto_propuesta,
                        smtp_pass
                    )
                    if ok:
                        db.add(PropuestaModel(
                            prospecto_empresa=p_empresa.strip(),
                            prospecto_contacto=p_contacto.strip() or "Directivo",
                            prospecto_correo=p_correo.strip(),
                            prospecto_whatsapp=wa_clean,
                            canal_envio="CORREO_SMTP_GMAIL",
                            modalidad_oferta=p_modalidad,
                            estado="ENVIADA_OK"
                        ))
                        db.commit()
                        st.success(info_msg)
                    else:
                        st.error(info_msg)

        if st.button("📝 Registrar Envío Manual / WhatsApp en Historial CRM", key="btn_log_crm"):
            if p_empresa:
                db.add(PropuestaModel(
                    prospecto_empresa=p_empresa.strip(),
                    prospecto_contacto=p_contacto.strip() or "Directivo",
                    prospecto_correo=p_correo.strip(),
                    prospecto_whatsapp=wa_clean,
                    canal_envio="WHATSAPP / MANUAL",
                    modalidad_oferta=p_modalidad,
                    estado="NOTIFICADA"
                ))
                db.commit()
                st.success("Propuesta registrada en la bitácora comercial.")
            else:
                st.warning("Indica el nombre de la empresa prospecto antes de registrar.")

    historial = db.query(PropuestaModel).order_by(PropuestaModel.id.desc()).all()
    if historial:
        st.markdown("#### 📊 Bitácora de Propuestas Comerciales Notificadas")
        filas = []
        for h in historial:
            filas.append({
                "ID": h.id,
                "Empresa Prospecto": h.prospecto_empresa,
                "Contacto": h.prospecto_contacto,
                "Correo": h.prospecto_correo,
                "WhatsApp": h.prospecto_whatsapp,
                "Modalidad": h.modalidad_oferta,
                "Canal": h.canal_envio,
                "Fecha UTC": h.enviado_en.strftime("%Y-%m-%d %H:%M") if h.enviado_en else ""
            })
        st.dataframe(pd.DataFrame(filas), use_container_width=True)

