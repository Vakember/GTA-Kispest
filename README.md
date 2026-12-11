# GTA: Kispest

Magyar nyelvű, offline, egyjátékos PC-projekt Budapest XIX. kerületéről. A saját Unreal Engine 5.5/C++ prototípus fejlesztői tesztpályája gyaloglást, vezetést, alapforgalmat, csomagfuvarozást, tankolást és mentést céloz. Kispest földrajzi másának előállításához külön térképfeldolgozó és Blender–Unreal importlánc készült.

## Indítás Windowson

PowerShell 7.2+, Python 3.12, Unreal Engine 5.5, Visual Studio 2022 MSVC x64 és Windows SDK 10.0.19041.0 vagy újabb kell. A térkép FBX-exportjához Blender 4.3+ szükséges. Egyedi telepítési út esetén add meg a `-EngineRoot` vagy `-Blender` paramétert.

```powershell
.\SETUP.ps1
.\TEST.ps1 -Unreal
.\DEVELOP.ps1 -Map /Engine/Maps/Entry -Game
```

A `DEVELOP.ps1 -Map /Engine/Maps/Entry -Game` indítja a motor saját üres pályájára épülő fejlesztői homokozót. Irányítás: WASD, egér, E művelet vagy ki- és beszállás, V nézetváltás, szóköz ugrás vagy fék, F5 mentés, F9 betöltés.

## Térkép előállítása

```powershell
.\SETUP.ps1 -MapsOnly
.\GENERATE_WORLD.ps1 -Fixture -Output Data/generated/fixture -ExportFbx
.\DOWNLOAD_MAP.ps1 -Contact 'a-saját-elérhetőséged'
.\GENERATE_WORLD.ps1 -Scope wekerle -Import
.\DEVELOP.ps1 -Map /Game/Maps/KispestSample -Game
```

A szintetikus adatokhoz internetes térképletöltés nem szükséges. A `-Scope` nélküli kispesti feldolgozás a bemeneti kerülethatár egészét használja. A `-OfficialBoundary` és `-OfficialSource` paraméterrel ellenőrzött határfájl adható meg. A játékszabályokhoz és az offline futásához internetkapcsolat nem szükséges.

Az átadott és kipróbált komponenseket, a mérési eredményeket és a következő lépéseket a [HANDOFF.md](HANDOFF.md) rögzíti. Lásd még [ARCHITECTURE.md](ARCHITECTURE.md), [ROADMAP.md](ROADMAP.md), [DATA_SOURCES.md](DATA_SOURCES.md), [ASSET_LICENSES.md](ASSET_LICENSES.md).
