import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import types

# 1. Configuración de la página
st.set_page_config(page_title="Asistente IA para Comercios", page_icon="🤖")
st.title("🤖 Asistente Virtual para tu Negocio")
st.write("Sube tu catálogo o lista de precios en PDF y prueba cómo responde tu bot.")

# 2. Leer la API Key oculta desde Secrets (o pedirla si no existe)
api_key = st.secrets.get("GEMINI_API_KEY", "")

# 3. Barra lateral para configurar el negocio
with st.sidebar:
    st.header("Configuración del Comercio")
    if not api_key:
        api_key = st.text_input("Tu API Key de Gemini:", type="password").strip()
    nombre_negocio = st.text_input("Nombre del negocio:", value="Mi Comercio")
    archivo_pdf = st.file_uploader("Sube tu lista de precios o info (PDF)", type="pdf")

# Función para extraer el texto del PDF
def leer_pdf(archivo):
    lector = PdfReader(archivo)
    texto = ""
    for pagina in lector.pages:
        texto += pagina.extract_text() or ""
    return texto

# 4. Lógica principal del chat
if archivo_pdf and api_key:
    if "contexto_negocio" not in st.session_state:
        with st.spinner("Leyendo catálogo..."):
            st.session_state.contexto_negocio = leer_pdf(archivo_pdf)
            st.success("¡Catálogo cargado con éxito!")

    if "mensajes" not in st.session_state:
        st.session_state.mensajes = []

    for msg in st.session_state.mensajes:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if pregunta := st.chat_input("Escribe una consulta como si fueras un cliente..."):
        st.session_state.mensajes.append({"role": "user", "content": pregunta})
        with st.chat_message("user"):
            st.markdown(pregunta)

        instrucciones = f"""
        Eres el asistente virtual de atención al cliente de '{nombre_negocio}'.
        Responde dudas de clientes de forma amable, breve y directa, ideal para WhatsApp.
        
        REGLA ESTRICTA: Responde ÚNICAMENTE usando la siguiente información del negocio. 
        Si te preguntan algo que no está en el texto, di amablemente que no tienes ese dato y ofrece comunicarlos con un vendedor humano. No inventes nada.

        INFORMACIÓN DEL NEGOCIO:
        {st.session_state.contexto_negocio}
        """

        cliente_ia = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                api_version="v1beta",
                headers={"x-goog-api-key": api_key}
            )
        )

        # Recortamos si el PDF es muy largo para evitar límites gratuitos
        texto_seguro = st.session_state.contexto_negocio[:100000]
        instrucciones_seguras = instrucciones.replace(st.session_state.contexto_negocio, texto_seguro)

        respuesta = None
        ultimo_error = ""
        for modelo_prueba in ["gemini-3.8-flash", "gemini-3-flash-preview", "gemini-2.5-flash-lite"]:
            try:
                respuesta = cliente_ia.models.generate_content(
                    model=modelo_prueba,
                    contents=f"{instrucciones_seguras}\n\nPregunta del cliente: {pregunta}"
                )
                break
            except Exception as e:
                ultimo_error = str(e)

        if respuesta:
            with st.chat_message("assistant"):
                st.markdown(respuesta.text)
            st.session_state.mensajes.append({"role": "assistant", "content": respuesta.text})
        else:
            st.error(f"No se pudo responder ahora. Detalle: {ultimo_error}")

else:
    st.info("👈 Sube un archivo PDF en el menú de la izquierda para empezar.")

