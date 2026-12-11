import os
import re
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

# O link da sua lista sera colocado na configuracao do servidor (nao precisa mexer aqui)
M3U_URL = os.environ.get("M3U_URL", "")
CACHE = {}

def carregar_lista():
    if "dados" in CACHE:
        return CACHE["dados"]
    if not M3U_URL:
        return {}
    
    resp = requests.get(M3U_URL, timeout=30)
    resp.encoding = 'utf-8'
    linhas = resp.text.splitlines()
    
    grupos = {}
    grupo_atual = "Geral"
    nome_atual = "Sem Nome"
    logo_atual = ""
    
    for linha in linhas:
        linha = linha.strip()
        if linha.startswith("#EXTINF"):
            g = re.search(r'group-title="([^"]*)"', linha)
            grupo_atual = g.group(1) if g and g.group(1) else "Outros"
            
            l = re.search(r'tvg-logo="([^"]*)"', linha)
            logo_atual = l.group(1) if l else ""
            
            partes = linha.split(",")
            nome_atual = partes[-1].strip() if len(partes) > 1 else "Canal"
            
        elif linha.startswith("http"):
            if grupo_atual not in grupos:
                grupos[grupo_atual] = []
            grupos[grupo_atual].append({
                "title": nome_atual,
                "image": logo_atual,
                "action": f"video:{linha}"
            })
            
    CACHE["dados"] = grupos
    return grupos

@app.route("/msx/start.json")
def start():
    base_url = request.host_url.rstrip("/")
    return jsonify({
        "name": "Meu Portal TV",
        "version": "1.0.0",
        "parameter": f"menu:{base_url}/msx/menu.json"
    })

@app.route("/msx/menu.json")
def menu():
    grupos = carregar_lista()
    base_url = request.host_url.rstrip("/")
    itens_menu = []
    
    for nome_grupo in sorted(grupos.keys()):
        itens_menu.append({
            "label": nome_grupo,
            "data": f"{base_url}/msx/grupo?nome={requests.utils.quote(nome_grupo)}"
        })
        
    return jsonify({
        "headline": "Categorias",
        "menu": itens_menu
    })

@app.route("/msx/grupo")
def grupo():
    nome = request.args.get("nome", "")
    grupos = carregar_lista()
    itens = grupos.get(nome, [])
    return jsonify({
        "type": "list",
        "headline": nome,
        "template": {
            "type": "separate",
            "layout": "0,0,2,4",
            "imageFiller": "cover"
        },
        "items": itens
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
