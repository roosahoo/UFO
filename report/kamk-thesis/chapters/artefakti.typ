= Artefakti

== Tuotoksen kuvaus

Tuotos rakentuu kolmesta pääosasta: aineiston siivous- ja käsittelyputkesta, koneoppimismallista sekä käyttöliittymästä. Aineiston siivous- ja käsittelyputki käsittelee NUFORC:n UFO-havaintoraporttidatan sekä väestöaineiston. Tekstimuotoisille havaintojen sijainneille haetaan koordinaatit GeoNames-paikannustietokannasta. Analyysit tuottavat klusteroituja havaintoryhmiä, jotka välittyvät parquet-tiedostojen muodossa käyttöliittymälle visualisoitaviksi.

NUFORC:n virallisia datasettejä tiedusteltiin NUFORC:lta sähköpostitse, mutta niitä ei valitettavasti saatu käyttöön. Vaihtoehtoisesti pohdittiin Kagglen valmiiksi käsiteltyä havaintodatasettiä, mutta NUFORC:n alkuperäisraportit olivat saatavilla Github-sivuston kautta, joten projektissa päädyttiin käyttämään sitä kautta saatua dataa. Linkki sivustolle löytyy projektin README-tiedostosta.

Projektissa käytettiin yleisesti käsitettä 'havaintoaalto'. Tällä tarkoitetaan ajallisesti ja paikan perusteella lähekkäin sijoittuvien havaintojen keskittymiä. Havaintoaallot olivat siis ehdokkaita mahdollisesta yhteisestä raportoinnin kohteesta, eivät itsessään todistaneet havaintoraporttien koskevan samaa kohdetta.

== Aineiston haku, siivous ja käsittely

Notebookit on suunniteltu siten, että kaikki käytettävä data haetaan ensimmäisen notebookin ajon yhteydessä. Ladattavia CSV-tiedostoja on kolme:

1. NUFORC:n datasetti UFO-havainnoista
2. GeoNames, jolla kaupunkien nimet voidaan muuntaa koordinaateiksi
3. Yhdysvaltojen osavaltioiden asukasluvut vuosien mukaan

Kolmannelle ei tullutkaan käyttötarkoitusta projektissa siinä vaiheessa, johon kurssin aikana päästiin, mutta tarkoituksena oli mahdollistaa vuosikymmeniä kattavan datasetin havaintomäärien vertailu siten, että osavaltioiden asukasluvut ajassa saadaan normalisoitua. Ensimmäinen notebook tekee tämän, mutta sitä ei hyödynnetä projektin muissa vaiheissa.

Raa'assa NUFORC-datasetissä on 132242 riviä.

=== Notebookit

Projektin repositorion `demo`-branchissa on käyttäjäystävällisemmät versiot tämän vaiheen toiminnoista vastaavista Marimo-notebookeista, joiden integroitumista projektin muuhun toiminnallisuuteen ei kuitenkaan aikarajoitteiden puitteissa ehditty täysin verifioimaan, joten niitä ei yhdistetty `main`-branchiin. Alustavasti nämä notebookit kuitenkin näyttävät toimivan, ja tarjoavat Marimon UI-elementtejä hyödyntävän tavan hakea data, siivota se, ja ajaa kokeiluja klusterointiin liittyen visuaalisilla säätimillä.

=== Siivous

Ensimmäisenä raa'asta datasetistä poistetaan havainnot (rivit) joissa on yksikin tyhjä kenttä, tähän käytettiin yksinkertaisesti Polarsin `df.drop_nulls()`-metodia. Tässä poistui 16412 riviä, tehden siitä suurimman syyn rivien poistolle.

Seuraavaksi poistetaan havainnot ennen määriteltyä vuotta, joka on oletusarvoisesti 1960, johon päädyttiin visualisoituja havaintomääriä silmämääräisesti arvioimalla. Ennen vuotta 1960 havaintomäärät olivat hyvin satunnaisia, joten näiden poistaminen tuntui mielekkäältä. Tässä menetelmä oli `df.filter(pl.col("year") >= YEAR_CUTOFF`. Vuoden 1960 `YEAR_CUTOFF`:illa havaintoja poistettiin 641, osoittaen tätä edeltävän datan vähäisyyden sekä heikon laadun.

Datasetti keskittyi pääasiassa Yhdysvaltoihin, mutta seassa oli myös joitakin havaintoja, joiden `state`-sarakkeen data viittasi muihin valtioihin, Kanadan territorioihin, tai joissain harvoissa tapauksissa tuntemattomaksi jääneisiin paikkoihin. Nämä poistettiin `df.filter(pl.col("state").is_in(VALID_STATES))`-filtterillä, missä `VALID_STATES` on lista Yhdysvaltojen osavaltioiden USPS-koodeista. Tässä vaiheessa dataa poistui 5285 riviä.

Viimeiseksi poistettiin rivit, joissa kellonajat olivat virheelliset (`df.filter(pl.col("hour").is_between(0, 23) & pl.col("minute").is_between(0, 59))`) ja havaintoja poistettiin 600 kappaletta.

Oletuskonfiguraatioilla geokoodausvaiheessa 109304 havainnosta saatiin geokoodattua 103161, eli 94,4%, jotka tallennetaan erilliseen geokoodatut havainnot sisältävään DataFrameen Parquet-muodossa.

== Koneoppimismallit ja klusterointi

DBSCAN-menetelmällä etsittiin datasta havaintoaaltoja. Yksittäiset havainnot jäivät näin ollen tarkoituksella tarkastelun ulkopuolelle. Mahdollisten havaintoaaltojen liikettä tarkasteltiin PCA:n ja Spearmanin korrelaation avulla. PCA etsi suunnan, johon havainnot ovat levittyneet ja Spearmanin korrelaation itseisarvon avulla voitiin selvittää järjestyksen voimakkuus ja näin ollen arvioida, etenivätkö havainnot PCA:n osoittamaan suuntaan aikajärjestyksessä.

DBSCAN-klusterointimenetelmä valittiin käyttöön, sillä se on tehokas tunnistamaan myös vaihtelevan muotoisia havaintoryhmiä. Menetelmä ei myöskään vaadi valmiiksi asetettua klustereiden lukumäärää, mikä oli tässä tapauksessa hyödyllistä, sillä klustereiden määrä voi vaihdella.@geron2026[s.~265--267.]

PCA (Principal Component Analysis) valittiin käyttöön, sillä se on tehokas vähentämään muuttujia samalla kuitenkin säilyttäen mahdollisimman paljon vaihtelua @geron2026[s.~227--228]. Tällä tavoin menetettiin siis mahdollisimman vähän informaatiota datan yksinkertaistuessa. 

Spearmanin korrelaatio päätyi käyttöön, sillä muuttujien välinen riippuvuus on sen avulla helppo havaita. Se on tarkka suurilla datamäärillä, eikä edellytä vahvoja oletuksia jakaumista, toisin kuin esimerkiksi Pearsonin korrelaatio. Tästä syystä spearmanin korrelaatio sopi projektin käyttötarkoitukseen erinomaisesti. @scipy2026spearman[.]
 

Havaintoaaltojen muodostamiseen käytettiin vuodesta 2000 alkaen tehtyjä havaintoja. Niiden sijainnit muunnettiin kilometreiksi ja aika kolmanneksi ulottuvuudeksi siten, että yksi vuorokausi vastasi 20:tä kilometriä. DBSCANin naapuruston säde (EPS) oli 60 ja tihentymän ydinpisteellä tuli olla naapurustossaan vähintään viisi havaintoa, se itse mukaan lukien.
Näin esimerkiksi samalla paikkakunnalla tehdyt havainnot olivat naapureita, jos niiden välillä oli enintään kolme vuorokautta. Koska havainnot voivat ketjuuntua naapuriensa kautta, koko aalto saattoi kuitenkin kestää tätä pidempään.

Havaintoryhmien pysyvyyttä tarkasteltiin erillisellä, kokeellisella konsensusklusteroinnilla. Edellä kuvatuilla parametreilla tehtyä DBSCAN-ajoa käytettiin viiteajona. Lisäksi DBSCAN ajettiin 12 kertaa satunnaisilla 80 %:n otoksilla (ilman takaisinpanoa), ja parametrit vaihtelivat: EPS 45, 60 tai 75, vuorokauden vastaavuus 15, 20 tai 25 kilometriä ja vähimmäismäärä 4, 5 tai 6 havaintoa.
Ajojen klusterit kohdistettiin viiteklustereihin suurimman päällekkäisyyden perusteella. Havainto säilytettiin konsensusryhmässä, jos se oli mukana vähintään viidessä otoksessa ja kuului viiteklusteriaan vastaavaan ryhmään vähintään 65 %:ssa niistä. Menetelmä jäi kokeelliseksi, eikä sen tuloksia ehditty liittää käyttöliittymään.

Havaintojen kuvauksia verrattiin muuttamalla tekstit numeeriseen muotoon TF-IDF-menetelmällä, jolloin myös erottuvat sanat korostuivat seuraavan kaavan mukaisesti @sourander2026ml : 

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

Tämä oli projektin kannalta merkityksellistä, sillä seuraavaksi voitiin LSA:lla pienentää TF-IDF:n tuottaman matriisin ulottuvuuksia, ja näin tunnistaa samankaltaisia kuvauksia. Havaintoaalloille annettiin sääntöpohjaisesti mahdollisia arkisia selityksiä. Enintään neljä päivää kestänyt aalto luokiteltiin ilotulitukseksi, jos se ajoittui Yhdysvaltain itsenäisyyspäivän (4.7.) tai uudenvuoden tienoille. Enintään 1,5 päivää kestänyt aalto luokiteltiin mahdolliseksi meteoriksi tai tulipalloksi, jos sen yleisin raportoitu muoto oli "Fireball" tai "Flash". Muut aallot merkittiin selittämättömiksi. Koodissa on valmius myös rakettilaukaisujen tunnistamiseen, mutta sitä ei käytetty, koska laukaisuaineistoa ei liitetty projektiin. "Selittämätön" tarkoittaa siis vain, ettei mikään käytetyistä säännöistä täsmännyt.

K-Means-klusteroinnilla jaettiin vielä alueen havaintoja havaintotyyppeihin kuvauksen perusteella. K-Means valikoitui projektin käyttöön juuri tässä yhteydessä, sillä tässä tapauksessa klusterien lukumäärä saadaan käyttäjältä ja klusterien lukumäärän ollessa tiedossa, on K-Means tehokas ja helppokäyttöinen menetelmä @kämäräinen2023ml[s.~99--101].

=== Klusteroinnin validointi

DBSCAN-klusteroinnilla luotuja klustereita pyrittiin ensin validoimaan DBCV:llä, joka arvioi klustereiden laatua kahdella metriikalla: klusterin sisäisellä koheesiolla/tiiviydellä sekä sen erotuksella (_separation_) muista klustereista.

DBCV:n kaava on seuraava:

#math.equation(
	alt: "DBCV-indeksi lasketaan summaamalla kaikkien klusterien validiteettiarvot painotettuina. Kunkin klusterin painokerroin saadaan jakamalla klusteriin kuuluvien havaintojen lukumäärä aineiston kaikkien havaintojen lukumäärällä, mukaan lukien kohinaksi luokitellut havainnot.",
	block: true,
	$ "DBCV"(C) = sum_(i=1)^l (|C_i|)/(|O|) "VC"(C_i) $
) <eq:dbcv>

missä _C_ on klusterointi, _C_#sub[_i_] on klusteri, _O_ on kaikkien havaintojen joukko, sis. klustereiden ulkopuolelle jäävä _noise_, ja _VC(C_#sub[_i_]) on klusterin _C_#sub[_i_] validiteetti (_validity_) jolle on vielä oma kaavansa. @dbcv


DBCV:n toteutukseksi valittiin `hdbscan`-kirjaston `validity.validity_index`-funktio, joka hyödyntää DBCV:tä @mcinnes2017hdbscan,

DBCV:n ongelmaksi kuitenkin projektin tarpeiden näkökulmasta osoittautui se, että kohina (_noise_) eli klustereiden ulkopuolelle jäävät ufohavainnot vaikuttavat klusteroinnin pisteytykseen huomattavan paljon, kohinan määrän muodostaessa kovan ylärajan DBCV-pisteytykselle, minkä lisäksi DBCV "palkitsee" matalamman kohinan, mikä ei välttämättä ole tarkoituksenmukaista, kun suuremmat tai useammat aallot eivät välttämättä itsessään kerro, että mitään todellista olisi löydetty.

== MLOps

=== MLFlow

Koska projektissa ei tiedetty, millaisia säännönmukaisuuksia tulisimme UFO-havainnoista löytämään, edellytti käytettävien konfiguraatioiden vertailu suurten testimäärien suorittamista, ja työkaluksi tulosten vertailtuun valikoitui MLFlow, joka mahdollistaa testiajojen tallentamisen ja myöhemmän vertailun projektin tapauksessa paikallisessa tietokannassa.

Osa kokeiluista tehtiin repositorion `mlflow`-branchissa, jota ei tiettyjen ominaisuuksellisten päällekkäisyyksien vuoksi milloinkaan päädytty mergeämään `main`-branchiin. 

Konseptuaalisesti MLFlow'n keskiössä (ainakin sikäli kun sen ominaisuuksia projektissa hyödynnettiin) ovat _experiment_ ja _run_, joista _run_ on yksittäinen tietyllä mallilla ja parametreillä suoritettu testi, ja _experiment_ on ikään kuin setti _runeja_ tiettyä tarkoitusta varten. @mlflowdocs

=== Optuna

Optuna on kirjasto hyperparametrien optimointiin, mikä projektin puitteissa tarkoitti useiden testien ajamista automatisoidusti määritettyjen rajojen sisältä sattumanvaraisesti (tai ellei toisin määritelty, Optunan tapauksessa oletusarvoisesti parempia tuloksia tuottavia parametrialueita painottavalla TPE-samplaamisella) valituilla parametreilla. @optunadocs

=== Esimerkki

MLFlow'n ja Optunan _experiment_ ja _study_ sekä _run_ ja _trial_ ovat kirjastojen keskeiset käsitteet, jotka projektin puitteissa toimivat käytännössä synonyymeinä. Alla on yksinkertaistettu konseptuaalinen esimerkki näiden toiminnasta. Esimerkki ei esiinny projektin koodissa, mutta se mukailee rakenteellisesti sitä toteutusta, jota projektissa hyödynnettiin:

```python
import mlflow
import optuna

def satunnainen(trial):
    with mlflow.start_run(run_name = f"Satunnainen {trial.number}"):
        luku = trial.suggest_int("luku", 1, 100)
        miinus = trial.suggest_int("miinus", 0, 5)
        mlflow.log_param("miinus", miinus)
        mlflow.log_metric("luku", luku)
    return luku

mlflow.set_experiment("Satunnaiset luvut")

satunnainen_study = optuna.create_study(
    direction = "maximize",
    sampler = optuna.samplers.RandomSampler()
)

satunnainen_study.optimize(
    satunnainen,
    n_trials = 100
)

def jarjestyksessa(trial):
    with mlflow.start_run(run_name = f"Järjestyksessä {trial.number}"):
        luku = trial.number
        mlflow.log_metric("luku", luku)
    return luku

mlflow.set_experiment("Luvut järjestyksessä")

jarjestyksessa_study = optuna.create_study(direction = "maximize")
jarjestyksessa_study.optimize(
    jarjestyksessa,
    n_trials = 10
)
```

Esimerkissä luotiin siis kaksi testiä, joista toisessa vertailtiin sataa satunnaisgeneroitua lukua yhden ja sadan väliltä josta vähennetään luku nollan ja viiden väliltä, ja toisessa tarkasteltaviksi tuloksiksi otettiin vain suoritettavan estin järjestysluku (`trial.number`).  `log_param()` tallentaa tietokantaan *runissa* käytetyt parametrit (satunnaisgeneroitujen lukujen tapauksessa `miinus`) ja `log_metric()` tallentaa metriikat eli tulokset.

Tämän lisäksi MLFlow'n tietokantaan voidaan tallentaa *runissa* generoituja artifakteja (`log_artifact()`) jota projektissa käytettiin tallentamaan havainnot ja niihin assosioidut havaintoaallot sisältävä Polarsin *DataFrame* Parquet-tiedostoon, josta ne voitaisiin myöhemmin palauttaa (`mlflow.artifacts.download_artifact()`) analysoitavaksi.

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
