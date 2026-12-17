
= Johtopäätökset

Aikamuoto: Kun katsotaan taaksepäin projektiin, käytetään imperfektiä (esim. "Projekti onnistui tavoitteessaan ..."). Kun tehdään päätelmiä tai annetaan suosituksia tulevaan, käytetään nykyhetkeä (esim. "Jatkokehitysideana suositellaan, että ...").

Kokoaa raportin keskeisen sisällön yhteen ja osoittaa selkeästi, kuinka alussa asetetut projektin tavoitteet on saavutettu.

Projektin tavoitteena oli kehittää sovellus, jolla voitaisiin tarkastella NUFORC:n UFO-havaintoraporteista koostuvasta datastamahdollisesti ilmeneviä havaintoaaltoja alueittain. Tavoitteena oli siis tuottaa analyysiputki, jonka tulokset voitaisiin esittää käyttöliittymässä. Lisäksi analyysiputken vaiheet tuli olla toteutettavissa uudelleen dokumentoidun ohjeistuksen avulla. 

Projekti onnistui tavoitteissaan, sillä analyysiputken tulos on tarkasteltavissa käyttöliittymässä. Havaintodata siivottiin, sijaintitietoja täytettiin ja havaintoja klusteroitiin DBSCAN-meenetelmällä. Havaintoryhmien muodostumista tarkasteltiin myös konsensusklusteroinnilla. Tulosten tarkastelu onnistuu NiceGUIlla toteutetussa käyttöliittymässä analyysiputken tuottamien parquet-tiedostojen pohjalta. Sekä analyysiputki, että käyttöliittymä toimivat testatessa odotetusti. 

Jatkokehitysideana suositellaan regressiomallia, joka arvioisi mahdollista seuraavan havainnon sijaintia ja tapahtuma-aikaa todennäköisyyden perusteella. Tämä voisi näkyä käyttöliittymässä "Spot them"-tyyppinesä näkymänä, jossa selvästi kerrottaisiin käyttäjälle, mistä on kyse. Tässä voisi mahdollisesti myös rajata aluetta ja aikaa. Luonnollisestikin kyseessä olisi vain leikkimielinen arvio, ei todellisuuden ennustaminen.