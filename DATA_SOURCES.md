# Térképi adatforrások

## Kerülethatár és OpenStreetMap

A célterület Budapest XIX. kerülete, Kispest. A KSH Magyarország helységnévtára a közigazgatási megnevezés ellenőrzésének kiindulópontja. A csomagban nincs ellenőrzött hivatalos vektorhatár. A letöltő Budapest Q1781 OSM-relációjának területén keresi a Kispest vagy XIX. kerület nevű közigazgatási relációt, és csak egy találatot fogad el. Sikeres letöltéskor az azonosító megjelenik a naplóban és a generált manifestben. Az OSM-határ közösségi forrású. Hiteles kerülethatárhoz a kiadó által átadott, felhasználásra engedélyezett határ GeoJSON-ja szükséges. [KSH Helységnévtár](https://www.ksh.hu/apps/hntr.telepules?p_lang=HU) · [Overpass API](https://overpass-api.de/) · [OpenStreetMap](https://www.openstreetmap.org/copyright)

Az OSM-adatok ODbL 1.0 alá tartoznak. Az OSM-ből előállított adatbázis közzététele előtt ellenőrizd az attribúciót és az adatbázisra vonatkozó továbbadási kötelezettségeket. A játék HUD-ja és az éles manifest „© OpenStreetMap contributors” megjelölést és a licenc oldalát tartalmazza. A nyers adatok és ebből készült állományok nincsenek commitolva. [OSM szerzői jog és licenc](https://www.openstreetmap.org/copyright) · [OSMF attribúciós irányelvek](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines)

## Bemenetek és adathiány

| Bemenet | Formátum és eredet |
| --- | --- |
| Térképi pillanatkép | Overpass JSON `elements` tömbbel és teljes csomópont-hivatkozásokkal. A letöltő megjegyzéssel érkező részválaszt hibának tekinti. |
| Hivatalos határ | WGS84 hosszúság, szélesség sorrendű Polygon vagy MultiPolygon geometria, illetve egyetlen ilyen Feature. Add meg a kiadót, verziót és licencet a `-OfficialSource` értékében. |
| Terep | Helyi méterben kifejezett `x_m,y_m,z_m` CSV. Teljes derékszögű rács a teljes feldolgozási területhez. A `-ElevationSource` értéke rögzítse a kiadót, verziót, licencet és a függőleges vonatkoztatási rendszert. A DEM hiánya esetén a Z=0 sík mintaterep. |
| Magasság | Elsődlegesen OSM `height` címke, utána 3 m/szint becslés `building:levels` alapján, majd épülettípus szerinti becslés. Az OSM-magasság címkézett értéket jelöl, amelynek felmérési eredete nincs ellenőrizve. |
| Útszélesség és burkolat | `width` címke vagy sávszám és típus szerinti becslés. A címke nélküli burkolat `unknown`, hiányzó járdaadat külön figyelmeztetés. Az explicit járdavonal külön jellemző. |
| Referenciafotó | Saját felvétel, egyedileg ellenőrzött Wikimedia Commons-fájl vagy jogilag ellenőrzött KartaView-felvétel. |

A KÖKI Terminál, Kós Károly tér, Üllői út, Határ út, Bozsik Aréna és lakótelepek lefedettségéről még nincs élő adaton alapuló ellenőrzés. A `Tools/tests/fixture.py` mesterséges geometriája szemléltető és tesztelési célú.

Következő referenciaforrások a Commons kategóriái és a KartaView nyilvános, tételenként ellenőrzendő képei. A képeket helyszíni referencia céljára nézd át, és a játékba kerülő tartalomnál külön rögzítsd a konkrét fájl szerzőjét, licencét és attribúcióját. [Wikimedia Commons Kispest](https://commons.wikimedia.org/wiki/Category:District_XIX_of_Budapest) · [KartaView](https://kartaview.org/)
