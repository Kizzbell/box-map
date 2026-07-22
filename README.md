# Mapa de Boxes — Hospital

Aplicación interactiva para gestionar boxes médicos por piso. **Los datos se guardan en Google Sheets.**

## Configuración Google Sheets + Streamlit Cloud

### 1. Crear Google Sheet

1. Ve a https://sheets.google.com
2. Crea un documento nuevo, llámalo `box_data`
3. Copia el ID de la URL (entre `/d/` y `/edit`), lo necesitarás

### 2. Crear Google Service Account

1. Ve a https://console.cloud.google.com/
2. Crea un **proyecto nuevo** (llámalo "box-map")
3. Habilita **Google Sheets API**:
   - En búsqueda, escribe "Google Sheets API"
   - Click en habilitarlo
4. Crea una **Service Account**:
   - Ve a "Service Accounts"
   - "Create Service Account"
   - Nombre: `box-map-app`
   - Skip los otros pasos
5. En la tabla, click en tu service account
   - Ve a **Keys**
   - **Add Key** → **Create new key** → JSON
   - Se descarga un archivo `.json`

### 3. Configurar en Streamlit Cloud

1. Abre tu app en https://share.streamlit.io/ (ya deployada)
2. Menú (≡) → **Settings** → **Secrets**
3. Copia el contenido de tu JSON descargado
4. Pega en el editor de Secrets
5. Agrega al inicio:
   ```
   gsheets_id = "TU_ID_DE_LA_HOJA_GOOGLE"
   ```
6. Save

Listo — la app ahora guarda en Google Sheets automáticamente.

## Uso local

```bash
pip install -r requirements.txt
streamlit run app.py
```

Usa JSON local (sin Google Sheets).
