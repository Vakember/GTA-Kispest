# Architektúra

## Térképi adatok és generálás

Az Overpass-válasz vagy helyi JSON bemenet után a feldolgozó az OSM kerületi multipoligont összeállítja, és az esetleg megadott hivatalos WGS84 GeoJSON határt alkalmazza. Helyi tengelyek kelet, észak és felfelé, a méteres vetület EPSG:32634, origója a 19.145° K és 47.451° É pont vetülete. Az Unreal világpozíció képlete `(kelet × 100, −észak × 100, magasság × 100)`. A FBX tengely- és egységkonverzióját az Unrealban egy aszimmetrikus csempén ellenőrizni kell.

Az épületkontúrokat és udvarokat konform háromszögeléssel tesszellálja. A csempeszéleken a valódi homlokzatokat őrzi meg. Az útsávok az OSM középvonalakból pufferelve épülnek fel, az azonos burkolatú átfedések egyesülnek. A gráf külön útfelület- és gyalogoséleket ad. A szintbeli kapcsolatot az OSM csomópont-azonosság határozza meg, a kerületszéli éleket a határ vágja. A gráf tartalmazza a legalább három szomszédos útszakaszos csomópontokat. A híd/aluljáró geometriája, a sávok és a kanyarodási korlátozások részletes importja későbbi feladat.

A manifest SHA-256-tal azonosított OBJ-csempékre, vektorokra és gráfra mutat. Változatlan csempén újrafuttatáskor az OBJ-t és az FBX-et újra felhasználja. A feldolgozó jelenleg újraszámolja a geometriát. Az OBJ és a manifest fájlonként atomikusan frissül. Az FBX gyorsítótár a csempetartalmat, a Blender verziót és az exportáló szkriptet veszi figyelembe.

Az Unreal import Blender FBX-et és a gráfból származó kezdőpontokat és irányított hurkokat olvas. Az importer egy csempéhez egy statikus mesh actort és háromszögalapú ütközést készít. A mintapálya hagyományos pálya. Meglévő üres World Partition pálya megadható a `-Map` kapcsolóval. A kezdőpont és az útvonal actorok mindig betöltöttek, a csempék térben streamelhetők. A nagy kerülethez külön cellaméret-, HLOD- és memóriaellenőrzés szükséges. World Partition pálya újbóli importja előtt töltsd be az összes érintett cellát, mert az editor API csak a betöltött actorokat listázza.

## Játékmenet

A `KispestCore` hordozható C++ szabályokat tartalmaz. Az Unreal modul a gyalogos és jármű pawnokat, a vezérlőt, az útvonalkövető gyalogos és autós actorokat, a HUD-ot, a világállapotot és a SaveGame tárolást adja. Az autó dobozütközéssel és talajkövetéssel mozgó arcade modell. Az NPC-k előre elkészített útvonalakon haladnak, akadály esetén az actor-sweep megállítja őket. Az időjárási állapot a fogot és a napfényt módosítja. A Blueprint felület a kamerákat, járműállapotot, útvonalpontokat, időjárást és körözési eseményeket teszi elérhetővé.

A két váltott SaveGame hely pályanév szerint különül el. A betöltés a legfrissebb érvényes rekordot keresi, ellenőrzi a verziót és a küldetés-, készlet- és járműállapotot. A játékospozíció visszaállítása aktuális fizikai ütközés esetén megszakad. A mentés az autó, a játékos, a fuvar, egyenleg, csomag, óra és körözési szint állapotát tárolja.
