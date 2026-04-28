from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import pandas as pd
import requests
import folium
import time
import math

app = FastAPI()

# ============================
# LIBERAR CORS (frontend acessar backend)
# ============================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================
# FUNÇÕES DE ROTA
# ============================

def distancia(a, b):
    return math.sqrt((a[0] - b[0])**2 + (a[1] - b[1])**2)

def ordenar_rota(coords):
    if not coords:
        return []

    nao_visitados = coords.copy()
    rota = [nao_visitados.pop(0)]

    while nao_visitados:
        ultimo = rota[-1]
        proximo = min(nao_visitados, key=lambda x: distancia(ultimo, x))
        rota.append(proximo)
        nao_visitados.remove(proximo)

    return rota

# ============================
# ROTA PRINCIPAL (UPLOAD)
# ============================

@app.post("/upload")
async def upload(file: UploadFile = File(...)):

    print("Arquivo recebido:", file.filename)

    # ler excel
    df = pd.read_excel(file.file)

    coords = []

    # geocodificação
    for index, row in df.iterrows():
        endereco = f"{row['rua']}, {row['numero']}, {row['bairro']}, {row['cidade']}, {row['estado']}, {row['cep']}"

        print(f"\nBuscando: {endereco}")

        url = "https://nominatim.openstreetmap.org/search"

        params = {
            "q": endereco,
            "format": "json",
            "limit": 1
        }

        headers = {
            "User-Agent": "rota-app"
        }

        response = requests.get(url, params=params, headers=headers).json()

        # fallback (tenta sem número e CEP)
        if not response:
            endereco_simples = f"{row['rua']}, {row['bairro']}, {row['cidade']}, {row['estado']}"
            print(f"Tentando versão simplificada: {endereco_simples}")

            params["q"] = endereco_simples
            response = requests.get(url, params=params, headers=headers).json()

        if response:
            lat = float(response[0]["lat"])
            lon = float(response[0]["lon"])
            coords.append((lat, lon))
            print(f"OK → {lat}, {lon}")
        else:
            print(f"❌ Não encontrado: {endereco}")

        time.sleep(1)

    # ============================
    # ORDENAR ROTA
    # ============================

    rota = ordenar_rota(coords)

    print("\nORDEM DE ENTREGA:")
    for i, ponto in enumerate(rota):
        print(f"{i+1} → {ponto}")

    # ============================
    # GERAR MAPA
    # ============================

    if not rota:
        return {"error": "Nenhum endereço válido encontrado"}

    mapa = folium.Map(location=rota[0], zoom_start=13)

    # marcadores numerados
    for i, c in enumerate(rota):
        folium.Marker(
            location=c,
            popup=f"Entrega {i+1}"
        ).add_to(mapa)

    # linha da rota
    folium.PolyLine(rota, color="blue").add_to(mapa)

    mapa.save("mapa.html")

    print("\nMapa gerado com sucesso!")

    return {
        "map_url": "http://127.0.0.1:8000/mapa.html",
        "status": "ok"
    }

# ============================
# SERVIR O MAPA
# ============================

@app.get("/mapa.html")
def get_map():
    return FileResponse("mapa.html")