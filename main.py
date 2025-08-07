import streamlit as st
import requests
import pyperclip
import random
import csv
from datetime import datetime

# Función para generar números Luhn válidos
def generar_luhn(bin_prefix):
    numero_sin_verificar = ''
    for digito in bin_prefix:
        if digito.lower() == 'x':
            numero_sin_verificar += str(random.randint(0, 9))
        else:
            numero_sin_verificar += digito

    if not numero_sin_verificar.isdigit():
        raise ValueError("El BIN debe contener solo dígitos o 'x'")

    if len(numero_sin_verificar) > 15:
        numero_sin_verificar = numero_sin_verificar[:15]

    suma = 0
    for i, digito in enumerate(reversed(numero_sin_verificar)):
        n = int(digito)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        suma += n

    digito_verificacion = (10 - (suma % 10)) % 10
    return numero_sin_verificar + str(digito_verificacion)

# Función para verificar números Luhn
def verificar_luhn(numero):
    if not numero.isdigit():
        return False
    suma = 0
    for i, digito in enumerate(reversed(numero)):
        n = int(digito)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        suma += n
    return suma % 10 == 0

# Función para verificar BIN usando la API de BINList
def bin_checker(bin_number):
    headers = {'Accept-Version': '3'}
    try:
        response = requests.get(f'https://lookup.binlist.net/{bin_number}', headers=headers, timeout=5)
        response.raise_for_status()  # Lanza una excepción si la respuesta es 4xx o 5xx
        data = response.json()
        result = f"**BIN Information:**\n"
        result += f"- Scheme: `{data.get('scheme', 'N/A')}`\n"
        result += f"- Type: `{data.get('type', 'N/A')}`\n"
        result += f"- Brand: `{data.get('brand', 'N/A')}`\n"
        if 'country' in data:
            result += f"- Country: `{data['country'].get('name', 'N/A')}` {data['country'].get('emoji', '')}\n"
            result += f"- Currency: `{data['country'].get('currency', 'N/A')}`\n"
        if 'bank' in data:
            result += f"- Bank: `{data['bank'].get('name', 'N/A')}`\n"
            result += f"- URL: `{data['bank'].get('url', 'N/A')}`\n"
            result += f"- Phone: `{data['bank'].get('phone', 'N/A')}`\n"
        return result
    except requests.exceptions.Timeout:
        return "Error: La solicitud ha excedido el tiempo de espera."
    except requests.exceptions.RequestException as e:
        return f"Error al consultar la API: {e}"

# Guardar tarjetas generadas en CSV
def guardar_tarjetas(resultados):
    with open("BinGuardados.csv", mode="a", newline="") as f:
        writer = csv.writer(f)
        for tarjeta in resultados:
            writer.writerow([tarjeta, datetime.now().strftime('%Y-%m-%d %H:%M:%S')])

# Función para obtener correo temporal
def obtener_correo_temporal():
    response = requests.get('https://api.temp-mail.org/request/domains/format/json')
    if response.status_code == 200:
        dominio = response.json()[0]
        correo_temporal = f"usuario@{dominio}"
        return correo_temporal
    return "No se pudo generar un correo temporal."

# ======================
# Streamlit App
# ======================
st.set_page_config(page_title="Generador de BIN", layout="centered")
st.title("🎴 Generador de Tarjetas - Friends School")

st.markdown("Este generador crea tarjetas válidas con algoritmo Luhn. También puedes verificar BIN.")

# Entrada de datos
with st.form("bin_form"):
    bin_input = st.text_input("🔢 BIN (usa 'x' para dígitos aleatorios):", value="453900xxxxxxxx")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        mes = st.selectbox("Mes", [str(i).zfill(2) for i in range(1, 13)], index=0)
    with col2:
        año = st.selectbox("Año", [str(i).zfill(2) for i in range(23, 31)], index=1)
    with col3:
        cantidad = st.selectbox("Cantidad", [10, 15, 50, 100], index=0)

    generar = st.form_submit_button("Generar Tarjetas")

if generar:
    resultados = []
    tarjetas_generadas = 0
    intentos = 0
    intentos_maximos = cantidad * 10

    bin_base = bin_input.strip()
    if len(bin_base) < 15:
        bin_base = bin_base + 'x' * (15 - len(bin_base))
    elif len(bin_base) > 15:
        bin_base = bin_base[:15]

    with st.spinner('Generando tarjetas...'):
        while tarjetas_generadas < cantidad and intentos < intentos_maximos:
            intentos += 1
            try:
                tarjeta = generar_luhn(bin_base)
                if verificar_luhn(tarjeta):
                    cvv = str(random.randint(100, 999))
                    resultados.append(f"{tarjeta}|{mes}|{año}|{cvv}")
                    tarjetas_generadas += 1
            except:
                pass

    if resultados:
        st.success(f"✅ {len(resultados)} tarjetas generadas.")
        st.text_area("🎯 Resultados", value="\n".join(resultados), height=200)
        pyperclip.copy('\n'.join(resultados))
        guardar_tarjetas(resultados)
        st.info("📋 Las tarjetas han sido copiadas al portapapeles y guardadas.")
    else:
        st.warning("⚠️ No se pudo generar ninguna tarjeta válida.")

# BIN Checker
st.markdown("---")
st.header("🔍 Verificar BIN")
bin_check_input = st.text_input("Introduce el BIN para verificar (mínimo 6 dígitos):", value=bin_input[:8])
if st.button("Consultar BIN"):
    if len(bin_check_input) >= 6 and all(c.isdigit() or c == 'x' for c in bin_check_input):
        resultado = bin_checker(bin_check_input)
        st.markdown(resultado)
    else:
        st.warning("⚠️ El BIN debe tener al menos 6 dígitos y solo contener dígitos o 'x'.")

# Ver tarjetas guardadas
st.markdown("---")
if st.button("📁 Ver Tarjetas Guardadas"):
    try:
        with open("BinGuardados.csv", "r") as f:
            st.text_area("Tarjetas Guardadas", value=f.read(), height=200)
    except FileNotFoundError:
        st.info("No hay tarjetas guardadas todavía.")

# Créditos e info
with st.expander("ℹ️ Créditos e Información"):
    st.markdown("""
    - **Autor**: Curso Python - Friends School
    - **Versión**: cc-genpro1
    - **Descripción**: Generador de tarjetas con validación Luhn y verificador de BIN.
    """)

# Enlace correo temporal
st.markdown("---")
if st.button("📬 Obtener Correo Temporal"):
    correo = obtener_correo_temporal()
    st.write(f"Tu correo temporal es: {correo}")


