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
        try: ns = [n.attrib for n in ET.fromstring(t[t.index("<?xml"):]).iter("node")]
        except Exception: time.sleep(2); continue
        # El telefono virtual se ahoga al arrancar y Android pregunta si esperar: no es la app.
        w = next((n for n in ns if n.get("text") == "Wait"), None)
        if w is None: return ns
        toca(w); time.sleep(8)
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
def quieto(rx, clase=None, espera=12):
    a = None
    for _ in range(6):
        b = busca(rx, clase, espera)
        if b is None: return None
        if a and a["bounds"] == b["bounds"]: return b
        a = b; time.sleep(0.7)
    return a
def campos(): return [n for n in nodos() if n["class"].endswith("EditText")]
def escribe(n, t): toca(n); adb("shell", "input", "text", t); time.sleep(1)
def frente():
    m = re.search(r"(?:topResumedActivity|mResumedActivity)[=:].*? u0 (\S+)", adb("shell", "dumpsys", "activity", "activities")); return m.group(1) if m else "?"
def abre(): adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1"); time.sleep(12)
def dentro(): return frente().startswith(PKG + "/")
try:
    adb("shell", "settings", "put", "global", "hide_error_dialogs", "1"); time.sleep(60)
    adb("logcat", "-c"); abre(); busca(r"Reg[ií]strate", espera=60)
    mira(dentro(), "al abrirla, la app se queda al frente", frente()); foto("1-abre")
    reg = busca(r"Reg[ií]strate"); mira(reg is not None, "se ve la pantalla de entrar", textos()[:300])
    toca(reg); c = campos(); mira(len(c) >= 2, "hay campos de correo y contrasena", str(len(c)))
    sello = secrets.token_hex(4)
    escribe(c[0], f"prueba.tel.{sello}@xeven.tech"); escribe(campos()[1], "Aa1" + secrets.token_hex(8)); foto("2-registro")
    adb("shell", "input", "keyevent", "66")
    ag = busca(r"Agregar gasto", espera=30); mira(ag is not None, "se registro y entro", textos()[:300]); foto("3-dentro")
    def proceso(): return adb("shell", "pidof", PKG).strip()
    cosas = [("Harina", "150.50", "tecla"), ("Azucar", "20.25", "atras"), ("Sal", "9.75", "tecla"), ("Leche", "30", "desliza")]
    for i, (que, cuanto, como) in enumerate(cosas):
        antes = proceso()
        toca(quieto(r"^\+ Agregar gasto")); c = campos(); escribe(c[0], que)
        monto = next((n for n in campos() if re.search(r"0\.00", dice(n))), None) or campos()[1]
        escribe(monto, cuanto); foto(f"4-formulario-{i}")
        if como == "tecla": adb("shell", "input", "keyevent", "66")
        else:
            if como == "atras": adb("shell", "input", "keyevent", "4")
            else: adb("shell", "input", "swipe", "540", "1150", "540", "450", "400")
            time.sleep(2); g = quieto(r"^Agregar gasto$", "Button", 6); foto(f"4b-antes-de-tocar-{i}")
            print("   teclado abierto:", "mInputShown=true" in adb("shell", "dumpsys", "input_method"), "| boton en", g and g["bounds"], flush=True)
            toca(g)
        time.sleep(5)
        # La foto y el proceso ANTES de leer la pantalla: leerla es cosa de la prueba, no de una persona.
        foto(f"5-guardado-{i}"); vivo = proceso() == antes and dentro()
        mira(vivo, f"guardar «{que}» con {como}: la app sigue abierta", f"{antes}->{proceso()} {frente()}")
        if not vivo: abre()
        t = textos(); mira(que in t and "+ Agregar gasto" in t, f"  y «{que}» quedo en la lista", t[:400])
        mira(proceso() != "" , "  y sigue viva despues de leer la pantalla")
        if not dentro(): abre()
    adb("shell", "am", "force-stop", PKG); time.sleep(2); abre(); busca(r"Harina", espera=20); t = textos()
    mira("Harina" in t, "al cerrarla y volver a abrir sigue dentro, con su gasto", t[:300]); foto("6-vuelve")
    b = busca(r"^Borrar$"); cuantos = textos().count("Borrar"); toca(b); foto("7-pregunta"); ok = busca(r"^(OK|Aceptar)$", "Button", 8)
    mira(ok is not None, "antes de borrar pregunta", textos()[:300]); ok and toca(ok); time.sleep(5)
    t = textos(); mira("Leche" not in t and "Harina" in t, "borro ese y solo ese", t[:300]); foto("8-borrado")
    pf = busca(r"^Perfil$"); toca(pf); mira(re.search(sello, textos()) is not None, "en Perfil se ve su correo", textos()[:300]); foto("9-perfil")
    mira(dentro(), "nunca salio al navegador", frente())
    v = [l for l in adb("logcat", "-d").splitlines() if "START u0" in l and "action.VIEW" in l]; mira(not v, "ninguna direccion se abrio fuera", " ".join(v)[:200])
except Exception as e:
    foto("x-se-atoro"); mira(False, "se atoro", f"{type(e).__name__}: {e} | {textos()[:400]}")
open("salida/cierres.log", "w").write(adb("logcat", "-b", "crash", "-d")[-60000:])
print("--- cierres:", *[l[:220] for l in adb("logcat", "-b", "crash", "-d").splitlines()][:45], sep="\n")
print("motor web:", re.findall(r"Current WebView package.*", adb("shell", "dumpsys", "webviewupdate"))[:1])
open("salida/registro.log", "w").write("\n".join(l for l in adb("logcat", "-d").splitlines() if re.search("Capacitor|chromium", l))[:200000])
print("RESULTADO:", "todo bien" if not fallos else f"{fallos} fallas", flush=True)
sys.exit(1 if fallos else 0)
