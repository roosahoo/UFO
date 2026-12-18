= Projektisuunnitelma


== Projektin määrittely

Projektin tavoitteena oli kehittää sovellus, jonka avulla voitiin tarkastella UFO-havaintoja alueittain. Alueeksi päädyttiin rajaamaan Yhdysvallat, sillä merkittävä enemmistö raportoiduista havainnoista sijoittui sinne. Projektissa tutkittiin erityisesti sitä, muodostivatko raportit ajallisesti ja alueellisesti läheisiä ryhmiä, eli havaintoaaltoja. 

Projektin tuotoksena syntyi aineiston käsittely- ja analyysiputki sekä käyttöliittymä tulosten tarkasteluun. Aineisto siivottiin, siihen yhdistettiin kaupunkien koordinaatteja ja havintoja ryhmiteltiin käyttäen DBSCAN-menetelmää. 

Projektin tuloksia käsiteltiin mahdollisina havaintoryhminä, ei todisteina siitä, että raportit olisivat koskeneet samaa kohdetta. Projektissa huomioitiin, että havaintojen sijainnit perustuivat kaupunkien keskipisteisiin ja että raporttien määrä saattoi riippua esimerkiksi väestöstä, mediahuomiosta tai raportointikäytännöistä. 

Projektin vaatimuksiin määriteltiin seuraavaa:
- aineisto voitiin siivota ja muuntaa analysoitavaan muotoon
- havaintoja voitiin ryhmitellä ajallisesti ja alueellisesti läheisiksi ryhmiksi
- analyysin tulokset voitiin esittää käyttöliittymässä
- analyysin rajaukset ja tulosten epävarmuudet tuotiin käyttäjälle näkyviin
- projektin vaiheet voitiin ajaa uudelleen dokumentoitujen ohjeiden avulla.

Vaatimusten täyttymistä arvioitiin tarkastelemalla, tuottiko analyysiputki käyttöliittymän tarvitsemat tulostiedostot ja pystyikö sovellus esittämään havaintoryhmiä sekä niiden keskeisiä tietoja.

== Aikataulu ja toteutus

Projekti toteutettiin vaiheittain Scrum-menetelmää käyttäen. Ensin tutustuttiin havaintoaineistoon ja määriteltiin, millaisia kysymyksiä sillä haluttiin tutkia. Tämän jälkeen aineisto siivottiin, ja havaintopaikkoihin yhdistettiin koordinaatit. Seuraavaksi toteutettiin havaintojen ryhmittely, ryhmien ominaisuuksien tarkastelu ja konsensusklusterointi. Lopuksi analyysin tulokset koottiin käyttöliittymään, testattiin ja dokumentoitiin. Projektin etenemistä seurattiin säännöllisissä sprinttikokouksissa, joissa tarkasteltiin edistymistä, mahdollisia ongelmia ja seuraavia tehtäviä.

#table(
  columns: 2,
  [*Sprint*], [*Työvaihe*],
  [0], [Projektin ideointi],
  [1], [Dataan tutustuminen ja pipeline],
  [2], [Koneoppimismalli],
  [3], [Käyttöliittymä, MLOps, mallikehitys],
  [4], [Arviointi, dokumentointi ja viimeistely],
)

== Resurssit ja viestintä 

Projektin keskeisiä teknisiä resursseja olivat Python, scikit-learn, Polars, Marimo sekä projektin riippuvuuksien hallintaan käytetty uv. Analyysin välituloksia tallennettiin CSV- ja Parquet-tiedostoihin. Lähdekoodi ylläpidettiin versionhallinnassa.

Projektissa käytettiin NUFORC-havaintoraportteja, historiallista osavaltiokohtaista väestöaineistoa sekä GeoNames-paikannustietoja.

Tiimin sisäinen viestintä hoidettiin Teamsissä ja tiimin omassa WhatsApp-ryhmässä. Työn etenemistä seurattiin säännöllisissä sprinttikokouksissa, joissa tarkasteltiin edistymistä, mahdollisia ongelmia ja seuraavia tehtäviä. Projektin tuloksia esiteltiin ohjaajalle ja toimeksiantajalle säännöllisesti.

== Riskienhallinta

Projektiin liittyi seuraavanlaisia riskejä ja rajoitteita:

- Aineiston puutteellisuus tai virheellisyys: Raporteista saattoi puuttua tietoja, kuten aika, sijainti tai kuvaileva teksti. Puutteellisia tietoja rajattiin pois analyysista.

- Sijaintitiedon epätarkkuus: Raporttien sijainnit perustuivat kaupunkien keskipisteisiin, mikä saattoi aiheuttaa virheellisiä tuloksia erityisesti kaupunkien läheisyydessä.

- Aikavyöhykeongelmat: Raporteissa ei ole ilmoitettu aikavyöhykkeitä ja ne arvioitiin sijaintitietojen perusteella. Tämä ja esimerkiksi kesäaikamuutokset ovat voineet aiheuttaa virheitä Event timeline -näkymässä. Tämä tuotiin käyttöliittymässä esiin sanallisesti.

- Raporttien määrä: Tiheämmin asutetuilla alueilla saattoi esiintyä enemmän raportteja. Tämä huomioitiin suhteuttamalla raporttien määrä väestöön.

- Klusterointiparametrit: DBSCAN-menetelmän parametrit vaikuttivat havaintoryhmien muodostumiseen. Parametrit valittiin useiden kokeilujen perusteella konsensusklusterointia käyttäen.

- Arkisten selitysten virheet: Ryhmälle annettu mahdollinen selitys oli suuntaa antava luokitus, ei varmistettu tieto siitä, että raportit koskivat arvioitua kohdetta.

- Analyysin tulosten tulkinta: Tulokset esitettiin mahdollisina havaintoryhminä, ei todisteina siitä, että raportit olisivat koskeneet keskenään samaa kohdetta.

- Analyysin toistettavuus: Projektin vaiheet dokumentoitiin siten, että analyysi voitiin ajaa uudelleen.