🛡️ REG-GAMING GUARDIAN PRO — Plataforma Binacional de Fiscalización y Auditoría (EE. UU. – RD)



REG-GAMING GUARDIAN PRO es una plataforma integral en la nube de auditoría continua, inteligencia tributaria y cumplimiento normativo diseñada para supervisar, validar y auditar operaciones de casinos, bancas de lotería, consorcios deportivos y plataformas de iGaming bajo la Ley núm. 86-26 (de Casinos, Loterías y Juegos de Azar) y la Ley núm. 155-17 (contra el Lavado de Activos y el Financiamiento del Terrorismo) de la República Dominicana.
🌐 Portal en Vivo: https://reg-gaming-guardian-pro.onrender.com

🎯 Capacidades Principales del Sistema

1. Liquidación Tributaria Transfronteriza (Art. 78, Ley 86-26):
	• Calcula y concilia automáticamente el impuesto mensual del 10 % sobre operaciones brutas generadas en plataformas digitales y puntos autorizados.
	• Segrega las operaciones originadas en territorio dominicano (DO) frente a las realizadas desde el exterior, como Estados Unidos (US).
2. Debida Diligencia Fiscal en Tiempo Real (Padrón DGII):
	• Verifica la validez matemática (Módulo 11) y el estatus activo de los RNC y Cédulas de operadores y socios directamente frente a los registros de la Dirección General de Impuestos Internos (DGII).
3. Oráculo Oficial de Sorteos con Cadena de Custodia (SHA-256):
	• Extrae y sella criptográficamente los resultados oficiales de los 18 principales sorteos dominicanos y estadounidenses (Nacional, Leidsa, Real, Loteka, Primera, La Suerte, LoteDom, Anguila, New York y Florida).
	• Cruza los tickets pagados contra los números oficiales para detectar pagos irregulares.
4. Detección Forense PLAFT (Ley 155-17):
	• Identifica patrones de fraccionamiento estructurado (smurfing) y pagos de premios sin acierto oficial, generando alertas tempranas para reporte ante la Unidad de Análisis Financiero (UAF).
5. Papeles de Trabajo Inmutables & Bóveda de Evidencias:
	• Emite dictámenes técnicos estandarizados bajo la Guía de Auditoría de la Cámara de Cuentas de la República Dominicana, sellados con huella SHA-256 y notificación directa vía WhatsApp.
	• Permite adjuntar evidencias documentales (PDF, imágenes, CSV), autoguardar cada registro y descargar expedientes auditados o respaldos completos (.zip) con manifiesto de integridad.

🏗️ Arquitectura del Repositorio (Despliegue Render Blueprint)

Mostrar el código
Descargar diagrama en formato SVG

⚙️ Instalación y Despliegue en Producción


1. Despliegue Automático en Render.com (Blueprint)

1. Conecta este repositorio de GitHub (licpedrobaldera-collab/GAMIN-GUARDIAN-PRO) en Render -> New -> Blueprint.
2. Render leerá render.yaml y levantará automáticamente:
	• reg-gaming-guardian-pro: Interfaz web de consultoría y auditoría (app.py).
	• reg-gaming-guardian-api: Endpoint POST /api/v1/ingest (api_ingest.py).
	• reg-gaming-db: Base de datos PostgreSQL persistente compartida por ambos servicios.
3. El sistema incluye auto-migración segura (sincronizar_columnas_db), por lo que cualquier actualización de esquema se aplica al arrancar sin perder datos existentes.

2. Instalación del Agente Guardian en Servidores de Clientes (RD / EE. UU.)

1. En la Pestaña 1 del portal web, registra el operador (validando su RNC en DGII o EIN en EE. UU.) y copia su Clave Secreta HMAC.
2. Instala las dependencias ligeras en el servidor del cliente:bash
pip install requests sqlalchemy pyodbc
Usa el código con precaución.
3. Configura guardian_agent_prod.py con el tenant_id, la clave hmac_secret y la URL de tu API (https://reg-gaming-guardian-api.onrender.com/api/v1/ingest).
4. Ejecuta el agente en segundo plano:bash
python guardian_agent_prod.py
Usa el código con precaución.
(El agente lee en modo Solo Lectura, anonimiza cédulas/IDs con SHA-256 en origen y resguarda lotes en SQLite local si ocurre un corte de internet).

🔒 Seguridad, Privacidad y Respaldo

• Cero exposición de datos personales (PII): Los identificadores de jugadores se convierten en hashes SHA-256 irreversibles antes de salir del servidor del cliente.
• Autenticación Criptográfica: Cada paquete recibido por la API valida la cabecera X-Guardian-Signature mediante HMAC-SHA256.
• Respaldo Maestro Verificable: Desde la sección inferior Bóveda de Evidencias y Backup, el auditor puede descargar en un clic toda la base de datos relacional y los archivos adjuntos dentro de un .zip acompañado de MANIFEST_INTEGRIDAD_SHA256.json.
