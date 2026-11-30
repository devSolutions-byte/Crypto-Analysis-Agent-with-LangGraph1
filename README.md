# 🪙 Crypto Analysis Agent — LangGraph + Mistral

Un agent conversationnel d'analyse crypto construit avec **LangGraph** (boucle **ReAct**) et le modèle **Mistral**. Il récupère des **données de marché en direct**, les **dernières actualités** et la **liste des cryptos** via de vrais outils (jamais de valeurs inventées), le tout avec **mémoire de conversation**.

Deux façons de l'utiliser : un **chat en ligne de commande** et une **interface web avancée** qui montre en temps réel le raisonnement de l'agent (chaque appel d'outil de la boucle ReAct).

![Interface web de l'agent](docs/interface.png)

---

## ✨ Fonctionnalités

- **Agent ReAct** (LangGraph) : l'agent *réfléchit* (LLM) puis *agit* (outils) en boucle jusqu'à la réponse finale.
- **3 outils réels** branchés sur des APIs :
  | Outil | Rôle | Source |
  |-------|------|--------|
  | `crypto_data_tool` | Prix, variation 24h, haut/bas d'une crypto | FreeCryptoAPI |
  | `crypto_news_tool` | Dernières actualités sur un sujet | NewsAPI |
  | `crypto_list_tool` | Liste des cryptos disponibles | FreeCryptoAPI |
- **Mémoire de conversation** (`MemorySaver` + `thread_id`) : les questions de suivi gardent le contexte.
- **Interface web** (Flask) :
  - Streaming **SSE** → on voit chaque étape de la boucle ReAct (appel d'outil, données brutes, réponse).
  - Rendu **Markdown** des réponses, liens cliquables.
  - Widget **prix en direct**, boutons de **questions rapides**, schéma du **graphe LangGraph**.
- **Garde-fous** : réponses factuelles uniquement, pas de conseil financier, erreurs API signalées clairement.

---

## 🧠 Architecture

```
          ┌─────────────┐   outil demandé ?   ┌───────────┐
START ───▶│  assistant  │────────────────────▶│   tools   │
          │   (Mistral) │◀────────────────────│ (3 outils)│
          └─────────────┘   retour au LLM     └───────────┘
                 │ pas d'outil
                 ▼
                END
```

Le schéma réel est généré dans `graph.png` (visible dans l'interface web).

---

## 🚀 Installation

### 1. Prérequis
- Python 3.10+
- Des clés API : [Mistral](https://console.mistral.ai/), [FreeCryptoAPI](https://freecryptoapi.com/), [NewsAPI](https://newsapi.org/)

### 2. Cloner et installer
```bash
git clone https://github.com/devSolutions-byte/Crypto-Analysis-Agent-with-LangGraph1.git
cd Crypto-Analysis-Agent-with-LangGraph1

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configurer les clés
Copie `.env.example` en `.env` et renseigne tes clés :
```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```
```env
MISTRAL_API_KEY=...
FREECRYPTO_TOKEN=...
NEWSAPI_KEY=...
```
> ⚠️ Le fichier `.env` est ignoré par git — ne le committe jamais.

---

## ▶️ Utilisation

### Interface web (recommandé)
```bash
python server.py
```
Ouvre **http://127.0.0.1:5000** dans ton navigateur.

### Ligne de commande
```bash
python app.py          # chat interactif
python app.py test 2   # lance un test préréglé (1 à 4)
python app.py memory   # démontre la mémoire de conversation
```

---

## 🔌 Endpoints de l'API web

| Méthode | Route | Description |
|---------|-------|-------------|
| `GET`  | `/` | L'interface web |
| `POST` | `/api/chat/stream` | Chat en streaming (SSE) — `{message, thread_id}` |
| `POST` | `/api/chat` | Chat simple (JSON) |
| `GET`  | `/api/coin/<symbol>` | Données de marché d'une crypto |
| `GET`  | `/api/news?q=...` | Actualités |
| `GET`  | `/api/list` | Liste des cryptos |
| `GET`  | `/api/presets` | Les questions rapides |
| `GET`  | `/graph.png` | Schéma du graphe LangGraph |

---

## 📁 Structure du projet

```
.
├── app.py              # L'agent : outils, prompt, graphe ReAct (+ chat CLI)
├── server.py           # Serveur Flask : expose l'agent via HTTP + SSE
├── templates/
│   └── index.html      # Interface web avancée (dashboard)
├── test_endpoints.py   # Tests rapides des 3 APIs externes
├── requirements.txt
├── .env.example        # Modèle de configuration (sans clés)
├── docs/
│   └── interface.png   # Capture de l'interface
└── graph.png           # Schéma du graphe (généré)
```

---

## 🛠️ Stack technique

LangGraph · LangChain · Mistral AI · Flask · FreeCryptoAPI · NewsAPI · Python

---

## 🚧 Limites connues

- **Mémoire en RAM** (`MemorySaver`) : l'historique des conversations est perdu au redémarrage. En production, on utiliserait un checkpointer persistant (SQLite ou PostgreSQL).
- **Plan gratuit NewsAPI** : 100 requêtes par jour, articles avec un léger délai, usage en développement uniquement.
- **Noms des cryptos** : FreeCryptoAPI ne renvoie que les symboles. Les noms complets affichés par l'agent viennent des connaissances du modèle.
- **Pas d'évaluation automatique** de la qualité des réponses (piste d'amélioration : jeu de questions de test).

---

## ⚠️ Avertissement

Ce projet est à but **éducatif / informatif**. L'agent ne fournit **aucun conseil financier** et ne doit pas servir de base à des décisions d'investissement.