Aikamuoto: Preesens, jos kuvaat valmista tuotosta (esim. "Käyttöliittymä koostuu ..."). Imperfekti, jos kuvaat mennyttä kehitysprosessia (esim. "Käyttöliittymä kehitettiin Reactilla ja...").

Tässä luvussa kuvataan itse kehitettävä tuotos. Se selittää tuotoksen rakenteen, toiminnan ja ominaisuudet mieluiten käytännön esimerkkien avulla. Luvussa käydään läpi myös kehitysprosessi, vertaillut suunnitteluvaihtoehdot sekä valintojen taustalla olevat perustelut. Tämä on tyypillisesti projektiraportin laajin ja keskeisin osa.


= Artefakti

== Tuotoksen kuvaus

Tuotos rakentuu kolmesta pääosasta: aineiston siivous- ja käsittelyputkesta, koneoppimismallista sekä käyttöliittymästä. Aineiston siivous- ja käsittelyputki käsittelee NUFORC:n UFO-havaintoraporttidatan sekä väestöaineiston. Tekstimuotoisille havaintojen sijainneille haetaan koordinaatit GeoNames-paikannustietokannasta. Analyysit tuottavat klusteroituja havaintoryhmiä, jotka välittyvät parqut-tiedostojen muodossa käyttöliittymälle visualisoitaviksi.

NUFORC:n virallisia datasettejä tiedusteltiin NUFORC:lta sähköpostitse, mutta niitä ei valitettavasti saatu käyttöön. Vaihtoehtoisesti pohdittiin Kagglen valmiiksi käsiteltyä havaintodatasettiä, mutta NUFORC:n alkuperäisraportit olivat saatavilla Github-sivuston kautta, joten projektissa päädyttiin käyttämään sitä kautta saatua dataa. 

Projektissa käytettiin yleisesti käsitettä 'havaintoaalto'. Tällä tarkoitaan ajallisesti ja paikan perusteella lähekkäin sijoittuvien havaintojen keskittymiä. Havaintoaallot olivat siis ehdokkaita mahdollisesta yhteisestä raportoinnin kohteesta, eivät itsessään todistaneet havintoraporttien koskevan samaa kohdetta.

== Aineiston siivous ja käsittely

== Koneoppimismallit ja klusterointi

DBSCAN-menetelmällä etsittiin datasta havaintoaaltoja. Yksittäiset havainnot jäivät näin ollen tarkoituksella tarkastelun ulkopuolelle. Mahdollisten havaintoaaltojen liikettä tarkasteltiin PCA:n ja Spearmanin korrelaation avulla. PCA etsi suunnan, johon havainnot ovat levittyneet ja Spearmanin korrelaation avulla voitiin selvittää, etenivätkö havainnot PCA:n osoittamaan suuntaan aikajärjestyksessä.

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
  $"TF"(d, t) = frac(text("termin t esiintymiskertojen lukumäärä dokumentissa d"), (text("kaikkien termien lukumäärä dokumentissa d")))$,)<eq:tf>

#math.equation(
  alt: "IDF parametrilla t on yhtäkuin logaritmi arvosta: dokumenttien yhteislukumäärä N jaettuna niiden dokumenttien lukumäärällä, joissa termi t esiintyy, eli logaritmi N jaettuna DF:stä.",
  block: true,
  $"IDF"(t) = log (frac("N", "DF"(t))$,
) <eq:idf>

#math.equation(
  alt: "TF-IDF parametrilla t on yhtäkuin TF parametreilla d ja t kerrottuna IDF parametrilla t.",
  block: true,
  $ "TF-IDF"(d, t) = "TF"(d, t) times "IDF"(t) $,
) <eq:tf-idf>

Tämä oli projektin kannalta merkityksellistä, sillä seuraavaksi voitiin LSA:lla pienentää TF-IDF:n tuottaman matriisin ulottuvuuksia, ja näin tunnistaa samankaltaisia kuvauksia. Ryhmille annettiin myös sääntöpohjaisesti mahdollisia arkisia seltyksi, kuten ilotulitukset. 

K-Means-klusteroinnilla jaettiin vielä alueen havaintoja havaintotyyppeihin kuvauksen perusteella. K-Means valikoitui projektin käyttöön juuri tässä yhteydessä, sillä klusterien lukumäärän ollessa tiedossa, on K-Means tehokas ja helppokäyttöinen menetelmä. @geron2026[s.~249--259.]

== Käyttöliittymä


