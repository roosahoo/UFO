= Artefakti

== Tuotoksen kuvaus

Tuotos rakentuu kolmesta pääosasta: aineiston siivous- ja käsittelyputkesta, koneoppimismallista sekä käyttöliittymästä. Aineiston siivous- ja käsittelyputki käsittelee NUFORC:n UFO-havaintoraporttidatan sekä väestöaineiston. Tekstimuotoisille havaintojen sijainneille haetaan koordinaatit GeoNames-paikannustietokannasta. Analyysit tuottavat klusteroituja havaintoryhmiä, jotka välittyvät parquet-tiedostojen muodossa käyttöliittymälle visualisoitaviksi.

NUFORC:n virallisia datasettejä tiedusteltiin NUFORC:lta sähköpostitse, mutta niitä ei valitettavasti saatu käyttöön. Vaihtoehtoisesti pohdittiin Kagglen valmiiksi käsiteltyä havaintodatasettiä, mutta NUFORC:n alkuperäisraportit olivat saatavilla Github-sivuston kautta, joten projektissa päädyttiin käyttämään sitä kautta saatua dataa. Linkki sivustolle löytyy projektin README-tiedostosta.

Projektissa käytettiin yleisesti käsitettä 'havaintoaalto'. Tällä tarkoitetaan ajallisesti ja paikan perusteella lähekkäin sijoittuvien havaintojen keskittymiä. Havaintoaallot olivat siis ehdokkaita mahdollisesta yhteisestä raportoinnin kohteesta, eivät itsessään todistaneet havaintoraporttien koskevan samaa kohdetta.

== Aineiston siivous ja käsittely

== Koneoppimismallit ja klusterointi

DBSCAN-menetelmällä etsittiin datasta havaintoaaltoja. Yksittäiset havainnot jäivät näin ollen tarkoituksella tarkastelun ulkopuolelle. Mahdollisten havaintoaaltojen liikettä tarkasteltiin PCA:n ja Spearmanin korrelaation avulla. PCA etsi suunnan, johon havainnot ovat levittyneet ja Spearmanin korrelaation itseisarvon avulla voitiin selvittää järjestyksen voimakkuus ja näin ollen arvioida, etenivätkö havainnot PCA:n osoittamaan suuntaan aikajärjestyksessä.

DBSCAN-klusterointimenetelmä valittiin käyttöön, sillä se on tehokas tunnistamaan myös vaihtelevan muotoisia havaintoryhmiä. Menetelmä ei myöskään vaadi valmiiksi asetettua klustereiden lukumäärää, mikä oli tässä tapauksessa hyödyllistä, sillä klustereiden määrä voi vaihdella.@geron2026[s.~265--267.]

PCA (Principal Component Analysis) valittiin käyttöön, sillä se on tehokas vähentämään muuttujia, samalla kuitenkin säilyttäen mahdollisimman paljon vaihtelua. Tällä tavoin menetettiin mahdollisimman vähän informaatiota datan yksinkertaistuessa. @geron2026[s.~227--238.]

Spearmanin korrelaatio päätyi käyttöön, sillä muuttujien välinen riippuvuus on sen avulla helppo havaita. Se on tarkka suurilla datamäärillä, eikä edellytä vahvoja oletuksia jakaumista, toisin kuin esimerkiksi Pearsonin korrelaatio. Tästä syystä spearmanin korrelaatio sopi projektin käyttötarkoitukseen erinomaisesti. @scipy2026spearman[.]
 

05-waves.py-notebookin parametreja vaihtamalla voidaan säätää klusteroinnin herkkyyttä:
```python

YEAR_MIN = 2000        # reporting volume changed drastically with the internet
EPS = 60.0             # neighbourhood radius in the combined km-space
KM_PER_DAY = 20.0      # 1 day counts as this many km (lower = allows longer gaps)
MIN_SAMPLES = 5        # minimum reports for a wave
N_PERMUTATIONS = 3     # permutation runs (each is a full DBSCAN)
```

Havaintojen kuvauksia verrattiin muuttamalla tekstit numeeriseen muotoon TF-IDF-menetelmällä, jolloin myös erottuvat sanat korostuivat seuraavan kaavan mukaisesti:

#math.equation(
  alt: "TF parametreilla d ja t on yhtäkuin termin t esiintymiskertojen lukumäärä dokumentissa d jaettuna kaikkien termien lukumäärällä dokumentissa d.",
  block: true,
  $"TF"(d, t) = frac(text("termin t esiintymiskertojen lukumäärä dokumentissa d"), text("kaikkien termien lukumäärä dokumentissa d"))$,)<eq:tf>

#math.equation(
  alt: "IDF parametrilla t on yhtäkuin logaritmi arvosta: dokumenttien yhteislukumäärä N jaettuna niiden dokumenttien lukumäärällä, joissa termi t esiintyy, eli logaritmi N jaettuna DF:stä.",
  block: true,
  $"IDF"(t) = log (frac("N", "DF"(t)))$,
) <eq:idf>

- jossa N on dokumenttien yhteislukumäärä ja DF(t) on niiden dokumenttien lukumäärä, joissa termi t esiintyy.

#math.equation(
  alt: "TF-IDF parametrilla t on yhtäkuin TF parametreilla d ja t kerrottuna IDF parametrilla t.",
  block: true,
  $ "TF-IDF"(d, t) = "TF"(d, t) times "IDF"(t) $,
) <eq:tf-idf>

Tämä oli projektin kannalta merkityksellistä, sillä seuraavaksi voitiin LSA:lla pienentää TF-IDF:n tuottaman matriisin ulottuvuuksia, ja näin tunnistaa samankaltaisia kuvauksia. Ryhmille annettiin myös sääntöpohjaisesti mahdollisia arkisia selityksiä, kuten ilotulitukset. 

K-Means-klusteroinnilla jaettiin vielä alueen havaintoja havaintotyyppeihin kuvauksen perusteella. K-Means valikoitui projektin käyttöön juuri tässä yhteydessä, sillä tässä tapauksessa klusterien lukumäärä saadaan käyttäjältä ja klusterien lukumäärän ollessa tiedossa, on K-Means tehokas ja helppokäyttöinen menetelmä. @geron2026[s.~249--259.]

== Käyttöliittymä

Käyttöliittymä toteutettiin ohjaavan opettajan vinkistä viisastuneina NiceGUI-kirjastolla, koska NiceGUI soveltui projektin tarpeisiin hyvin. Aluksi tarkoituksena oli toteuttaa käyttöliittymä Streamlitilla, mutta NiceGUI valittiin tähän projektiin sopivammaksi vaihtoehdoksi, mm. koska käyttöliittymä oli mukautuvampi ja koska se osoittautui paremmin yhteensopivaksi JavaScriptin Globe.GL-kirjaston kanssa. Käyttöliittymässä on kaksi näkymää: Wave map ja Event timeline, havainnon raportointilomake sekä sivun alalaidassa taulukkonäkymä mahdollisista havaintoaalloista.

Käyttöliittymässä toteutettu havaintojen raportointi on alustava ja tässä vaiheessa vain havainnollinen. Raportti-ikkunasta on mahdollista avata linkki myös NUFORC:n viralliselle raportointisivulle. 

#figure(
  image("kuvat/report_s.png", alt: "Näkymä käyttöliittymästä UFO Spotter. Näkymässä auki ikkuna, jossa on lomake oman raportin lähettämiseen. Näkymän vasemmassa laidassa taustalla näkyy nappi, jossa lukee report a sighting. Lomakkeessa ylälaidassa on teksti report a sighting. Tämän alla on kuva pysäytetystä videosta, jossa näkyy sinisen sävyinen avaruus taustalla ja paljon tähtiä. Videokuvan keskellä on valkoinen teksti, jossa lukee unlimited exploration. pysähtyneen videokuvan alla on valikko date: dd/mm/yyyy ja sen vieressä valikko local time (optional). näiden alla tekstiruutu, jossa larmaalla teksti location (city and state or country), jonka alla alasvetovalikko shape ja tämän vieressä laatikko duration. Näiden alla on suuri ruutu, jossa teksti what did you see?. Alimpana ikkunassa on nappi prepare report draft, jonka vieressä linkki open official report form."),
  caption: [Raportointi-näkymä],
) <fig:Raportointinäkymä>

JavaScriptillä toteutettiin interaktiivinen 3D-maapallo GlobeGL-kirjastoa käyttäen. Polars-kirjaston avulla käsiteltiin havaintodata pythonilla. Havaintojen leveys- ja pituusasteet sekä muut tiedot muunnetaan json-muotoon ja välitetään JavaScriptille. JavaScript sijoittaa havaintojen merkit koordinaattien perusteella maapallon pinnalle. Maapalloa on mahdollista pyöritellä ja zoomata.

Wave map -toiminto visualisoi maapallonäkymään alien-emojin kuvan kutakin mahdollista havaintoaaltoa kohden. Merkkiä klikkaamalla käyttäjä voi tarkastella kyseisen aallon tietoja. Käyttäjä voi suodattaa tuloksia osavaltiokohtaisesti ja vuosien mukaan. Havaintoaallon pienimmän havaintomäärän voi valita kohdasta "Min. reports per wave" ja valitsemalla kohdan "Show only unexplained waves", voidaan rajata tuloksista pois ne havaintoaallot, jotka todennäköisesti selittyisivät aiemmin määritetyillä arkisilla selityksillä. Painamalla "Apply filters" -painiketta, näkymä päivittyy valittujen suodattimien mukaisesti. 

#figure(
  image("kuvat/Wave map.png", alt: "Näkymä käyttöliittymästä UFO Spotter. Ylälaidassa seuraavat tiedot: Stae - all, sightings - 90 467, candidate waves - 118, Wave globe, click an alien to inspect a wave, drag to rotate, scroll to zoom, alien-emoji white ring unexplained, alien-emoji blue ring likely explained. Näkymässä auki 3D-maapallo, jonka pinnalla näkyy useita alien-emojeita. Yksi alien-näppäin on valittuna ja sen viereen on avautunut ikkuna, jossa näkyy kyseisen havaintoaallon tarkempia tietoja. Ikkunassa lukee: 'wave 874, reports 11, explanation unexplained, started 2017-12-09, ended 2017-12-09, span (km) 136.748, most common shape Formation, Shape agreement 55%, Text similarity Z-score 11.222, track correlation 0.033, mover score 0.025, Typical words red - formation - lights - string - red lights - line, latitude 39.614, longitude -104.98"),
  caption: [Wave map -näkymä],
) <fig:Wavemapnäkymä>

Ohjaavan opettajan vihjeestä inspiroituneena käyttöliittymään toteutettiin myös toinen näkymävaihtoehto, jossa havainnot visualisoidaan samalle 3D-maapallonäkymälle aikajanan perusteella välkkyvinä tähtinä. Aikajananäkymän toimivuuden vuoksi määritettiin timezone finder-kirjaston avulla paikallinen aikavyöhyke havaintojen koordinaattien mukaan, jolloin havainnot pystyttiin järjestämään UTC-aikaan. Tällä näkymällä voidaan tarkastella mahdollista havaintoaaltojen etenemistä silmämääräisesti. Näkymä saadaan käyttöön painamalla "Event timeline" -painiketta. Samat rajausehdot toimivat myös aikajananäkymässä. Näkymän toistonopeutta voidaan säätää tai pysäyttää toisto kokonaan painamalla "Pause"-painiketta. Liukusäätimellä voidaan myös siirtyä aikajanalla haluttuun ajankohtaan. Ajankohdan muuttaminen pysäyttää toiston, mutta sen saa halutessaan käynnistettyä valitusta ajankohdasta eteenpäin painamalla "Resume"-painiketta.

#figure(
  image("kuvat/event_tl.png", alt: "Näkymä käyttöliittymästä UFO Spotter. Ylälaidassa seuraavat tiedot: Stae - all, sightings - 90 467, candidate waves - 986. Event timeline, 7 420 wave sightings, timeline in UTC, marker details show local time and zone, local times are assumed from the report's location, ambiguous daylight-saving times cannot be resolved from this dataset, use the slider to jump to an event or adjust playback speed. Näkymässä auki 3D-maapallo, jonka pinnalla näkyy useita pieniä tähtiä Yhdysvaltojen eri puolilla. vasemmassa reunassa ikkuna, jossa on resume-näppäin, ja otsikko playback speed. Tämän alla on liukuvalikko, jonka arvo on asetettu oikeaan laitaan, jonka kokonaiskestoksi on merkattu 1 minuutti. Vasemmassa laidassa on toistonopeudelle arvo 0.5x. Alla teksti: estimated full timeline: 1 min 0 s. Tämän alla on toinen liukuvalikko, jonka arvo on asetettu noin viidesosan asteikosta päähän vasemmasta laidasta. Alla teksti: event 77/600, 2004-11-08 07:20, UTC - 2004-12-13 01:32 UTC, 13 sighting(s). Tämä kuvaa aikaväliä, jonka havainnot kartalla näkyvät tähtinä."),
  caption: [Event timeline -näkymä],
) <fig:Eventtimelinenäkymä>

Sivun alalaidasta löytyy taulukkonäkymä, jossa on listattuna mahdollisia havaintoaaltoja:

#figure(
  image("kuvat/stats.png", alt: "Näkymä käyttöliittymästä UFO Spotter. Taustalla näkyy häilyvänä pysähtynyt animaatio pyörivästä maapallosta avaruudesta päin katsottuna. Maapallosta näkyy segmentti, joka yltää alhaalta noin puoleen väliin kuvaa. Maapallon päällä näkyy lähes koko kuvan kokoinen taulukko, jonka yläpuolella nimi: candidate waves ja teksti: Waves group reports that are close in space and time. The mover score is a heuristic, not a probability. Taulukossa on seuraavanlaiset sarakkeet joden kymmenestä näkyvästä arvosta rivillä tässä esitetty ensimmäiset: wave - 124, reports - 6, started - 2005-03-20, shape - triangle, explanation - unexplained, mover score - 0.864. Taulukon alla valikko: records per page, jossa alasvetovalikosta valittuna arvo 10. Tämän vieressä on esitetty taulukossa näkyvät havainnot muodossa: 1 - 10 of 986. Vieressä nuolinäppäimet indikoimassa sivun kääntämisen mahdollisuutta."),
  caption: [Candidate wave statistics -näkymä],
) <fig:aaltotaulukkonäkymä>