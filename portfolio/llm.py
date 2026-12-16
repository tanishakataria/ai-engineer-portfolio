"""Optional provider adapters; offline mode is deterministic, not an LLM."""
import json, os, time
import urllib.request, urllib.error

class ProviderError(RuntimeError):
    pass

def generate(prompt: str) -> str | None:
    provider = os.getenv("LLM_PROVIDER", "offline").lower()
    if provider == "offline":
        return None
    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {key}"}
        payload = {"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"), "messages": [{"role":"user","content":prompt}], "temperature":0.2}
        extract = lambda j: j["choices"][0]["message"]["content"]
    elif provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": key or ""}
        payload = {"contents":[{"parts":[{"text":prompt}]}]}
        extract = lambda j: j["candidates"][0]["content"]["parts"][0]["text"]
    else:
        raise ProviderError("Unsupported LLM provider.")
    if not key:
        raise ProviderError("Configure the selected provider's API key.")
    request = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type":"application/json", **headers})
    for i in range(3):
        try:
            with urllib.request.urlopen(request, timeout=18) as response:
                return str(extract(json.load(response)))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == 2:
                raise ProviderError(f"LLM provider returned HTTP {e.code}.") from None
        except (urllib.error.URLError, TimeoutError):
            if i == 2:
                raise ProviderError("LLM provider connection failed.") from None
        except (KeyError, ValueError, IndexError):
            raise ProviderError("Unexpected provider response.") from None
        time.sleep(0.5 * (2 ** i))
    raise ProviderError("Provider unavailable.")
