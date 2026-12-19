"""Zabalí hotové buildy do zipů pro kamarády: Release/Fuanoh_Windows.zip, Fuanoh_Linux.zip, Fuanoh_macOS.zip.

Zip se vytváří jako „unixový“, aby si spustitelné soubory na Linuxu a macOS zachovaly právo ke spuštění
(běžný zip z Windows ho ztratí a hra pak nejde spustit).
Použití:  python Tools/package_builds.py
"""
import os, sys, time, zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "Release")
SKIP_DIRS = ("_BurstDebugInformation_DoNotShip", "_BackUpThisFolder_ButDontShipItWithYourGame")
SKIP_FILES = ("UnityCrashHandler64.exe",)   # v0.27.0 (O3): hlášení pádů Unity hra nepotřebuje (dstorage.dll ano – bez ní se nespustí)

HOWTO = {
    "Windows": """FUANOH – Windows
================
1. Rozbal celý zip (ne jen spustit ze zipu).
2. Spusť Fuanoh.exe. Když Windows ukáže „Systém Windows ochránil počítač“, klikni na „Další informace“ → „Přesto spustit“.
3. Při hostování povol hru ve firewallu (Windows se zeptá sám).
""",
    "Linux": """FUANOH – Linux
==============
1. Rozbal celý zip.
2. Spusť ./Fuanoh.x86_64 (pokud nejde: chmod +x Fuanoh.x86_64).
   Potřebuje 64bit Linux s grafikou podporující Vulkan nebo OpenGL 3.2+.
""",
    "macOS": """FUANOH – macOS (Intel i Apple Silicon)
=====================================
Hra není podepsaná u Applu, proto ji macOS napoprvé zablokuje. Jednorázově:
1. Rozbal zip (dvojklik) a přesuň Fuanoh.app třeba do složky Aplikace.
2. Otevři Terminál a napiš (cestu k Fuanoh.app můžeš do Terminálu přetáhnout myší):
       xattr -cr /Applications/Fuanoh.app
       codesign --force --deep -s - /Applications/Fuanoh.app
3. Pak Fuanoh.app normálně spusť dvojklikem.
   (Kdyby se objevilo „nelze ověřit vývojáře“: Nastavení systému → Soukromí a zabezpečení → „Přesto otevřít“.)
4. Při hostování povol příchozí připojení, až se macOS zeptá.
""",
}

COMMON = """
HRA PO SÍTI
-----------
Hrát spolu můžou Windows, Linux i macOS – všichni musí mít STEJNOU verzi hry.
- Jeden hráč zvolí „Založit lokální server a hrát“. Hra mu ukáže svoje IP adresy.
- Ostatní zadají jeho IP a port 7777 a dají „Připojit se k serveru“.
- Ve stejné síti (Wi-Fi doma / ve škole) stačí místní IP (192.168.x.x nebo 10.x.x.x).
- Přes internet: nejjednodušší je, když si všichni nainstalují Tailscale (nebo ZeroTier / Radmin VPN)
  a připojí se do stejné sítě – pak se zadává IP z Tailscale (100.x.x.x). Jinak musí hostitel
  přesměrovat port 7777 (TCP) na routeru.
Postavy se ukládají u každého hráče na jeho počítači.
"""


def add_tree(z, src, arc_root, exec_names):
    for dp, dn, fn in os.walk(src):
        dn[:] = [d for d in dn if not d.endswith(SKIP_DIRS)]
        for f in fn:
            if f in SKIP_FILES:
                continue
            p = os.path.join(dp, f)
            arc = arc_root + "/" + os.path.relpath(p, src).replace(os.sep, "/")
            zi = zipfile.ZipInfo(arc, time.localtime(os.path.getmtime(p))[:6])
            zi.create_system = 3  # unix
            ex = f in exec_names or "/Contents/MacOS/" in arc
            zi.external_attr = ((0o100755 if ex else 0o100644) & 0xFFFF) << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            with open(p, "rb") as fh:
                z.writestr(zi, fh.read(), compresslevel=9)


def text(z, name, s):
    zi = zipfile.ZipInfo(name, time.localtime()[:6])
    zi.create_system = 3
    zi.external_attr = (0o100644 & 0xFFFF) << 16
    zi.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(zi, s.replace("\n", "\r\n") if "Windows" in name else s)


def main():
    """Zdroj buildů: M2_BUILDS (složka se složkami Build, Build_Linux, Build_Mac), jinak kořen projektu.
    Po zabalení se složky s buildy smažou a v Release zůstanou jen zipy (žádné zastaralé rozbalené buildy)."""
    import shutil
    src_root = os.environ.get("M2_BUILDS") or ROOT
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        ("Windows", "Build", "Fuanoh.exe"),
        ("Linux", "Build_Linux", "Fuanoh.x86_64"),
        ("macOS", "Build_Mac", "Fuanoh.app"),
    ]
    for plat, folder, main_file in jobs:
        src = os.path.join(src_root, folder)
        if not os.path.exists(os.path.join(src, main_file)):
            print("přeskakuji", plat, "– chybí", os.path.join(folder, main_file))
            continue
        dst = os.path.join(OUT, "Fuanoh_" + plat + ".zip")
        with zipfile.ZipFile(dst, "w") as z:
            add_tree(z, src, "Fuanoh", {"Fuanoh.x86_64", "Fuanoh"})
            text(z, "Fuanoh/JAK_HRAT_" + plat + ".txt", HOWTO[plat] + COMMON)
        print("%-8s %6.1f MB  %s" % (plat, os.path.getsize(dst) / 1e6, dst))
        shutil.rmtree(src, ignore_errors=True)
    # staré buildy v kořeni projektu a vše kromě zipů v Release pryč
    for folder in ("Build", "Build_Linux", "Build_Mac"):
        shutil.rmtree(os.path.join(ROOT, folder), ignore_errors=True)
    for name in os.listdir(OUT):
        p = os.path.join(OUT, name)
        if not name.endswith(".zip"):
            shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)


if __name__ == "__main__":
    sys.exit(main())
