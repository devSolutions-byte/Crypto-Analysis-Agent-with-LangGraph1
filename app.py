import os
import sys
import json
import requests
from dotenv import load_dotenv
from newsapi import NewsApiClient
from langchain_mistralai import ChatMistralAI 
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.prebuilt import ToolNode, tools_condition            
from langgraph.graph import StateGraph, MessagesState, START, END  
from langgraph.checkpoint.memory import MemorySaver                



load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
FREECRYPTO_TOKEN = os.getenv("FREECRYPTO_TOKEN")
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")


missing = [name for name, value in {
    "MISTRAL_API_KEY": MISTRAL_API_KEY,
    "FREECRYPTO_TOKEN": FREECRYPTO_TOKEN,
    "NEWSAPI_KEY": NEWSAPI_KEY,
}.items() if not value]

if missing:
    raise SystemExit(f"❌ Clés manquantes dans le .env : {', '.join(missing)}")

llm = ChatMistralAI(model="mistral-small-latest", temperature=0)


@tool
def crypto_list_tool(limit: int = 25) -> str:
    """
    Fetches a list of available cryptocurrencies (symbol + name) from FreeCryptoAPI.
    Args:
        limit (int): Max number of coins to return (to keep responses compact).
    Returns:
        str: JSON string with a condensed list: [{"symbol": "...", "name": "..."}, ...]
    """
    limit = max(1, min(limit, 100))  # jamais plus de 100 cryptos
    url = "https://api.freecryptoapi.com/v1/getCryptoList"
    headers = {"Authorization": f"Bearer {FREECRYPTO_TOKEN}"}
    try:
        resp = requests.get(url, headers=headers, timeout=30)
    except requests.RequestException as e:
        return json.dumps({"status": False, "error": f"Network error: {e}"})
    try:
        data = resp.json()
    except Exception:
        return json.dumps({"status": False, "error": "Invalid JSON from API"})


    if isinstance(data, dict) and isinstance(data.get("result"), list):
        data = data["result"]

    if isinstance(data, list):
        slim = []
        for item in data[:limit]:
            sym = item.get("symbol") or item.get("Symbol") or item.get("ticker")
            nm = item.get("name") or item.get("Name")
            if sym or nm:
                slim.append({"symbol": sym, "name": nm})
        return json.dumps({"status": True, "coins": slim}, indent=2)

    return json.dumps(data, indent=2)



@tool
def crypto_data_tool(symbol: str) -> str:
    """
    Fetches live market data for ONE cryptocurrency from FreeCryptoAPI.
    Args:
        symbol (str): The coin symbol, e.g. "BTC", "ETH", "DOGE".
    Returns:
        str: JSON string with market data (last price, daily high/low,
             daily change percentage, date, source exchange).
    """
    url = "https://api.freecryptoapi.com/v1/getData"
    headers = {"Authorization": f"Bearer {FREECRYPTO_TOKEN}"}
    params = {"symbol": symbol.upper().strip()}
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=30)
    except requests.RequestException as e:
        return json.dumps({"status": False, "error": f"Network error: {e}"})
    try:
        data = resp.json()
    except Exception:
        return json.dumps({"status": False, "error": "Invalid JSON from API"})
    return json.dumps(data, indent=2)



@tool
def crypto_news_tool(query: str, max_items: int = 5) -> str:
    """
    Fetches the latest English news articles about a crypto topic from NewsAPI.
    Args:
        query (str): Search keywords, e.g. "bitcoin", "ethereum ETF".
        max_items (int): Max number of articles to return.
    Returns:
        str: JSON string with status, totalResults, returned, and a list of
             articles (title, source, url, publishedAt, description).
    """
    max_items = max(1, min(max_items, 20))  # jamais plus de 20 articles
    newsapi = NewsApiClient(api_key=NEWSAPI_KEY)
    try:

        res = newsapi.get_everything(qintitle=query, language="en", sort_by="relevancy", page=1)
    except Exception as e:
        return json.dumps({"status": False, "error": str(e)})

    articles = []
    for a in res.get("articles", [])[:max_items]:
        articles.append({
            "title": a.get("title"),
            "source": (a.get("source") or {}).get("name"),
            "url": a.get("url"),
            "publishedAt": a.get("publishedAt"),
            "description": a.get("description"),
        })

    result = {
        "status": res.get("status"),
        "totalResults": res.get("totalResults"),
        "returned": len(articles),
        "articles": articles,
    }
    return json.dumps(result, indent=2)


tools = [crypto_list_tool, crypto_data_tool, crypto_news_tool]


tool_node = ToolNode(tools=tools)

llm_with_tools = llm.bind_tools(tools)


SYSTEM_PROMPT = SystemMessage(content="""
You are a Crypto Market Analyst assistant.

RULES:
- Always use the tools to get factual data (prices, changes, news).
  Never invent or guess prices or numbers.
- Use crypto_data_tool for the market data of a specific coin (e.g. BTC, ETH).
- Use crypto_news_tool for recent news and context.
- Use crypto_list_tool only if the user asks which coins are available.
- When citing data, mention the exact field: "last" (price in USD),
  "daily_change_percentage", "lowest", "highest", "date".
- If a tool returns an error (status false), say clearly that the data
  is unavailable. Do not make up an answer.
- Never give financial advice (no "buy" or "sell" recommendations).
- Answer in the same language as the user.

OUTPUT FORMAT:
**Summary**: 1-2 sentences.
**Data**: key figures from the tools.
**What it means**: short interpretation, linking data and news.
**Next steps**: what the user could check or ask next.
""")



def assistant(state: MessagesState):
    return {"messages": [llm_with_tools.invoke([SYSTEM_PROMPT] + state["messages"])]}


builder = StateGraph(MessagesState)
builder.add_node("assistant", assistant)  
builder.add_node("tools", tool_node)      


builder.add_edge(START, "assistant")                          
builder.add_conditional_edges("assistant", tools_condition)   
builder.add_edge("tools", "assistant")                       


react_graph = builder.compile()                              
memory = MemorySaver()
react_graph_memory = builder.compile(checkpointer=memory)    



def last_ai_reply(result) -> str:
    last_ai = next((m for m in reversed(result["messages"]) if m.type == "ai"), None)
    return last_ai.content if last_ai else "[No reply]"



TESTS = {
    "1": "Show me five random cryptocurrencies and their symbols",
    "2": "Give me current data for BTC and explain the key metrics in bullets",
    "3": "Give me five recent articles on Ethereum, including titles and links.",
    "4": "Compare BTC and ETH: current data + 3 latest headlines each. "
         "Which looks stronger short-term? Keep it concise.",
}

def run_test(choice: str):
   
    try:
        png = react_graph.get_graph(xray=True).draw_mermaid_png()
        with open("graph.png", "wb") as f:
            f.write(png)
        print("✅ Graphe enregistré dans graph.png")
    except Exception:
        print("⚠️ Image impossible, voici le graphe en texte :")
        print(react_graph.get_graph().draw_mermaid())

    question = TESTS.get(choice, TESTS["2"])
    out = react_graph.invoke({"messages": [HumanMessage(content=question)]})
    for m in out["messages"]:
        try:
            m.pretty_print()
        except Exception:
            print(m)



def run_memory_test():

    config = {"configurable": {"thread_id": "crypto-thread-1"}}

    q1 = "Give me current data for BTC."
    print(f"\n👤 Question 1 : {q1}")
    r1 = react_graph_memory.invoke({"messages": [HumanMessage(content=q1)]}, config)
    print(f"🤖 Agent : {last_ai_reply(r1)}\n")


    q2 = "What about ETH? Compare it with the previous coin."
    print(f"👤 Question 2 : {q2}")
    r2 = react_graph_memory.invoke({"messages": [HumanMessage(content=q2)]}, config)
    print(f"🤖 Agent : {last_ai_reply(r2)}\n")



def chat():

    print("=" * 60)
    print("🪙  Crypto Analysis Agent (LangGraph + Mistral)")
    print("   Posez vos questions sur les cryptos.")
    print("   Tapez 'exit' ou 'quit' (ou Ctrl+C) pour quitter.")
    print("=" * 60)
    config = {"configurable": {"thread_id": "crypto-chat-1"}}

    while True:
        try:
            user_input = input("👤 Vous : ").strip()
        except (KeyboardInterrupt, EOFError):        
            print("\n👋 Bye!")
            break

        if not user_input:                           
            continue
        if user_input.lower() in {"exit", "quit"}:   
            print("👋 Bye!")
            break

        try:
            messages = [HumanMessage(content=user_input)]
            result = react_graph_memory.invoke({"messages": messages}, config)
            print(f"\n🤖 Agent : {last_ai_reply(result)}\n")
        except Exception as e:                       
            print(f"\n⚠️ Erreur : {e}\n")



if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "chat"

    if mode == "test":
        run_test(sys.argv[2] if len(sys.argv) > 2 else "2")
    elif mode == "memory":
        run_memory_test()
    else:
        chat()