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

# Unimos o mapa com as coordenadas
mapa_completo = mapa_to.merge(df_coords_to[['codigo_ibge', 'latitude', 'longitude', 'nome']], on='codigo_ibge')

# Criamos um dicionário travando cada cidade na sua coordenada geográfica real para o Grafo
posicoes = {}
for idx, row in mapa_completo.iterrows():
    posicoes[row['nome']] = (row['longitude'], row['latitude'])

print("3. Carregando as rotas da sua planilha Excel...")
# Carrega a planilha que você gerou no script anterior
df_lingo = pd.read_excel('Distancias_Corrigidas_Sede_TO.xlsx', sheet_name='Tabela 2 - LINGO')

# Filtramos apenas onde a rota existe
df_conexoes = df_lingo[df_lingo['Valor (0 ou 1)'] == 1]

G = nx.Graph()

# Monta o grafo com as distâncias
for idx, row in df_conexoes.iterrows():
    variavel = row['Variável']
    cidades = variavel.replace('X(', '').replace(')', '').split('; ')
    
    if len(cidades) == 2:
        cid1, cid2 = cidades[0], cidades[1]
        dist = row['Distância (km)']
        G.add_edge(cid1, cid2, weight=dist)

print("4. Calculando a Árvore Geradora Mínima (MST)...")
# O algoritmo encontra o menor caminho que liga todas as cidades
mst = nx.minimum_spanning_tree(G, weight='weight')

print("5. Desenhando o Grafo em cima do mapa do Estado...")
# Configura o tamanho da imagem
fig, ax = plt.subplots(figsize=(10, 16))

# Passo A: Desenha o mapa do Tocantins no fundo (em cinza clarinho)
mapa_completo.plot(ax=ax, color='#E0E0E0', edgecolor='white', linewidth=1)

# Passo B: Desenha as arestas (as linhas rodoviárias da MST) em azul escuro
nx.draw_networkx_edges(mst, posicoes, ax=ax, edge_color='#1f77b4', width=2)

# Passo C: Desenha os nós (cidades) como pontos vermelhos
nx.draw_networkx_nodes(mst, posicoes, ax=ax, node_size=15, node_color='red')

# (Opcional) Passo D: Colocar o nome de algumas cidades para referência
# Passamos o dicionário completo de posições, mas dizemos para escrever APENAS 'Palmas'
labels_destaque = {'Palmas': 'Palmas'}
nx.draw_networkx_labels(mst, posicoes, labels=labels_destaque, ax=ax, font_size=12, font_color='black', font_weight='bold')

# Configurações visuais da janela
plt.title('Rede de Otimização (MST) - Estado do Tocantins', fontsize=16, fontweight='bold')
plt.axis('off') # Esconde as réguas de coordenadas
plt.tight_layout()

print("Pronto! Abrindo a imagem...")
plt.show()