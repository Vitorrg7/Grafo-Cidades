import pandas as pd
import geopandas as gpd
import requests
import time
import warnings
from math import radians, cos, sin, asin, sqrt

warnings.filterwarnings('ignore')

# Função auxiliar de distância em linha reta (Haversine)
def haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    a = sin((lat2 - lat1)/2)**2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1)/2)**2
    return 2 * asin(sqrt(a)) * 6371

# Consulta a API rodoviária com trava de segurança
def obter_distancia(lon1, lat1, lon2, lat2):
    try:
        url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
        resposta = requests.get(url, timeout=5)
        dados = resposta.json()
        
        if dados.get("code") == "Ok":
            dist_rodovia = dados["routes"][0]["distance"] / 1000.0
            # Se a API der um desvio absurdo (> 400km para cidades vizinhas), 
            # é falha no mapeamento do OpenStreetMap na zona rural.
            # Acionamos a linha reta multiplicada pela tortuosidade (1.3)
            if dist_rodovia > 400:
                return haversine(lon1, lat1, lon2, lat2) * 1.3
            return dist_rodovia
    except:
        pass
    
    # Se a API cair ou falhar a conexão, usa cálculo matemático de rodovia
    return haversine(lon1, lat1, lon2, lat2) * 1.3

print("1. Baixando contornos territoriais (para checar fronteiras)...")
url_geojson = "https://raw.githubusercontent.com/tbrugz/geodata-br/master/geojson/geojs-17-mun.json"
mapa_to = gpd.read_file(url_geojson)
mapa_to['codigo_ibge'] = mapa_to['id'].astype(int)

print("2. Baixando coordenadas EXATAS dos centros urbanos (para calcular a rota)...")
url_csv = "https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/main/csv/municipios.csv"
df_coords = pd.read_csv(url_csv)
df_coords_to = df_coords[df_coords['codigo_uf'] == 17]
df_coords_to['codigo_ibge'] = df_coords_to['codigo_ibge'].astype(int)

# Cruza o mapa geométrico com as coordenadas urbanas usando o Código IBGE
mapa_completo = mapa_to.merge(df_coords_to[['codigo_ibge', 'latitude', 'longitude', 'nome']], on='codigo_ibge')

cidades = mapa_completo['nome'].tolist()
matriz = pd.DataFrame(index=cidades, columns=cidades)
linhas_lingo = []

print(f"3. Calculando rotas rodoviárias de sede a sede para {len(cidades)} cidades...")

for i, row1 in mapa_completo.iterrows():
    cid1 = row1['nome']
    geom1 = row1.geometry
    lon1, lat1 = row1['longitude'], row1['latitude'] # Coordenada exata da prefeitura/centro
    
    geom1_buffer = geom1.buffer(0.005) # Margem de intersecção
    
    for j, row2 in mapa_completo.iterrows():
        cid2 = row2['nome']
        geom2 = row2.geometry
        lon2, lat2 = row2['longitude'], row2['latitude']
        
        if cid1 == cid2:
            matriz.loc[cid1, cid2] = "-"
            linhas_lingo.append({'Variável': f"X({cid1}; {cid2})", 'Valor (0 ou 1)': 0, 'Distância (km)': 0.000})
        else:
            # Só busca a rota se as fronteiras se tocam
            if geom1_buffer.intersects(geom2):
                dist = obter_distancia(lon1, lat1, lon2, lat2)
                matriz.loc[cid1, cid2] = round(dist, 3)
                linhas_lingo.append({'Variável': f"X({cid1}; {cid2})", 'Valor (0 ou 1)': 1, 'Distância (km)': round(dist, 3)})
                time.sleep(0.1) # Evitar bloqueio no servidor OSRM
            else:
                matriz.loc[cid1, cid2] = 9999.000
                linhas_lingo.append({'Variável': f"X({cid1}; {cid2})", 'Valor (0 ou 1)': 0, 'Distância (km)': 9999.000})

tabela_lingo = pd.DataFrame(linhas_lingo)

with pd.ExcelWriter('Distancias_Corrigidas_Sede_TO.xlsx') as writer:
    matriz.to_excel(writer, sheet_name='Tabela 1 - Matriz')
    tabela_lingo.to_excel(writer, sheet_name='Tabela 2 - LINGO', index=False)
    
print("Concluído! Distâncias corrigidas com base no centro urbano das cidades.")