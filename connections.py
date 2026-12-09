"""Provider onboarding, discovery-only catalog and optional OS credential vault."""
import base64
import hashlib
import json
import os
import re
import secrets
import time
import urllib.parse
import urllib.request
import urllib.error

import economy
import smart
import profiles

LINKS = {
    "openrouter": ("https://openrouter.ai/keys", "https://openrouter.ai/collections/free-models"),
    "groq": ("https://console.groq.com/keys", "https://console.groq.com/docs/rate-limits"),
    "nvidia": ("https://build.nvidia.com/", "https://docs.api.nvidia.com/nim/docs/product"),
    "cloudflare": ("https://dash.cloudflare.com/", "https://developers.cloudflare.com/workers-ai/get-started/rest-api/"),
    "anthropic": ("https://console.anthropic.com/", "https://platform.claude.com/docs/"),
    "local": ("https://ollama.com/", "https://docs.ollama.com/"),
}
KEY_NAMES = {name: spec[1] for name, spec in smart.PRESETS.items() if spec[1]}
SERVICE = "Codex Economy"

def vault():
    """Only opt-in, supported operating-system keyring backends; never plaintext fallback."""
    try:
        import keyring
        backend = keyring.get_keyring()
        module = type(backend).__module__
        if module not in ("keyring.backends.Windows", "keyring.backends.macOS",
                          "keyring.backends.SecretService", "keyring.backends.kwallet"):
            return None
        return backend
    except Exception:
        return None

def valid_key(key):
    return isinstance(key, str) and 0 < len(key) <= 4000 and not any(c.isspace() or ord(c)<32 for c in key)

def load_saved_keys():
    backend = vault()
    if not backend:
        return
    for name, env in KEY_NAMES.items():
        if os.environ.get(env):
            continue
        try:
            key = backend.get_password(SERVICE, name)
            if valid_key(key):
                os.environ[env] = key
        except Exception:
            pass

def save_key(name, key, remember=False):
    if name not in KEY_NAMES or not valid_key(key):
        raise ValueError("Invalid official provider or API key.")
    if profiles.update_key(name,key,remember):
        return
    previous=os.environ.get(KEY_NAMES[name])
    if previous and previous!=key:
        raise ValueError("Add another named connection instead of overwriting the existing default key.")
    if remember:
        backend = vault()
        if backend is None:
            raise ValueError("No supported OS credential vault. Install optional keyring or use an environment variable.")
        try:
            backend.set_password(SERVICE, name, key)
        except Exception:
            raise ValueError("OS credential vault rejected the key.") from None
    if os.environ.get(KEY_NAMES[name])!=key and smart.config_path().exists():
        raw=json.loads(smart.config_path().read_text(encoding="utf-8"))
        if name in raw:
            previous_spec=raw.pop(name)
            if name=="openrouter" and previous_spec.get("access")=="discovery":
                raw[name]={"access":"discovery"}
            economy.atomic_write(smart.config_path(),json.dumps(raw,indent=2)+"\n")
    os.environ[KEY_NAMES[name]] = key

def remember_active_key(name):
    if name not in KEY_NAMES:
        raise ValueError("Choose a supported API provider.")
    identifier=profiles.active_id(name)
    key=profiles.get_key(name,KEY_NAMES[name],identifier)
    if not valid_key(key):
        raise ValueError("No current key to save. Re-enter the key once.")
    if not vault():
        raise ValueError("Supported OS credential vault unavailable.")
    save_key(name,key,True)

def forget_key(name):
    if name not in KEY_NAMES:
        raise ValueError("Unknown provider.")
    active=profiles.active_id(name)
    if active!=profiles.DEFAULT:
        profiles.remove(name,active)
        return
    backend = vault()
    if backend:
        try:
            if backend.get_password(SERVICE, name):
                backend.delete_password(SERVICE, name)
        except Exception:
            raise ValueError("Could not remove saved OS credential.") from None
    os.environ.pop(KEY_NAMES[name], None)

def credential_saved(name):
    if name not in KEY_NAMES:
        return False
    backend=vault()
    if not backend:
        return False
    identifier=profiles.active_id(name)
    try:
        stored=backend.get_password(SERVICE,name if identifier==profiles.DEFAULT else "profile:"+identifier)
        return valid_key(stored) and stored==profiles.get_key(name,KEY_NAMES[name],identifier)
    except Exception:
        return False

def directory():
    result = []
    configured = {p.name:p for p in smart.providers()}
    for name, (link, docs) in LINKS.items():
        if name in smart.INACTIVE_PROVIDERS:
            continue
        provider = configured.get(name)
        result.append({"name":name,"keys_url":link,"docs_url":docs,
                       "credential_detected":bool(profiles.get_key(name,KEY_NAMES.get(name,""))),
                       "credential_saved":credential_saved(name),
                       "configured":provider is not None, "ready":bool(provider and provider.enabled()),
                       "access":provider.access if provider else "full"})
    return {"providers":result,"vault_available":vault() is not None}

def catalog():
    """Catalog metadata only. Never call an inference endpoint or enable a provider."""
    try:
        data = economy.request_json("/models")
        auth = "anonymous"
    except ValueError:
        key = profiles.get_key("openrouter","OPENROUTER_API_KEY")
        if not key:
            raise ValueError("Catalog endpoint rejected anonymous access or is unavailable. No inference was attempted.") from None
        data = economy.request_json("/models", key=key)
        auth = "authenticated catalog"
    models = []
    for m in data.get("data", []):
        if not isinstance(m,dict) or not isinstance(m.get("id"),str):
            continue
        if not m["id"].endswith(":free") or not economy.zero_price(m):
            continue
        architecture=m.get("architecture") or {}
        if isinstance(architecture,dict) and architecture.get("modality") and not architecture["modality"].endswith("->text"):
            continue
        models.append({"id":m["id"], "name":str(m.get("name") or m["id"])[:160],
                       "context":m.get("context_length")})
    return {"models":models[:500],"authentication":auth,
            "note":"OpenRouter catalog prices do not establish direct-provider eligibility."}

def direct_catalog(name, account_id="", eligible_only=False):
    """Read the selected official provider catalog without creating an inference request."""
    if name not in ("groq","nvidia","cloudflare"):
        raise ValueError("Choose Groq, NVIDIA or Cloudflare.")
    url, env, billing = smart.PRESETS[name]
    if not profiles.get_key(name,env):
        raise ValueError("Connect the provider key first.")
    if name == "cloudflare":
        account_id = account_id or (os.environ.get("CLOUDFLARE_ACCOUNT_ID","") if profiles.active_id(name)==profiles.DEFAULT else "")
        if not isinstance(account_id,str) or not re.fullmatch(r"[a-fA-F0-9]{32}",account_id):
            raise ValueError("Enter the Cloudflare account ID.")
        url += "/" + account_id + "/ai/v1"
    p = smart.Provider(name,url,env,billing,profile=profiles.active_id(name))
    reply = smart.transport(p,"/models")
    if name=="nvidia" and eligible_only:
        return sorted(c.model for c in smart.nvidia_auto_candidates(p,reply.get("data",[])))
    models=[]
    for item in reply.get("result" if name=="cloudflare" else "data",[]):
        if not isinstance(item,dict):
            continue
        model=item.get("name" if name=="cloudflare" else "id")
        if not isinstance(model,str):
            continue
        if name=="cloudflare":
            task=item.get("task",{})
            task=task.get("name","") if isinstance(task,dict) else task
            if not isinstance(task,str) or task.lower().replace("-"," ")!="text generation":
                continue
            if not re.fullmatch(r"@(?:cf|hf)/[A-Za-z0-9_./:+-]{1,175}",model):
                continue
        elif not smart.MODEL.fullmatch(model):
            continue
        if item.get("active") is False:
            continue
        models.append(model)
    return sorted(set(models))[:500]

class OpenRouterAuthorization:
    """Official headless PKCE: browser approval, single-use code, no password handling."""
    def __init__(self):
        self.verifier=None
        self.expires=0

    def begin(self):
        self.verifier=secrets.token_urlsafe(32)
        self.expires=time.monotonic()+600
        challenge=base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest()).rstrip(b"=").decode()
        return "https://openrouter.ai/auth?"+urllib.parse.urlencode({
            "code_challenge":challenge,"code_challenge_method":"S256","key_label":"Economy Studio"})

    def exchange(self, code, remember=False):
        verifier=self.verifier
        self.verifier=None
        if not verifier or time.monotonic()>self.expires:
            raise ValueError("Start a new OpenRouter authorization.")
        if not isinstance(code,str) or not 1<=len(code)<=4096 or any(c.isspace() for c in code):
            raise ValueError("Invalid single-use authorization code.")
        req=urllib.request.Request("https://openrouter.ai/api/v1/auth/keys",
            data=json.dumps({"code":code,"code_verifier":verifier,"code_challenge_method":"S256"}).encode(),
            headers={"Content-Type":"application/json","Accept":"application/json"})
        try:
            with urllib.request.build_opener(economy.NoRedirect(),urllib.request.ProxyHandler({})).open(req,timeout=25) as response:
                raw=response.read(65537)
            if len(raw)>65536:
                raise ValueError("Oversized authorization response.")
            key=json.loads(raw).get("key")
        except (OSError,ValueError,TypeError,AttributeError):
            raise ValueError("OpenRouter authorization failed; start again. No credentials were logged.") from None
        save_key("openrouter",key,remember)
        return {"connected":True}


def refresh_openrouter_balance():
    """Official current-key metadata endpoint; no inference or additional credentials."""
    import usage
    identifier=profiles.active_id("openrouter")
    key=profiles.get_key("openrouter","OPENROUTER_API_KEY",identifier)
    if not key:
        raise ValueError("Connect an OpenRouter key first.")
    req=urllib.request.Request("https://openrouter.ai/api/v1/key",
        headers={"Authorization":"Bearer "+key,"Accept":"application/json","User-Agent":"economy-studio/0.7"})
    try:
        with urllib.request.build_opener(economy.NoRedirect(),urllib.request.ProxyHandler({})).open(req,timeout=15) as response:
            raw=response.read(262145)
        if len(raw)>262144:
            raise ValueError("Oversized metadata.")
        reply=json.loads(raw)
        data=reply.get("data",{}).get("free_model_daily_requests")
    except (OSError,ValueError,TypeError,AttributeError):
        raise ValueError("OpenRouter quota metadata is unavailable. No inference was attempted.") from None
    if not isinstance(data,dict):
        raise ValueError("This OpenRouter key did not report a free daily request balance.")
    values={field:usage.count(data.get(field)) for field in ("limit","used","remaining")}
    if any(v is None for v in values.values()):
        raise ValueError("OpenRouter returned an unsupported daily quota schema.")
    usage.save_balance("openrouter",identifier,values)
    return {"profile":identifier,**values}


def refresh_cloudflare_balance():
    """Best-effort account-level GraphQL analytics; never generate a response.

    The token needs Account Analytics: Read. Analytics can lag and are not an
    authoritative live billing meter. Do not treat missing or denied data as zero.
    """
    import datetime as dt
    import math
    import usage
    provider=next((p for p in smart.providers() if p.name=="cloudflare"),None)
    if provider is None:
        raise ValueError("Configure your Cloudflare account and token first.")
    key=profiles.get_key(provider.name,provider.key_env,provider.profile)
    if not key:
        raise ValueError("Connect the active Cloudflare token first.")
    match=re.fullmatch(r"https://api\.cloudflare\.com/client/v4/accounts/([a-fA-F0-9]{32})/ai/v1",provider.url)
    if not match:
        raise ValueError("Invalid configured Cloudflare account ID.")
    now=dt.datetime.now(dt.timezone.utc)
    day=now.date().isoformat()
    query="""query DailyWorkersAI {
      viewer { accounts(filter: {accountTag: ACCOUNT_LITERAL}) {
        aiInferenceAdaptiveGroups(limit: 1, filter: {date_geq: DAY_LITERAL, date_leq: DAY_LITERAL}) {
          sum { totalNeurons }
        }
      } }
    }""".replace("ACCOUNT_LITERAL",json.dumps(match.group(1))).replace("DAY_LITERAL",json.dumps(day))
    req=urllib.request.Request("https://api.cloudflare.com/client/v4/graphql",
      data=json.dumps({"query":query}).encode(),
      headers={"Authorization":"Bearer "+key,"Accept":"application/json","Content-Type":"application/json","User-Agent":"economy-studio/0.8"})
    try:
        with urllib.request.build_opener(economy.NoRedirect(),urllib.request.ProxyHandler({})).open(req,timeout=20) as response:
            raw=response.read(262145)
        if len(raw)>262144:
            raise ValueError("Oversized analytics response.")
        payload=json.loads(raw)
        if payload.get("errors"):
            raise ValueError("Analytics error.")
        accounts=payload["data"]["viewer"]["accounts"]
        if len(accounts)!=1:
            raise ValueError("Account not visible.")
        rows=accounts[0]["aiInferenceAdaptiveGroups"]
        if not isinstance(rows,list) or len(rows)!=1:
            raise ValueError("No account analytics observation.")
        totals=rows[0]["sum"]
        used=totals["totalNeurons"]
        if type(used) not in (int,float) or not math.isfinite(used) or not 0<=used<=1e12:
            raise ValueError("Invalid neuron count.")
    except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError):
        raise ValueError("Cloudflare analytics unavailable. Check Account Analytics: Read on this account; no inference attempted. Empty analytics are not proof of zero usage.") from None
    values={"limit":10000,"used":round(used,3),"remaining":round(max(0,10000-used),3),
            "unit":"neurons","day":day,"reset_at":(now+dt.timedelta(days=1)).replace(hour=0,minute=0,second=0,microsecond=0).isoformat(),
            "scope":"account analytics (may lag)"}
    usage.save_balance("cloudflare",provider.profile,values)
    return {"profile":provider.profile,**values}
