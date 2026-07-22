# Mapa de Boxes — Hospital

Aplicación interactiva para gestionar boxes médicos por piso.

## Uso local

```bash
pip install streamlit
streamlit run app.py
```

Abre http://localhost:8501 en el navegador.

## Deploy en Streamlit Cloud

1. Crea un repo en GitHub: https://github.com/new
2. Nombre: `box-map`
3. Clona en tu PC:
   ```bash
   git clone https://github.com/Kizbell/box-map.git
   cd box-map
   ```
4. Copia los archivos de esta carpeta al repo
5. Push:
   ```bash
   git add .
   git commit -m "Initial commit"
   git push
   ```
6. Ve a https://share.streamlit.io/ → New app → conecta el repo
7. Selecciona main branch, app.py
8. Deploy — te da un link público

Listo en 2 minutos desde el navegador.
