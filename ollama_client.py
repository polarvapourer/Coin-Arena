# @Author: Ibrahim Bashir
# @Date: 19 December 2026
# @Version: 1.0.0
# Talks to Ollama on your own computer. Nothing here leaves localhost.

import json
import urllib.error
import urllib.request

# Ollama listens on this address by default. Keep it on localhost.
OLLAMA_URL = "http://localhost:11434"


class OllamaError(Exception):
    # Raised with a friendly message when Ollama cannot answer.
    pass


def installed_models(timeout=5):
    # Return the names shown by `ollama list`, or raise OllamaError.
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=timeout) as reply:
            data = json.load(reply)
    except (urllib.error.URLError, OSError):
        raise OllamaError("Cannot reach Ollama. Start the Ollama app, then try again.")
    return sorted(item["name"] for item in data.get("models", []))


def ask_model(model, question, on_text, timeout=120):
    """Ask one question and call on_text(piece) as words arrive. Returns the full answer.

    Streaming means you see words appear instead of waiting for the end,
    which matters because models on a CPU are slow.
    """
    prompt = "Answer in one or two short sentences.\n\nQuestion: " + question
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": True,
        "think": False,  # thinking models would spend the whole length cap thinking
        "options": {"num_predict": 200},  # cap the length so a slow model cannot ramble
    }).encode("utf-8")
    request = urllib.request.Request(
        OLLAMA_URL + "/api/generate", data=body,
        headers={"Content-Type": "application/json"},
    )

    pieces = []
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            # Ollama sends one small JSON object per line while it writes.
            for line in reply:
                chunk = json.loads(line)
                piece = chunk.get("response", "")
                if piece:
                    pieces.append(piece)
                    on_text(piece)
                if chunk.get("done"):
                    break
    except urllib.error.HTTPError as problem:
        if problem.code == 404:
            raise OllamaError("Model '" + model + "' is not installed. Run: ollama pull " + model)
        raise OllamaError("Ollama returned an error (code " + str(problem.code) + ").")
    except (urllib.error.URLError, OSError):
        raise OllamaError("Ollama did not answer in time. Large models on a CPU can take a minute.")
    return "".join(pieces).strip()
