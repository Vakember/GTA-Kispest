# Fejlesztői átadás

## Átadott állapot

Az első fejlesztési kör elkészült az Unreal Engine 5.5 / Win64 projekthez. A repository tartalmazza a környezetbeállítást, a GitHub CI-t, a forrásokat és az újrafuttatható térképes eszközláncot. A geometriát és az útvonalakat szintetikus minta igazolja. Az Unreal-forrás fejlesztői homokozót és importált pályán működésre tervezett prototípust tartalmaz.

| Komponens | Eredmény |
| --- | --- |
| Python | 10 sikeres teszt. Vetület és magasságrács, lyukas épületkontúr, részleges Overpass-válasz és hibás határ elutasítása, irányított gráf, mintavágás, tartalomalapú csempefrissítés. |
| Hordozható C++ | 4 sikeres forgatókönyv GCC-vel, szigorú figyelmeztetésekkel. Fuvar és pénz, körözési szint és láthatóság, napszak és időjárási állapot, autó és üzemanyag. |
| Blender 4.3.2 | Négy OBJ-csempe FBX-exportja és Blenderbe visszaimportálása sikerült. A csempék tengelyeit és méreteit összehasonlítottuk. A mintagráf egy autós és egy gyalogos útvonalat adott. |
| PowerShell | PowerShell 7.5.4 alatt mind a hét fájl szintaktikai ellenőrzése sikerült. Linuxon a `SETUP.ps1 -MapsOnly`, a `TEST.ps1 -MapsOnly` és a `GENERATE_WORLD.ps1 -Fixture -ExportFbx` is sikeresen futott. |
| Unreal | A projekt, az editorimport és a mentésvalidációs automation teszt forrásban áll rendelkezésre. UE build, editorimport, játékbeli teszt és csomagolás nem futott a felhőben. |
| Adatforrások | Az Overpass és KSH elérés a felhő proxyján 403-at kapott. Valós kerületi térkép, hivatalos határfájl és hiteles DEM még nem került a pipeline-ba. |

A prototípus gyalogos és járműkamerája, vezetése, útvonalkövető NPC-i, csomagfuvarja, pénze, üzemanyaga és két mentési helye C++-ban készült. A körözéshez szabály és Blueprint felület van. A napszakhoz irányfény és köd tartozik, az eső vizuális effektje még hiányzik. A művelethez a játékosnak a közelben kell lennie, a kilépéshez az autónak szinte állnia kell.

## Helyi Windows-parancsok

A projekt gyökeréből, PowerShell 7.2 vagy újabb alatt futtasd. Python 3.12, Unreal Engine 5.5, Blender 4.3+, VS 2022 x64 C++ eszközkészlet és Windows SDK szükséges.

```powershell
.\SETUP.ps1
.\TEST.ps1 -Unreal
.\DEVELOP.ps1 -Map /Engine/Maps/Entry -Game

.\GENERATE_WORLD.ps1 -Fixture -Output Data/generated/fixture -Import
.\DEVELOP.ps1 -Map /Game/Maps/KispestSample -Game

.\DOWNLOAD_MAP.ps1 -Contact 'a-saját-elérhetőséged'
.\GENERATE_WORLD.ps1 -Scope wekerle -Import
.\BUILD.ps1 -Map /Game/Maps/KispestSample
```

A csomag az alapértelmezett `BuildOutput` mappába kerül. Az importált pálya indításához add át a csomagolt `GTAKispest.exe` programnak a `/Game/Maps/KispestSample` pályanevet argumentumként. A teljes kerülethez hagyd el a `-Scope` kapcsolót. Hivatalos GeoJSON-határ és saját DEM rács megadható a [DATA_SOURCES.md](DATA_SOURCES.md) szerint.

A hordozható tesztek Unreal nélkül:

```bash
python3 -m pip install -r Tools/requirements.txt
PYTHONPATH=Tools python3 -m unittest discover -s Tools/tests -v
g++ -std=c++20 -Wall -Wextra -Werror -pedantic -I Source/KispestCore/Public \
  Tests/simulation_tests.cpp Source/KispestCore/Private/Simulation.cpp -o /tmp/kispest-simulation
/tmp/kispest-simulation
blender -b --factory-startup --python-exit-code 1 --python Tools/tests/blender_roundtrip.py -- Data/generated/fixture
```

A Blender-teszthez előbb futtasd le a `GENERATE_WORLD.ps1 -Fixture -Output Data/generated/fixture -ExportFbx` parancsot.

## Következő konkrét feladatok

1. Windows alatt fordítsd le az UE 5.5 editor célt. Futtasd a SaveGame validációs tesztet, indítsd a homokozót, próbáld ki a gyaloglást, az autóba szállást, az autó és a gyalogos útvonalakat, a tankolást és az F5/F9 mentést mindkét pawnnal.
2. Importáld a szintetikus pályát. Ellenőrizd a FBX forgását, egységeit, a csempeillesztéseket és a tető- és talajütközést egy aszimmetrikus csempén. Utána próbáld meg ugyanazt egy üres World Partition pályán a `-Map` kapcsolóval.
3. Szerezz ellenőrzött licencű hivatalos vektorhatárt és DEM-et. Töltsd le a helyi OSM-pillanatképet, azonosítsd a relációt, és ellenőrizd a Wekerletelep mintaterületet és a [ROADMAP.md](ROADMAP.md) helyszíneit.
4. Vezess be sávgeometriát, gyalogos keresztezéseket és szintbeli különbségeket. Köss útvonalat busz- és villamosvonalakhoz, majd mérd a csempék streamelését és a HLOD-t.
5. Építsd tovább az animált gyalogosokat, a forgalmi döntéseket és a rendőri üldözést. A harc, történet, bővebb gazdaság, autóvásárlás és tuning, ingatlan, vállalkozás, belső terek és részletes grafika még külön mérföldkövek.
