"""Named credentials; one explicitly selected profile per provider.

A key is not a quota pool. Provider-wide cooldowns remain shared across profiles.
No automatic same-provider account rotation, signup, or key harvesting.
"""
import json
import os
import re
import uuid
import economy

MEMORY={}
DEFAULT="default"

def path():
    return economy.state_dir()/"connections.json"

def read():
    if not path().exists():
        return {"profiles":{},"active":{}}
    value=json.loads(path().read_text(encoding="utf-8"))
    if not isinstance(value,dict) or not isinstance(value.get("profiles"),dict) or not isinstance(value.get("active"),dict):
        raise ValueError("Invalid local connection profile configuration.")
    return value

def write(value):
    economy.atomic_write(path(),json.dumps(value,ensure_ascii=False,indent=2)+"\n")

def active_id(name):
    return read()["active"].get(name,DEFAULT)

def get_key(name,env,identifier=None):
    if not env:
        return None
    identifier=active_id(name) if identifier is None else identifier
    if identifier==DEFAULT:
        return os.environ.get(env)
    row=read()["profiles"].get(identifier)
    if not row or row.get("provider")!=name:
        return None
    if identifier in MEMORY:
        return MEMORY[identifier]
    if row.get("remember"):
        from connections import vault, valid_key, SERVICE
        backend=vault()
        if backend:
            try:
                key=backend.get_password(SERVICE,"profile:"+identifier)
                if valid_key(key):
                    MEMORY[identifier]=key
                    return key
            except Exception:
                pass
    return None

def add(name,label,key,remember=False):
    from connections import KEY_NAMES,valid_key,vault,SERVICE
    if name not in KEY_NAMES or not valid_key(key):
        raise ValueError("Choose an API provider and enter a valid key.")
    label=label.strip() if isinstance(label,str) else ""
    if not label or len(label)>60 or any(ord(c)<32 for c in label):
        raise ValueError("Enter a connection label (1–60 characters).")
    config=read()
    if len(config["profiles"])>=100:
        raise ValueError("Connection profile limit reached.")
    for identifier,row in config["profiles"].items():
        if row["provider"]==name and get_key(name,KEY_NAMES[name],identifier)==key:
            raise ValueError("This key is already registered for this provider.")
    if get_key(name,KEY_NAMES[name],DEFAULT)==key:
        raise ValueError("This key is already the default connection.")
    identifier=uuid.uuid4().hex
    if remember:
        backend=vault()
        if not backend:
            raise ValueError("Supported OS credential vault is unavailable.")
        try:
            backend.set_password(SERVICE,"profile:"+identifier,key)
        except Exception:
            raise ValueError("OS credential vault rejected this key.") from None
    MEMORY[identifier]=key
    config["profiles"][identifier]={"provider":name,"label":label,"remember":bool(remember)}
    write(config)
    return identifier

def select(name,identifier):
    from connections import KEY_NAMES
    if name not in KEY_NAMES:
        raise ValueError("Unknown API provider.")
    config=read()
    if identifier!=DEFAULT and config["profiles"].get(identifier,{}).get("provider")!=name:
        raise ValueError("Unknown connection profile.")
    config["active"][name]=identifier
    write(config)

def update_key(name,key,remember=False):
    from connections import valid_key,vault,SERVICE,KEY_NAMES
    identifier=active_id(name)
    if identifier==DEFAULT:
        return False
    if not valid_key(key) or name not in KEY_NAMES:
        raise ValueError("Invalid API key.")
    config=read()
    row=config["profiles"].get(identifier)
    if not row or row["provider"]!=name:
        raise ValueError("Unknown connection.")
    previous=get_key(name,KEY_NAMES[name],identifier)
    if previous and previous!=key:
        raise ValueError("Add a separate named connection for a different key.")
    if not previous:
        row.pop("settings",None)
    backend=vault() if remember or row.get("remember") else None
    if remember:
        if not backend:
            raise ValueError("OS credential vault unavailable.")
        try:
            backend.set_password(SERVICE,"profile:"+identifier,key)
        except Exception:
            raise ValueError("OS credential vault rejected this key.") from None
    elif row.get("remember"):
        if not backend:
            raise ValueError("OS credential vault unavailable; cannot remove old saved key.")
        try:
            if backend.get_password(SERVICE,"profile:"+identifier):
                backend.delete_password(SERVICE,"profile:"+identifier)
        except Exception:
            raise ValueError("Could not remove old saved key.") from None
    row["remember"]=bool(remember)
    MEMORY[identifier]=key
    write(config)
    return True

def remove(name,identifier):
    from connections import vault,SERVICE
    config=read()
    row=config["profiles"].get(identifier)
    if not row or row["provider"]!=name:
        raise ValueError("Unknown connection.")
    if row.get("remember"):
        backend=vault()
        if not backend:
            raise ValueError("OS credential vault unavailable; cannot remove saved key.")
        try:
            if backend.get_password(SERVICE,"profile:"+identifier):
                backend.delete_password(SERVICE,"profile:"+identifier)
        except Exception:
            raise ValueError("Could not remove saved key.") from None
    MEMORY.pop(identifier,None)
    del config["profiles"][identifier]
    if config["active"].get(name)==identifier:
        config["active"][name]=DEFAULT
    write(config)

def directory():
    from connections import KEY_NAMES
    config=read()
    result=[]
    for name,env in KEY_NAMES.items():
        current=config["active"].get(name,DEFAULT)
        result.append({"provider":name,"id":DEFAULT,"label":"Default / environment",
                       "active":current==DEFAULT,"ready":bool(get_key(name,env,DEFAULT))})
        for identifier,row in config["profiles"].items():
            if row["provider"]==name:
                result.append({"provider":name,"id":identifier,"label":row["label"],
                               "active":current==identifier,"ready":bool(get_key(name,env,identifier))})
    return result

def settings(name):
    identifier=active_id(name)
    if identifier==DEFAULT:
        return None
    row=read()["profiles"].get(identifier,{})
    return row.get("settings") if row.get("provider")==name else None

def configure(name,spec):
    config=read()
    identifier=config["active"].get(name,DEFAULT)
    if identifier==DEFAULT:
        return False
    row=config["profiles"].get(identifier)
    if not row or row.get("provider")!=name:
        raise ValueError("Unknown connection.")
    row["settings"]=spec
    write(config)
    return True
