# 1.1 Import des librairies
import os
import json
import requests
from dotenv import load_dotenv
from newsapi import NewsApiClient

load_dotenv()

# =====================================================
# 1. FreeCryptoAPI - getCryptoList
# =====================================================

# 1.2 Lire la clé et créer le header d'authentification
FREECRYPTO_TOKEN = os.getenv("FREECRYPTO_TOKEN")
headers = {"Authorization": f"Bearer {FREECRYPTO_TOKEN}"}

# 1.3 URL de l'endpoint
url_list = "https://api.freecryptoapi.com/v1/getCryptoList"

# 1.4 Requête GET + affichage
response = requests.get(url_list, headers=headers)
data_list = response.json()

print("===== getCryptoList =====")
print(json.dumps(data_list, indent=2)[:2000])  # 2000 premiers caractères, la liste est longue


# =====================================================
# 2. FreeCryptoAPI - getData
# =====================================================

# 2.1 Même header que précédemment (headers)
# 2.2 URL de l'endpoint
url_data = "https://api.freecryptoapi.com/v1/getData"

# 2.3 Symbole à rechercher
symbol = "BTC"

# 2.4 Requête GET avec le paramètre + affichage
response = requests.get(url_data, headers=headers, params={"symbol": symbol})
data_coin = response.json()

print("\n===== getData (BTC) =====")
print(json.dumps(data_coin, indent=2))


# =====================================================
# 3. NewsAPI - get_everything
# =====================================================

# 3.1 Import déjà fait en haut (NewsApiClient)
# 3.2 Initialiser le client avec la clé
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")
newsapi = NewsApiClient(api_key=NEWSAPI_KEY)

# 3.3 Requête d'articles sur le Bitcoin + affichage
articles = newsapi.get_everything(q="bitcoin", language="en", sort_by="relevancy", page=1)

print("\n===== NewsAPI get_everything (bitcoin) =====")
print(json.dumps(articles, indent=2)[:2000])