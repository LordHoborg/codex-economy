"""Persistent non-secret preferences independent of the webview origin and private mode."""
import json
import economy
DEFAULTS={"theme":"dark","mode":"free","context":"balanced","stream":True,"auto_quota":False,
          "last_chat":"","usage_open":False,"free_only":False}
def path():
    return economy.state_dir()/"ui-preferences.json"
def sanitize(value):
    result={}
    if not isinstance(value,dict):
        return result
    for field,choices in {"theme":("dark","light"),"mode":("free","smart","quality"),
                          "context":("compact","balanced","extended")}.items():
        if value.get(field) in choices:
            result[field]=value[field]
    for field in ("stream","auto_quota","usage_open","free_only"):
        if type(value.get(field)) is bool:
            result[field]=value[field]
    chat=value.get("last_chat")
    if isinstance(chat,str) and len(chat)<=100:
        result["last_chat"]=chat
    return result
def _stored_preferences():
    try:
        stored=sanitize(json.loads(path().read_text(encoding="utf-8")))
    except (OSError,ValueError):
        stored={}
    return {**DEFAULTS,**stored}

def _effective_preferences(stored):
    if stored["free_only"]:
        return {**stored,"mode":"free","auto_quota":False}
    return stored

def load():
    return _effective_preferences(_stored_preferences())

def save(value):
    result={**_stored_preferences(),**sanitize(value)}
    economy.atomic_write(path(),json.dumps(result,indent=2)+"\n")
    return _effective_preferences(result)
