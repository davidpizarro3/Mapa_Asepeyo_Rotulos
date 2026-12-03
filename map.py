import time
import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium

# --- 1. Configuración de página ---
st.set_page_config(page_title="Mapa Rótulos Asepeyo", layout="wide")
st.title("Mapa de Estado de Rótulos Exteriores - Asepeyo")

# --- 2. Funciones auxiliares y Mapeo de Colores ---
def es_reparacion_26_27(estado):
    """Comprueba si el centro corresponde al estado de Reparación / Sustitución 26/27"""
    e = str(estado).strip().lower()
    return ('26/27' in e) or ('reparación' in e) or ('reparacion' in e) or ('sustitución' in e) or ('sustitucion' in e)

def get_estado_color(estado):
    """Mapea el estado del rótulo a colores hex para los pines y etiquetas del mapa"""
    estado_norm = str(estado).strip().lower()
    if es_reparacion_26_27(estado_norm):
        return '#0b4d1e'  # Verde muy oscuro (Reparación / Sustitución 26/27)
    if estado_norm in ['bueno', 'good']:
        return '#28a745'  # Verde medio (Bueno)
    if estado_norm in ['regular', 'fair', 'medio']:
        return '#fd7e14'  # Naranja
    if estado_norm in ['malo', 'bad', 'poor']:
        return '#dc3545'  # Rojo
    return '#6c757d'      # Gris para Pendiente o sin datos

def formatear_enlaces_certificados(valor, etiqueta, icono):
    """
    Convierte uno o varios enlaces separados por coma en HTML clicable.
    Si el valor está vacío o es 'NA', devuelve explícitamente 'NA'.
    """
    if pd.isna(valor):
        return f"<b>{icono} {etiqueta}:</b> <span style='color: #6c757d;'>NA</span>"

    texto = str(valor).strip()
    if texto == '' or texto.upper() == 'NA':
        return f"<b>{icono} {etiqueta}:</b> <span style='color: #6c757d;'>NA</span>"

    enlaces = [u.strip() for u in texto.split(',') if u.strip().startswith('http')]
    if not enlaces:
        return f"<b>{icono} {etiqueta}:</b> <span style='color: #6c757d;'>NA</span>"

    if len(enlaces) == 1:
        url_limpia = enlaces[0].replace(' ', '%20')
        return f"<a href='{url_limpia}' target='_blank' style='color: #0b4d1e; font-weight: bold;'>{icono} Ver {etiqueta}</a>"

    links_html = []
    for i, url in enumerate(enlaces, start=1):
        url_limpia = url.replace(' ', '%20')
        links_html.append(
            f"<a href='{url_limpia}' target='_blank' style='color: #0b4d1e; font-weight: bold;'>Doc {i}</a>"
        )
    return f"<b>{icono} {etiqueta}:</b> " + " | ".join(links_html)

# --- 3. Carga de Datos (Desde tu GitHub con actualización cada 60s) ---
@st.cache_data(ttl=60)
def load_data():
    csv_url = f"https://raw.githubusercontent.com/davidpizarro3/Mapa_Asepeyo_Rotulos/refs/heads/main/data.csv?v={int(time.time())}"

    try:
        df = pd.read_csv(csv_url)
        df.columns = df.columns.str.strip()

        # Separar la columna 'Geo-Loaction' en Latitude y Longitude
        if 'Geo-Loaction' in df.columns:
            coords = df['Geo-Loaction'].astype(str).str.split(',', expand=True)
            if coords.shape[1] >= 2:
                df['Latitude'] = pd.to_numeric(coords[0], errors='coerce')
                df['Longitude'] = pd.to_numeric(coords[1], errors='coerce')

        # Conservar 'NA' visible en la tabla solo para centros de Reparación / Sustitución 26/27
        if 'Estado Rótulo' in df.columns:
            mask_26_27 = df['Estado Rótulo'].apply(es_reparacion_26_27)
            for col_cert in ['Cert. Instalación', 'Cert. Residuos']:
                if col_cert in df.columns:
                    df.loc[mask_26_27, col_cert] = df.loc[mask_26_27, col_cert].fillna('NA')

        return df
    except Exception as e:
        st.error(f"⚠️ Error al cargar los datos desde GitHub. Revisa la URL o el archivo. Detalle: {e}")
        return pd.DataFrame()

df = load_data()

# --- 4. Filtros ---
st.header("Filtrar Centros")
col1, col2, col3 = st.columns(3)

if not df.empty:
    with col1:
        comunidad_filter = st.multiselect(
            "Comunidad",
            sorted(df['Comunidad'].dropna().unique()) if 'Comunidad' in df.columns else []
        )
    with col2:
        centre_filter = st.multiselect(
            "Centro",
            sorted(df['Centre'].dropna().unique()) if 'Centre' in df.columns else []
        )
    with col3:
        estado_filter = st.multiselect(
            "Estado del Rótulo",
            df['Estado Rótulo'].dropna().unique() if 'Estado Rótulo' in df.columns else []
        )

    filtered_df = df.copy()
    if comunidad_filter:
        filtered_df = filtered_df[filtered_df['Comunidad'].isin(comunidad_filter)]
    if centre_filter:
        filtered_df = filtered_df[filtered_df['Centre'].isin(centre_filter)]
    if estado_filter:
        filtered_df = filtered_df[filtered_df['Estado Rótulo'].isin(estado_filter)]
else:
    filtered_df = pd.DataFrame()
    st.warning("No se han podido cargar los datos para aplicar filtros.")

# --- 5. Mapa Interactivo ---
st.header("Mapa Interactivo")

# Leyenda compacta de colores
st.markdown(
    """
    <div style="display: flex; gap: 18px; flex-wrap: wrap; margin-bottom: 10px; font-size: 14px;">
        <span><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#0b4d1e; margin-right:5px;"></span><b>Reparación / Sustitución 26/27</b></span>
        <span><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#28a745; margin-right:5px;"></span>Bueno</span>
        <span><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#fd7e14; margin-right:5px;"></span>Regular</span>
        <span><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#dc3545; margin-right:5px;"></span>Malo</span>
        <span><span style="display:inline-block; width:12px; height:12px; border-radius:50%; background:#6c757d; margin-right:5px;"></span>Pendiente / Sin datos</span>
    </div>
    """,
    unsafe_allow_html=True
)

m = folium.Map(location=[40.4637, -3.7492], zoom_start=6, tiles="OpenStreetMap")
pins_layer = folium.FeatureGroup(name="📍 Rótulos", show=True)

if not filtered_df.empty:
    for idx, row in filtered_df.iterrows():
        if 'Latitude' in row and 'Longitude' in row and pd.notna(row['Latitude']) and pd.notna(row['Longitude']):
            estado = str(row.get('Estado Rótulo', 'Pendiente')).strip()
            pin_color = get_estado_color(estado)

            # Enlace a Google Maps en modo Street View
            gmaps_link = f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={row['Latitude']},{row['Longitude']}"

            # Enlace a la Licencia
            licencia_val = row.get('Licencia Rótulo', '')
            licencia_link = str(licencia_val).strip().replace(' ', '%20')
            if pd.notna(licencia_val) and licencia_link.startswith('http'):
                licencia_html = f'<a href="{licencia_link}" target="_blank" style="color: #28a745; font-weight: bold;">📄 Ver Licencia de Rotulación</a>'
            else:
                licencia_html = '<i style="color: gray;">Sin licencia adjunta</i>'

            # Enlace a Imágenes Extra
            imagenes_val = row.get('Imágenes', row.get('Imagenes', ''))
            imagenes_link = str(imagenes_val).strip().replace(' ', '%20')
            if pd.notna(imagenes_val) and imagenes_link.startswith('http'):
                imagenes_html = f'<br><a href="{imagenes_link}" target="_blank" style="color: #17a2b8; font-weight: bold;">📸 Ver Galería de Imágenes</a>'
            else:
                imagenes_html = '<br><i style="color: gray;">Sin imágenes adicionales</i>'

            # Bloque exclusivo para Reparación / Sustitución 26/27
            certs_html = ""
            if es_reparacion_26_27(estado):
                cert_inst_val = row.get('Cert. Instalación', row.get('Cert. instalación', ''))
                cert_res_val = row.get('Cert. Residuos', row.get('Cert. residuos', ''))

                inst_linea = formatear_enlaces_certificados(cert_inst_val, "Cert. Instalación", "📋")
                res_linea = formatear_enlaces_certificados(cert_res_val, "Cert. Residuos", "♻️")

                certs_html = f"""
                <div style="margin-top: 10px; padding: 8px; background-color: #eaf5ee; border-left: 4px solid #0b4d1e; font-size: 13px; color: #222;">
                    <b style="color: #0b4d1e;">Documentación 26/27:</b><br>
                    {inst_linea}<br>
                    {res_linea}
                </div>
                """

            # Observaciones
            observaciones_texto = row.get('Observaciones')
            obs_html = ""
            if pd.notna(observaciones_texto) and str(observaciones_texto).strip() != '':
                obs_html = f"""
                <div style='margin-top: 10px; padding: 8px; background-color: #fff9e6; border-left: 4px solid #ffc107; font-size: 13px; color: #333;'>
                    <b>Observaciones:</b><br>{str(observaciones_texto)}
                </div>
                """

            # Diseño del Popup
            popup_info = f"""
            <div style="font-family: Arial, sans-serif; min-width: 260px;">
                <h4 style="margin-bottom: 5px; color: #004b87;">{row.get('Centre', 'Desconocido')}</h4>
                <hr style="margin: 5px 0;">
                <p style="margin: 0 0 10px 0; font-size: 13px; color: #555;">
                    {row.get('Dirección Suministro', 'Dirección no disponible')}<br>
                    {row.get('Provincia', '')}
                </p>
                <b>Estado del Rótulo:</b>
                <span style="background-color: {pin_color}; color: white; padding: 2px 6px; border-radius: 4px; font-weight: bold; display: inline-block; margin-top: 3px;">{estado.upper()}</span><br><br>

                {licencia_html}
                {imagenes_html}

                {certs_html}
                {obs_html}

                <br>
                <a href="{gmaps_link}" target="_blank" style="text-decoration: none; color: #0056b3; font-weight: bold;">📍 Ver Rótulo en Street View</a>
            </div>
            """

            folium.CircleMarker(
                location=[row['Latitude'], row['Longitude']],
                radius=8 if es_reparacion_26_27(estado) else 7,
                color="white",
                weight=1.5 if es_reparacion_26_27(estado) else 1,
                fill=True,
                fill_color=pin_color,
                fill_opacity=1.0,
                popup=folium.Popup(popup_info, max_width=360),
                tooltip=f"{row.get('Centre', 'Centro Asepeyo')} ({estado})"
            ).add_to(pins_layer)

pins_layer.add_to(m)
folium.LayerControl(position='topleft', collapsed=False).add_to(m)

st_folium(m, width=1200, height=650, returned_objects=[])

# --- 6. Tabla de Datos y Exportación ---
st.header("Datos de los Centros")
if not filtered_df.empty:
    display_df = filtered_df.drop(columns=['Latitude', 'Longitude'], errors='ignore')
    st.dataframe(display_df, use_container_width=True)

    csv = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="Descargar datos filtrados (CSV)",
        data=csv,
        file_name='asepeyo_rotulos_filtrado.csv',
        mime='text/csv',
    )
else:
    st.info("No hay datos para mostrar en la tabla.")
