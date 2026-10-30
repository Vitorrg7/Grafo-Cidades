import pandas as pd
import geopandas as gpd
import networkx as nx
import matplotlib.pyplot as plt
import warnings

warnings.filterwarnings('ignore')

print("1. Carregando o mapa oficial do Tocantins...")
url_geojson = "https://raw.githubusercontent.com/tbrugz/geodata-br/master/geojson/geojs-17-mun.json"
mapa_to = gpd.read_file(url_geojson)
mapa_to['codigo_ibge'] = mapa_to['id'].astype(int)

print("2. Pegando as coordenadas exatas...")
url_csv = "https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/main/csv/municipios.csv"
df_coords = pd.read_csv(url_csv)
df_coords_to = df_coords[df_coords['codigo_uf'] == 17]
df_coords_to['codigo_ibge'] = df_coords_to['codigo_ibge'].astype(int)

mapa_completo = mapa_to.merge(df_coords_to[['codigo_ibge', 'latitude', 'longitude', 'nome']], on='codigo_ibge')

posicoes = {}
for idx, row in mapa_completo.iterrows():
    posicoes[row['nome']] = (row['longitude'], row['latitude'])

print("3. Carregando TODAS as rotas da sua planilha Excel...")
df_lingo = pd.read_excel('Distancias_Corrigidas_Sede_TO.xlsx', sheet_name='Tabela 2 - LINGO')

# Filtramos TODAS as rotas que existem (Valor == 1)
df_conexoes = df_lingo[df_lingo['Valor (0 ou 1)'] == 1]

# Criamos o Grafo Completo
G = nx.Graph()
for idx, row in df_conexoes.iterrows():
    variavel = row['Variável']
    cidades = variavel.replace('X(', '').replace(')', '').split('; ')
    if len(cidades) == 2:
        cid1, cid2 = cidades[0], cidades[1]
        dist = row['Distância (km)']
        G.add_edge(cid1, cid2, weight=dist)

# Removido o cálculo da MST. Agora vamos desenhar a variável "G" direto.

print("4. Desenhando o Grafo Completo (Aguarde a renderização)...")
fig, ax = plt.subplots(figsize=(30, 45))

# Fundo do mapa
mapa_completo.plot(ax=ax, color='#E0E0E0', edgecolor='white', linewidth=1)

# Desenha TODAS as linhas rodoviárias
# alpha=0.6 deixa a linha um pouco transparente para não virar um borrão onde há muitas cidades
nx.draw_networkx_edges(G, posicoes, ax=ax, edge_color='#1f77b4', width=1.5, alpha=0.6)

# Bolinhas das cidades (nós)
nx.draw_networkx_nodes(G, posicoes, ax=ax, node_size=30, node_color='red')

# Nomes de TODAS as cidades
nx.draw_networkx_labels(G, posicoes, ax=ax, font_size=8, font_color='black', font_weight='bold')

# Distâncias formatadas
edge_labels = nx.get_edge_attributes(G, 'weight')
edge_labels_formatado = {k: f"{v:.1f} km" for k, v in edge_labels.items()}

# Textos das distâncias em cima das linhas
nx.draw_networkx_edge_labels(G, posicoes, edge_labels=edge_labels_formatado, ax=ax, font_size=6, font_color='darkred')

plt.title('Grafo Completo - Todas as Fronteiras - Tocantins', fontsize=30, fontweight='bold')
plt.axis('off')
plt.tight_layout()

print("Pronto! Salvando imagem da malha completa...")
# Salva uma nova imagem para não sobrescrever a sua MST
# Salva em PDF vetorial para zoom infinito
plt.savefig('Mapa_Grafo_Tocantins_Todas_Conexoes.pdf', format='pdf', bbox_inches='tight')
plt.show()