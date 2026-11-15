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

print("3. Carregando as rotas da sua planilha Excel...")
df_lingo = pd.read_excel('Distancias_Corrigidas_Sede_TO.xlsx', sheet_name='Tabela 2 - LINGO')
df_conexoes = df_lingo[df_lingo['Valor (0 ou 1)'] == 1]

G = nx.Graph()
for idx, row in df_conexoes.iterrows():
    variavel = row['Variável']
    cidades = variavel.replace('X(', '').replace(')', '').split('; ')
    if len(cidades) == 2:
        cid1, cid2 = cidades[0], cidades[1]
        dist = row['Distância (km)']
        G.add_edge(cid1, cid2, weight=dist)

print("4. Calculando a Árvore Geradora Mínima (MST)...")
mst = nx.minimum_spanning_tree(G, weight='weight')

print("5. Desenhando o Grafo Detalhado (Aguarde a renderização)...")
# Aumentamos o tamanho da figura enormemente para caberem todos os nomes sem sobrepor tanto
fig, ax = plt.subplots(figsize=(30, 45))

# Fundo do mapa do Tocantins
mapa_completo.plot(ax=ax, color='#E0E0E0', edgecolor='white', linewidth=1)

# Linhas das rodovias (arestas)
nx.draw_networkx_edges(mst, posicoes, ax=ax, edge_color='#1f77b4', width=2)

# Bolinhas das cidades (nós)
nx.draw_networkx_nodes(mst, posicoes, ax=ax, node_size=30, node_color='red')

# Nomes de TODAS as cidades (fonte pequena)
nx.draw_networkx_labels(mst, posicoes, ax=ax, font_size=8, font_color='black', font_weight='bold')

# Pegando os valores das distâncias e formatando para 1 casa decimal (ex: 45.2 km)
edge_labels = nx.get_edge_attributes(mst, 'weight')
edge_labels_formatado = {k: f"{v:.1f} km" for k, v in edge_labels.items()}

# Adicionando o texto da distância em cima de cada linha
nx.draw_networkx_edge_labels(mst, posicoes, edge_labels=edge_labels_formatado, ax=ax, font_size=7, font_color='darkred')

plt.title('MST Rodoviária - Tocantins (Cidades e Distâncias)', fontsize=30, fontweight='bold')
plt.axis('off')
plt.tight_layout()

print("Pronto! Salvando imagem em alta resolução...")
# Salva um PNG gigante para você poder dar zoom infinito
# Salva em PDF vetorial para zoom infinito
plt.savefig('Mapa_Grafo_Tocantins_MST.pdf', format='pdf', bbox_inches='tight')

# Mostra a imagem na tela
plt.show()