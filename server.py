
import os
import sys
import json
import uuid
import traceback
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from flask import Flask, request, jsonify, Response, render_template, send_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
from langchain_core.messages import HumanMessage
from app import (
    react_graph_memory,
    last_ai_reply,
    crypto_data_tool,
    crypto_news_tool,
    crypto_list_tool,
    TESTS,
)

app = Flask(__name__)
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/presets")
def presets():
    return jsonify(TESTS)

@app.route("/api/chat/stream", methods=["POST"])
def chat_stream():
    body = request.get_json(force=True) or {}
    message = (body.get("message") or "").strip()
    thread_id = body.get("thread_id") or f"web-{uuid.uuid4().hex[:8]}"

    def sse(event: dict) -> str:
        return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    def generate():
        if not message:
            yield sse({"type": "error", "content": "Message vide."})
            return

        config = {"configurable": {"thread_id": thread_id}}
        yield sse({"type": "status", "text": "L'agent réfléchit…"})

        final_text = None
        try:
            # stream_mode="updates" : on reçoit un dict {nom_du_noeud: {...}}
            # à chaque fois qu'un noeud (assistant / tools) finit son travail.
            for update in react_graph_memory.stream(
                {"messages": [HumanMessage(content=message)]},
                config,
                stream_mode="updates",
            ):
                for node_name, node_out in update.items():
                    msgs = node_out.get("messages", []) if isinstance(node_out, dict) else []

                    if node_name == "assistant":
                        for m in msgs:
                            tool_calls = getattr(m, "tool_calls", None) or []
                            if tool_calls:
                                # Le LLM a décidé d'appeler un/des outil(s)
                                for tc in tool_calls:
                                    yield sse({
                                        "type": "tool_call",
                                        "name": tc.get("name"),
                                        "args": tc.get("args", {}),
                                    })
                            elif getattr(m, "content", None):
                                # Message assistant sans appel d'outil = réponse finale
                                final_text = m.content

                    elif node_name == "tools":
                        for m in msgs:
                            content = getattr(m, "content", "")
                            if isinstance(content, str) and len(content) > 1200:
                                content = content[:1200] + "\n… (tronqué)"
                            yield sse({
                                "type": "tool_result",
                                "name": getattr(m, "name", "tool"),
                                "content": content,
                            })

            if final_text is None:
                final_text = "[Aucune réponse générée]"

            yield sse({"type": "final", "content": final_text, "thread_id": thread_id})

        except Exception as e:  # erreur renvoyée proprement au front
            traceback.print_exc()
            yield sse({"type": "error", "content": f"{type(e).__name__}: {e}"})

    return Response(generate(), mimetype="text/event-stream")

@app.route("/api/chat", methods=["POST"])
def chat():
    body = request.get_json(force=True) or {}
    message = (body.get("message") or "").strip()
    thread_id = body.get("thread_id") or f"web-{uuid.uuid4().hex[:8]}"
    if not message:
        return jsonify({"error": "Message vide."}), 400
    try:
        config = {"configurable": {"thread_id": thread_id}}
        result = react_graph_memory.invoke(
            {"messages": [HumanMessage(content=message)]}, config
        )
        return jsonify({"reply": last_ai_reply(result), "thread_id": thread_id})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"{type(e).__name__}: {e}"}), 500

@app.route("/api/coin/<symbol>")
def coin(symbol):
    try:
        raw = crypto_data_tool.invoke({"symbol": symbol})
        return jsonify({"ok": True, "data": json.loads(raw)})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/news")
def news():
    query = request.args.get("q", "bitcoin")
    try:
        raw = crypto_news_tool.invoke({"query": query, "max_items": 5})
        return jsonify({"ok": True, "data": json.loads(raw)})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/list")
def coin_list():
    try:
        raw = crypto_list_tool.invoke({"limit": 30})
        return jsonify({"ok": True, "data": json.loads(raw)})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/graph.png")
def graph_png():
    path = os.path.join(BASE_DIR, "graph.png")
    if os.path.exists(path):
        return send_file(path, mimetype="image/png")
    return "", 404


if __name__ == "__main__":
    print("=" * 60)
    print("  Crypto Agent Web UI")
    print("  Ouvre  ->  http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
