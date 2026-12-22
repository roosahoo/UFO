= Arviointi

== Arvioinnin tavoitteet ja menetelmät 

Arvioinnissa tarkasteltiin, täyttyivätkö projektisuunnitelmassa määritetyt vaatimukset. Arvioinnissa tarkasteltiin näin ollen aineiston käsittelyä, ryhmittelyn toimivuutta, tulosten esittämistä käyttöliittymässä sekä analyysiputken uudelleenajettavuutta.

== Aineiston arviointi

Aineiston käsittelyä arvioitiin suorittamalla notebookit dokumentoidussa järjestyksessä. Tästä tuloksena odotettiin asianmukaisia parquet-tiedostoja, jotka myöhemmin olivat käytössä käyttöliittymässä. Parquet-tiedostot onnistuttiin tuottamaan ilman virheellisiä rivimääriä tai yhteensopivuusongelmia. Geokoodaus tarkastettiin vertaamalla tuotettuja koordinaatteja alkuperäisiin kaupunkien koordinaatteihin. Geokoodaus onnistui odotetusti, ja paikannetut havainnot siirtyivät osaksi analyysia.

== Havaintojen ryhmittelyn arviointi

DBSCAN-klusterointia arvioitiin EPS, KM_PER_DAY ja MIN_SAMPLES -parametrien herkkyyden avulla. Lisäksi käytettiin permutaatiokokeita, tutkiaksemme klusteroinnin tulosten muuttumista, kun havaintojen raporttiajat sekoitettiin. Kävi ilmi, että klusterointitulokset olivat herkkiä muuttumaan aikajärjestyksen muuttuessa. 

Havaintoalueiden muodostumista arvioitiin myös konsensusklusteroinnilla, jossa parametrimuutosten avulla tarkasteltiin sitä, mitkä havainnot sijoittuivat useasti samoihin klustereihin. Näin voitiin tunnistaa havainnot, joiden kuuluminen ryhmään oli epävakaata. Karsinta tallennettiin erillisiin tiedostoihin, eikä se vaikuta käyttöliittymässä näytettäviin aaltoihin.

== Käyttöliittymän arviointi

Käyttöliittymää arvioitiin valitsemalla eri osavaltioita ja hakualueita sekä muuttamalla tarkasteltavaa aikaväliä, havaintojen vähimmäismäärää ja klusterityyppien lukumäärää. Lisäksi arvioitiin visuaalista esitystä piilottamalla havainnot, joille oli annettu arkinen selitys. Tarkistimme myös, että kartta, tapahtumalista ja raportit vastasivat suodattimia. Arvioimme myös sitä, että epävarmuustekijät näyttäytyivät käyttöliittymässä riittävän selkeästi, ettei käyttäjä luulisi käyttöliittymän esittämien tulosten olevan todisteita siitä, että raportit koskisivat samaa kohdetta.

== Epävarmuuksien arviointi

Epävarmuutta lisäsi se, että havaintojen sijainti perustui kaupunkien keskipisteisiin. Tästä syystä mahdollisesti lähelle kaupunkia raportoidut havainnot ovat voineet hajautua eri klustereihin. Aineistoon kuului myös virheellisiä tai puutteellisia raportteja, jotka jouduttiin jättämään pois analyysistä. 

Myös havaintojen määrän aiheuttama epävarmuus huomioitiin suunnittelemalla raporttien määrän suhteuttaminen 100 000 asukasta kohden. Mahdolliset havaintoryhmien arkiset selitykset olivat suuntaa antavia, eivät varmistettua tietoa. Tämä on myöskin otettu huomioon epävarmuuden arvioinnissa siten, että tiedostettiin etteivät raportit välttämättä koskeneet samaa kohdetta, vaikka ne muodostivatkin klusterin.

== Toistettavuuden arviointi

Toistettavuutta arvioitiin siten, että analyysiputki ajettiin dokumentoidun ohjeistuksen mukaisesti. Analyysiputki toimi odotetusti, sillä tuotoksena siitä saatiin odotetut parquet-tiedostot. 