import pandas as pd
import geopandas as gpd
import networkx as nx
import matplotlib.pyplot as plt
import warnings

warnings.filterwarnings('ignore')

print("1. Carregando o mapa oficial do Tocantins (GeoPandas)...")
url_geojson = "https://raw.githubusercontent.com/tbrugz/geodata-br/master/geojson/geojs-17-mun.json"
mapa_to = gpd.read_file(url_geojson)
mapa_to['codigo_ibge'] = mapa_to['id'].astype(int)

print("2. Pegando as coordenadas exatas com Pandas...")
url_csv = "https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/main/csv/municipios.csv"
df_coords = pd.read_csv(url_csv)
df_coords_to = df_coords[df_coords['codigo_uf'] == 17]
df_coords_to['codigo_ibge'] = df_coords_to['codigo_ibge'].astype(int)

mapa_completo = mapa_to.merge(df_coords_to[['codigo_ibge', 'latitude', 'longitude', 'nome']], on='codigo_ibge')

posicoes = {}
for idx, row in mapa_completo.iterrows():
    posicoes[row['nome']] = (row['longitude'], row['latitude'])

print("3. Carregando as rotas da planilha Excel via Pandas...")
df_lingo = pd.read_excel('Distancias_Corrigidas_Sede_TO.xlsx', sheet_name='Tabela 2 - LINGO')
df_conexoes = df_lingo[df_lingo['Valor (0 ou 1)'] == 1]

# Criando o Grafo base
G = nx.Graph()

# ==========================================
# SUAS ARESTAS FIXAS / JÁ CONECTADAS
# ==========================================
arestas_fixas = [
    
    ('Palmas', 'Paraíso do Tocantins'), 
    ('Palmas', 'Porto Nacional'), 
    ('Aliança do Tocantins', 'Porto Nacional'), 
    ('Aliança do Tocantins', 'Gurupi'), 
    ('Gurupi', 'Alvorada'), 
    ('Alvorada', 'Figueirópolis'),  
    ('Paraíso do Tocantins', 'Barrolândia'),
    ('Barrolândia', 'Miranorte'),
    ('Miranorte', 'Miracema do Tocantins'), 
    ('Dois Irmãos do Tocantins', 'Miranorte'), 
    ('Miranorte', 'Guaraí'),
    ('Guaraí', 'Colinas do Tocantins'),
    ('Dois Irmãos do Tocantins', 'Colméia'), 
    ('Araguaína', 'Colinas do Tocantins'),

]

# Adiciona as arestas válidas da planilha LINGO
for idx, row in df_conexoes.iterrows():
    variavel = row['Variável']
    cidades = variavel.replace('X(', '').replace(')', '').split('; ')
    if len(cidades) == 2:
        cid1, cid2 = cidades[0], cidades[1]
        dist = row['Distância (km)']
        
        if (cid1, cid2) in arestas_fixas or (cid2, cid1) in arestas_fixas:
            G.add_edge(cid1, cid2, weight=0.0, fixa=True)
        else:
            G.add_edge(cid1, cid2, weight=dist, fixa=False)

# GARANTIA EXTRA: Injeta à força qualquer aresta fixa caso não estivesse ativa na planilha
for cid1, cid2 in arestas_fixas:
    if not G.has_edge(cid1, cid2):
        G.add_edge(cid1, cid2, weight=0.0, fixa=True)

print("4. Calculando a Árvore Geradora Mínima (MST) com as arestas fixas...")
mst = nx.minimum_spanning_tree(G, weight='weight')

print("5. Desenhando o mapa oficial com Geopandas e NetworkX...")
fig, ax = plt.subplots(figsize=(30, 45))

# Fundo do mapa oficial do Tocantins (usando Geopandas)
mapa_completo.plot(ax=ax, color='#E0E0E0', edgecolor='white', linewidth=1)

# Separamos as arestas normais e as fixas
arestas_normais = [(u, v) for u, v, d in mst.edges(data=True) if not d.get('fixa', False)]
arestas_forçadas = [(u, v) for u, v, d in mst.edges(data=True) if d.get('fixa', False)]

# Desenha as arestas normais em azul
nx.draw_networkx_edges(mst, posicoes, edgelist=arestas_normais, ax=ax, edge_color='#1f77b4', width=2.5)

# Desenha as arestas fixas/obrigatórias em verde tracejado grosso
nx.draw_networkx_edges(mst, posicoes, edgelist=arestas_forçadas, ax=ax, edge_color='#2ca02c', width=4.5, style='dashed')

# Nós (cidades)
nx.draw_networkx_nodes(mst, posicoes, ax=ax, node_size=30, node_color='red')

# Nomes das cidades
nx.draw_networkx_labels(mst, posicoes, ax=ax, font_size=8, font_color='black', font_weight='bold')

# Distâncias nas arestas
edge_labels = { (u, v): f"{d['weight']:.1f} km" if d['weight'] > 0 else "Fixa (0 km)" for u, v, d in mst.edges(data=True) }
nx.draw_networkx_edge_labels(mst, posicoes, edge_labels=edge_labels, ax=ax, font_size=6, font_color='darkred')

plt.title('MST com Arestas Fixas de Fibra - Tocantins', fontsize=30, fontweight='bold')
plt.axis('off')
plt.tight_layout()

print("6. Salvando o mapa em PDF vetorial...")
pdf_nome = 'Mapa_MST_Arestas_Fixas_Tocantins.pdf'
plt.savefig(pdf_nome, format='pdf', bbox_inches='tight')

print(f"Sucesso absoluto! O arquivo '{pdf_nome}' foi gerado na sua pasta.")

print("Gerando código LaTeX da Tabela da Região Norte conforme o mapa PDF...")

# Coordenada de corte exata abaixo do eixo Colinas do Tocantins / Arapoema / Campos Lindos
lat_corte_norte = -8.45

linhas_norte = []
total_km_norte = 0.0
qtd_novos_norte = 0
qtd_fixos_norte = 0

arestas_norte_mapa = []
for u, v, d in mst.edges(data=True):
    y_u = posicoes[u][1]
    y_v = posicoes[v][1]
    # Inclui a aresta se ambos os municípios pertencem ao bloco Norte do mapa
    if y_u >= lat_corte_norte and y_v >= lat_corte_norte:
        arestas_norte_mapa.append((u, v, d))

# Ordena do extremo Norte (maior latitude) para o Sul, facilitando a leitura visual junto ao mapa
arestas_norte_mapa.sort(key=lambda x: max(posicoes[x[0]][1], posicoes[x[1]][1]), reverse=True)

for u, v, d in arestas_norte_mapa:
    # Garante que a cidade mais ao norte apareça primeiro na leitura
    if posicoes[u][1] < posicoes[v][1]:
        u, v = v, u
        
    dist_km = d['weight']
    if d.get('fixa', False):
        status = "1 (Fixa)"
        qtd_fixos_norte += 1
    else:
        status = "1"
        total_km_norte += dist_km
        qtd_novos_norte += 1
        
    linhas_norte.append(f"X({u}; {v}) & {status} & {dist_km:.2f} \\\\")
    linhas_norte.append("\\hline")

with open("tabela_regiao_norte_latex.txt", "w", encoding="utf-8") as f:
    f.write("\\begin{table}[htbp]\n")
    f.write("    \\centering\n")
    f.write("    \\caption{Resultados da Árvore Geradora Mínima para a Região Norte do Tocantins (Fonte: Dados da pesquisa).}\n")
    f.write("    \\label{tab:resultados_norte}\n")
    f.write("    \\scriptsize\n")
    f.write("    \\begin{tabular}{lcc}\n")
    f.write("        \\hline\n")
    f.write("        \\textbf{Variável} & \\textbf{Valor (0 ou 1)} & \\textbf{Distância (km)} \\\\\n")
    f.write("        \\hline\n")
    for linha in linhas_norte:
        f.write("        " + linha + "\n")
    f.write(f"        \\multicolumn{{2}}{{l}}{{\\textbf{{Comprimento total -- Região Norte ({qtd_novos_norte} novos enlaces):}}}} & \\textbf{{{total_km_norte:.2f}}} \\\\\n")
    f.write("        \\hline\n")
    f.write("    \\end{tabular}\n")
    f.write("\\end{table}\n")

print(f"Tabela gerada com sucesso! ({qtd_fixos_norte} enlace fixo + {qtd_novos_norte} novos enlaces = {total_km_norte:.2f} km)")

print("\n--- COMPARATIVO DE OTIMIZAÇÃO: REGIÃO NORTE ---")

lat_corte_norte = -8.45

# 1. Soma todas as conexões possíveis da malha de fronteiras (Grafo Base G) na Região Norte
km_malha_completa_norte = 0.0
qtd_arestas_base_norte = 0

for u, v, d in G.edges(data=True):
    if posicoes[u][1] >= lat_corte_norte and posicoes[v][1] >= lat_corte_norte:
        qtd_arestas_base_norte += 1
        if not d.get('fixa', False):
            km_malha_completa_norte += d['weight']

# 2. Soma apenas as conexões escolhidas pela Árvore Geradora Mínima (MST) na Região Norte
km_agm_norte = 0.0
qtd_arestas_agm_norte = 0

for u, v, d in mst.edges(data=True):
    if posicoes[u][1] >= lat_corte_norte and posicoes[v][1] >= lat_corte_norte:
        qtd_arestas_agm_norte += 1
        if not d.get('fixa', False):
            km_agm_norte += d['weight']

# 3. Calcula a economia (redução de extensão e enlaces redundantes eliminados)
km_economizados_norte = km_malha_completa_norte - km_agm_norte
percentual_economia = (km_economizados_norte / km_malha_completa_norte) * 100
arestas_eliminadas = qtd_arestas_base_norte - qtd_arestas_agm_norte

print(f"Malha Completa (Grafo G - {qtd_arestas_base_norte} enlaces): {km_malha_completa_norte:.2f} km")
print(f"Solução Otimizada (AGM - {qtd_arestas_agm_norte} enlaces): {km_agm_norte:.2f} km")
print(f"Redução / Economia Líquida: {km_economizados_norte:.2f} km ({percentual_economia:.2f}% de redução)")
print(f"Enlaces redundantes (ciclos) eliminados: {arestas_eliminadas}")
plt.show()