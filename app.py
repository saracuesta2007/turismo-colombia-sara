import streamlit as st
import pandas as pd
import requests

# ---------------------------------------------------------
# Aplicación: análisis del turismo en Colombia
# Autora: Sara Johana Cuesta
# Asignatura: Materiales de construcción
# Fuente: Portal Nacional de Datos Abiertos de Colombia
# ---------------------------------------------------------

st.set_page_config(
    page_title="Turismo en Colombia | Sara Johana Cuesta",
    page_icon="🇨🇴",
    layout="wide"
)

DATASET_ID = "thwd-ivmp"
API_URL = f"https://www.datos.gov.co/resource/{DATASET_ID}.json"
SOURCE_URL = f"https://www.datos.gov.co/Comercio-Industria-y-Turismo/Registro-Nacional-de-Turismo-RNT/{DATASET_ID}"

@st.cache_data(ttl=3600, show_spinner="Consultando los datos oficiales de turismo...")
def cargar_datos():
    """Descarga todos los registros disponibles desde la API de Datos Abiertos."""
    filas = []
    limite = 50000
    desplazamiento = 0

    while True:
        parametros = {
            "$limit": limite,
            "$offset": desplazamiento
        }
        respuesta = requests.get(API_URL, params=parametros, timeout=90)
        respuesta.raise_for_status()
        bloque = respuesta.json()

        if not bloque:
            break

        filas.extend(bloque)
        if len(bloque) < limite:
            break
        desplazamiento += limite

    if not filas:
        raise ValueError("La fuente no devolvió registros.")

    df = pd.DataFrame(filas)

    # Nombres legibles para presentar y analizar los campos.
    posibles_nombres = {
        "departamento": ["departamento"],
        "municipio": ["municipio"],
        "estado": ["estado_rnt"],
        "categoria": ["categoria"],
        "subcategoria": ["sub_categoria", "subcategoria"],
        "establecimiento": ["razon_social_establecimiento"],
        "habitaciones": ["numero_de_habitaciones", "habitaciones"],
        "camas": ["numero_de_camas", "camas"],
        "codigo_rnt": ["codigo_rnt"]
    }

    renombrar = {}
    for nombre_nuevo, candidatos in posibles_nombres.items():
        for candidato in candidatos:
            if candidato in df.columns:
                renombrar[candidato] = nombre_nuevo
                break

    df = df.rename(columns=renombrar)

    # Garantiza las columnas mínimas para la aplicación.
    for columna in ["departamento", "municipio", "estado", "categoria",
                    "subcategoria", "establecimiento", "habitaciones",
                    "camas", "codigo_rnt"]:
        if columna not in df.columns:
            df[columna] = None

    for columna in ["habitaciones", "camas"]:
        df[columna] = pd.to_numeric(df[columna], errors="coerce").fillna(0)

    for columna in ["departamento", "municipio", "estado", "categoria",
                    "subcategoria", "establecimiento"]:
        df[columna] = df[columna].fillna("No informado").astype(str).str.strip()

    return df


st.title("🇨🇴 Turismo en Colombia")
st.subheader("Registro Nacional de Turismo — análisis de prestadores turísticos")
st.markdown("**Elaborado por:** Sara Johana Cuesta  \n**Asignatura:** Materiales de construcción")

st.write(
    "Esta aplicación consulta el Registro Nacional de Turismo (RNT), una base de datos "
    "pública que reúne información de los prestadores de servicios turísticos inscritos "
    "en Colombia. Su propósito es identificar cómo se distribuyen los establecimientos "
    "turísticos por departamento, municipio y categoría, para facilitar la consulta "
    "y apoyar el análisis de la oferta turística nacional."
)
st.markdown(f"**Fuente oficial:** [Portal Nacional de Datos Abiertos — Registro Nacional de Turismo]({SOURCE_URL})")

try:
    df = cargar_datos()
except Exception as error:
    st.error("No fue posible cargar los datos desde el portal. Verifica tu conexión e inténtalo nuevamente.")
    st.caption(f"Detalle técnico: {error}")
    st.stop()

# Indicadores
total_registros = len(df)
total_departamentos = df["departamento"].nunique()
total_municipios = df["municipio"].nunique()
total_activos = df["estado"].str.upper().str.contains("ACTIV", na=False).sum()

st.markdown("### Indicadores generales")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Registros turísticos", f"{total_registros:,}".replace(",", "."))
c2.metric("Departamentos", f"{total_departamentos:,}".replace(",", "."))
c3.metric("Municipios", f"{total_municipios:,}".replace(",", "."))
c4.metric("Registros activos", f"{total_activos:,}".replace(",", "."))

st.markdown("---")
st.markdown("### Distribución de prestadores turísticos por departamento")
agrupacion = (
    df.groupby("departamento", dropna=False)
      .size()
      .reset_index(name="Cantidad de prestadores")
      .sort_values("Cantidad de prestadores", ascending=False)
      .head(15)
)
st.caption("Se muestran los 15 departamentos con mayor cantidad de registros en el conjunto de datos.")
grafico = agrupacion.set_index("departamento")
st.bar_chart(grafico, y="Cantidad de prestadores", use_container_width=True)
st.dataframe(agrupacion, hide_index=True, use_container_width=True)

st.markdown("---")
st.markdown("### Consulta de establecimientos por departamento")
departamentos = sorted(df["departamento"].dropna().unique().tolist())
seleccion = st.selectbox("Selecciona un departamento:", ["Todos"] + departamentos)

if seleccion == "Todos":
    filtrado = df.copy()
else:
    filtrado = df[df["departamento"] == seleccion].copy()

columnas_tabla = [
    "codigo_rnt", "establecimiento", "departamento", "municipio",
    "estado", "categoria", "subcategoria", "habitaciones", "camas"
]
tabla = filtrado[columnas_tabla].rename(columns={
    "codigo_rnt": "Código RNT",
    "establecimiento": "Establecimiento",
    "departamento": "Departamento",
    "municipio": "Municipio",
    "estado": "Estado del registro",
    "categoria": "Categoría",
    "subcategoria": "Subcategoría",
    "habitaciones": "Habitaciones",
    "camas": "Camas"
})

st.write(f"**Registros encontrados:** {len(tabla):,}".replace(",", "."))
st.dataframe(tabla, hide_index=True, use_container_width=True)

st.markdown("---")
st.caption(
    "Nota: los indicadores y gráficos se calculan con los registros que entrega la fuente "
    "oficial al momento de consultar la aplicación. La información puede cambiar cuando "
    "el Ministerio actualiza el conjunto de datos."
)
st.caption("Proyecto académico | Sara Johana Cuesta | Materiales de construcción")
