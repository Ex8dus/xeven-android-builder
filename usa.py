# Usa la app instalada como una persona: se registra, guarda un gasto, la cierra, vuelve y lo borra.
# La cuenta se inventa aqui mismo y su clave no se imprime.
import os, re, secrets, subprocess, sys, time
import xml.etree.ElementTree as ET
PKG = sys.argv[1]
os.makedirs("salida", exist_ok=True)
fallos = 0
def adb(*a, b=False):
    r = subprocess.run(["adb", *a], capture_output=True, timeout=90)
    return r.stdout if b else r.stdout.decode("utf8", "replace")
def foto(n): open(f"salida/{n}.png", "wb").write(adb("exec-out", "screencap", "-p", b=True))
def mira(ok, que, d=""):
    global fallos
    if not ok: fallos += 1
    print(("BIEN  " if ok else "FALLA ") + que + (f" | {d}" if d and not ok else ""), flush=True)
def nodos():
    for _ in range(4):
        adb("shell", "uiautomator", "dump", "/sdcard/v.xml")
        t = adb("shell", "cat", "/sdcard/v.xml")
        try: return [n.attrib for n in ET.fromstring(t[t.index("<?xml"):]).iter("node")]
        except Exception: time.sleep(2)
    return []
def dice(n): return " ".join(filter(None, [n.get("text", ""), n.get("content-desc", ""), n.get("hint", "")]))
def textos(): return " / ".join(dict.fromkeys(dice(n) for n in nodos() if dice(n)))
def toca(n):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", n["bounds"]))
    adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2)); time.sleep(1.5)
def busca(rx, clase=None, espera=20):
    fin = time.time() + espera
    while True:
        for n in nodos():
            if re.search(rx, dice(n), re.I) and (clase is None or n["class"].endswith(clase)): return n
        if time.time() > fin: return None
        time.sleep(1)
def campos(): return [n for n in nodos() if n["class"].endswith("EditText")]
def escribe(n, t): toca(n); adb("shell", "input", "text", t); time.sleep(1)
def frente():
    m = re.search(r"topResumedActivity=.*? u0 (\S+)", adb("shell", "dumpsys", "activity", "activities")); return m.group(1) if m else "?"
def abre(): adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(12)
def dentro(): return frente().startswith(PKG + "/")
try:
    adb("logcat", "-c"); abre()
    mira(dentro(), "al abrirla, la app se queda al frente", frente()); foto("1-abre")
    reg = busca(r"Reg[ií]strate"); mira(reg is not None, "se ve la pantalla de entrar", textos()[:300])
    toca(reg); c = campos(); mira(len(c) >= 2, "hay campos de correo y contrasena", str(len(c)))
    sello = secrets.token_hex(4)
    escribe(c[0], f"prueba.tel.{sello}@xeven.tech"); escribe(campos()[1], "Aa1" + secrets.token_hex(8)); foto("2-registro")
    adb("shell", "input", "keyevent", "66")
    ag = busca(r"Agregar gasto", espera=30); mira(ag is not None, "se registro y entro", textos()[:300]); foto("3-dentro")
    toca(ag); c = campos(); escribe(c[0], "Harina")
    monto = next((n for n in campos() if re.search(r"0\.00", dice(n))), None) or campos()[1]
    escribe(monto, "150.50"); foto("4-formulario"); adb("shell", "input", "keyevent", "66"); time.sleep(6)
    t = textos(); mira("Harina" in t and re.search(r"150[.,]50", t) is not None, "guardo el gasto y se ve", t[:300]); foto("5-guardado")
    adb("shell", "am", "force-stop", PKG); time.sleep(2); abre(); busca(r"Harina", espera=20); t = textos()
    mira("Harina" in t, "al cerrarla y volver a abrir sigue dentro, con su gasto", t[:300]); foto("6-vuelve")
    b = busca(r"^Borrar$"); toca(b); foto("7-pregunta"); ok = busca(r"^(OK|Aceptar)$", "Button", 8)
    mira(ok is not None, "antes de borrar pregunta", textos()[:300]); ok and toca(ok); time.sleep(5)
    t = textos(); mira("Harina" not in t and re.search(r"no has registrado", t) is not None, "lo borro", t[:300]); foto("8-borrado")
    pf = busca(r"^Perfil$"); toca(pf); mira(re.search(sello, textos()) is not None, "en Perfil se ve su correo", textos()[:300]); foto("9-perfil")
    mira(dentro(), "nunca salio al navegador", frente())
    v = [l for l in adb("logcat", "-d").splitlines() if "START u0" in l and "action.VIEW" in l]; mira(not v, "ninguna direccion se abrio fuera", " ".join(v)[:200])
except Exception as e:
    foto("x-se-atoro"); mira(False, "se atoro", f"{type(e).__name__}: {e} | {textos()[:400]}")
open("salida/registro.log", "w").write("\n".join(l for l in adb("logcat", "-d").splitlines() if re.search("Capacitor|chromium", l))[:200000])
print("RESULTADO:", "todo bien" if not fallos else f"{fallos} fallas", flush=True)
sys.exit(1 if fallos else 0)
