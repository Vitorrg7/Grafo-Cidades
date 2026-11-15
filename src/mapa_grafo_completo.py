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

# =====================================================================
# A. FORÇAR A INJEÇÃO DE ARESTAS (Ex: Palmas <-> Paraíso do Tocantins)
# Se você quiser que uma linha específica apareça obrigatoriamente:
# =====================================================================
arestas_forçadas = [
    ('Palmas', 'Paraíso do Tocantins', 76.3),  # (Cidade 1, Cidade 2, Distância em km)
    # Adicione outras aqui se precisar, ex: ('CidadeA', 'CidadeB', 50.0)
]

for cid1, cid2, dist_forçada in arestas_forçadas:
    # Normaliza os nomes para garantir que batem com o GeoJSON
    m1 = next((n for n in posicoes.keys() if n.lower() == cid1.lower()), cid1)
    m2 = next((n for n in posicoes.keys() if n.lower() == cid2.lower()), cid2)
    
    G.add_edge(m1, m2, weight=dist_forçada)
    print(feed := f"Aresta forçada adicionada com sucesso: {m1} <-> {m2} ({dist_forçada} km)")

# =====================================================================
# B. REMOVER ARESTAS INDESEJADAS (Ex: Miracema pulando Palmas)
# =====================================================================
arestas_para_remover = [
    ('Miracema do Tocantins', 'Porto Nacional'),
    ('Miracema do Tocantins', 'Palmas'),
    ('Divinópolis do Tocantins', 'Dois Irmãos do Tocantins'),
    ('Caseara', 'Pium'),
    ('Figueirópolis', 'Talismã'),
    ('Arrais', 'Lavandeira'),
    ('Ponte Alta do Bom Jesus', 'Dianópolis'),
    ('Almas', 'Dianópolis'),
    ('Pindorama do Tocantins', 'Natividade'),
    ('Ponte Alta do Tocantins', 'Novo Acordo'),
    ('Nova Rosalândia', 'Paraíso do Tocantins'),
    ('Pau D`Arco', 'Bandeirantes do Tocantins'),
    ('Brasilândia do Tocantins', 'Bandeirantes do Tocantins'),
    ('Presidente Kennedy', 'Bandeirantes do Tocantins'),
    ('Itaporã do Tocantins', 'Bandeirantes do Tocantins'),
    ('Pequizeiro', 'Bandeirantes do Tocantins'),
    ('Araguaína', 'Santa Fé do Araguaia'),
    ('Araguaína', 'Muricilândia'),
    ('Palmeiras do Tocantins', 'Angico'),
    ('Ananás', 'Nazaré'),
    ('Ananás', 'São Bento do Tocantins'),
    ('São Bento do Tocantins', 'Sítio Novo do Tocantins'),
    ('Axixá do Tocantins', 'Praia Norte'),
    ('Araguatins', 'São Sebastião do Tocantins'),
    ('Porto Nacional', 'Miracema do Tocantins')
]

for c1, c2 in arestas_para_remover:
    if G.has_edge(c1, c2):
        G.remove_edge(c1, c2)
        print(f"Aresta direta removida: {c1} <-> {c2}")

print("4. Desenhando o Grafo Completo em camadas ordenadas...")
fig, ax = plt.subplots(figsize=(30, 45))

# CAMADA 1: Fundo do mapa oficial do Tocantins
mapa_completo.plot(ax=ax, color='#EAEAEA', edgecolor='white', linewidth=1.2)

# CAMADA 2: Desenha TODAS as linhas rodoviárias primeiro (ficam no fundo absoluto)
nx.draw_networkx_edges(G, posicoes, ax=ax, edge_color='#1f77b4', width=1.2, alpha=0.45)

# CAMADA 3: Bolinhas das cidades (nós) desenhadas DEPOIS (ficam em cima das linhas)
nx.draw_networkx_nodes(G, posicoes, ax=ax, node_size=35, node_color='red')

# CAMADA 4: Nomes de TODAS as cidades em destaque limpo
nx.draw_networkx_labels(G, posicoes, ax=ax, font_size=8, font_color='black', font_weight='bold')

# Distâncias formatadas
edge_labels = nx.get_edge_attributes(G, 'weight')
edge_labels_formatado = {k: f"{v:.1f} km" for k, v in edge_labels.items()}

# CAMADA 5: Textos das distâncias organizados
nx.draw_networkx_edge_labels(G, posicoes, edge_labels=edge_labels_formatado, ax=ax, font_size=5, font_color='darkred', rotate=False)

plt.title('Grafo Completo - Malha de Fronteiras (Com Arestas Forçadas) - Tocantins', fontsize=32, fontweight='bold', pad=20)
plt.axis('off')
plt.tight_layout()

print("Pronto! Salvando o PDF da malha completa...")
pdf_nome = 'Mapa_Grafo_Tocantins_Todas_Conexoes.pdf'
plt.savefig(pdf_nome, format='pdf', bbox_inches='tight')

print(f"Sucesso! O arquivo '{pdf_nome}' foi gerado.")
plt.show()