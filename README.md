🛡️ REG-GAMING GUARDIAN PRO — Plataforma Binacional de Fiscalización y Auditoría (EE. UU. – RD)

REG-GAMING GUARDIAN PRO es un ecosistema tecnológico de auditoría continua, inteligencia fiscal y cumplimiento normativo diseñado para supervisar, validar y auditar operaciones de casinos, bancas de lotería, consorcios deportivos y plataformas de iGaming bajo el marco de la Ley núm. 86-26 (de Casinos, Loterías y Juegos de Azar) y la Ley núm. 155-17 (contra el Lavado de Activos y el Financiamiento del Terrorismo) de la República Dominicana.

🎯 ¿Para qué sirve y qué problemas resuelve?

1. Control Tributario Transfronterizo (Art. 78, Ley 86-26): Calcula y concilia automáticamente el impuesto mensual del 10 % sobre operaciones brutas generadas en portales web y aplicaciones autorizadas, discriminando jugadas locales (República Dominicana) y apuestas realizadas desde el exterior (ej. Estados Unidos).
2. Debida Diligencia Fiscal en Tiempo Real (Padrón DGII): Verifica la validez matemática (Módulo 11) y el estatus activo de los RNC y Cédulas de operadores y socios directamente frente a los registros de la Dirección General de Impuestos Internos (DGII).
3. Oráculo Oficial de Sorteos con Cadena de Custodia (SHA-256): Extrae y sella criptográficamente los resultados oficiales de los 18 principales sorteos dominicanos y estadounidenses (Nacional, Leidsa, Real, Loteka, Primera, La Suerte, LoteDom, Anguila, New York y Florida) para auditar la legitimidad de cada premio pagado.
4. Detección Forense PLAFT (Ley 155-17): Identifica patrones de fraccionamiento estructurado (smurfing) y pagos de premios sobre números no ganadores, generando alertas tempranas para reporte ante la Unidad de Análisis Financiero (UAF).
5. Papeles de Trabajo Inmutables: Emite dictámenes técnicos estandarizados bajo la Guía de Auditoría de la Cámara de Cuentas de la República Dominicana, sellados con huella criptográfica SHA-256 y notificación inmediata vía WhatsApp.

🏗️ Arquitectura del Sistema

• Núcleo Central en la Nube (app.py): Interfaz ejecutiva en Streamlit respaldada por SQLAlchemy (PostgreSQL / SQLite), NumPy y Pandas para análisis estadístico y forense.
• Agente Guardian (guardian_client_connector.py): Conector ligero instalable en los servidores de los operadores (Windows/Linux) en modo de solo lectura, que anonimiza datos personales en origen y transmite paquetes firmados con HMAC-SHA256.

🚀 Guía Rápida de Despliegue (GitHub -> Streamlit Cloud / Render)


Archivos Requeridos en el Repositorio

• app.py — Aplicación principal unificada.
• requirements.txt — Dependencias de Python (streamlit, sqlalchemy, psycopg2-binary, pandas, numpy, beautifulsoup4, requests).
• render.yaml — Blueprint de despliegue automático con PostgreSQL en Render.com.
• Procfile — Comando de ejecución web (web: streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true).

Pasos de Instalación

1. Sube los archivos a tu repositorio de GitHub.
2. En Streamlit Community Cloud o Render.com, conecta el repositorio y selecciona app.py como punto de entrada.
3. (Opcional para persistencia permanente) Configura la variable de entorno DATABASE_URL con tu cadena de conexión PostgreSQL.
4. En la barra lateral de la aplicación, presiona "🚀 Cargar Cliente Demo (Inicio Rápido)" para probar el flujo completo de auditoría.
