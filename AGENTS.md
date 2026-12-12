# Fejlesztői útmutató

A játék és a játékosnak szóló szöveg magyar nyelvű. Az azonosítók és az API-nevek angolul vannak.
A projekt offline, egyjátékos, Win64 célplatformú. Az Unreal célverziója 5.5.

- A térképfeldolgozás és a KispestCore Unreal nélkül fordítható és tesztelhető.
- A nyers és generált térképek, fordítási kimenetek és gyorsítótárak helyben maradnak.
- Forrás és licenc nélkül ne adj új adatot vagy tartalmat a projekthez. Lásd [DATA_SOURCES.md](DATA_SOURCES.md).
- A szintetikus adatok, a becslések és a címkékből származó értékek eredetét a generált manifestben és vektorokban őrizd meg.
- Tesztelj a [HANDOFF.md](HANDOFF.md) parancsaival, és dokumentáld az üzemkörnyezeti korlátokat.
