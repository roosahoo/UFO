#import "@preview/kamk-thesis:0.0.4" as template

// Single source of truth for the thesis language; reused by every render-* call below.
#let language = "fi"

#show: template.frontmatter.with(
  // Perustiedot
  authors: ("Muksinova Takhmina, Hamula Roosa, Salmi Leevi, Havukainen Laura",),
  date: datetime.today(),
  language: "fi",
  cover-image: image("cover.png", alt: "Kuvassa 3D-visualisoitu maapallo, jossa Yhdysvaltojen kartan päällä näkyy alien-emojeita."), 


  // Suomenkieliset tiedot
  title: "UFO Spotter -sovellus UFO-havaintojen tarkasteluun",
  degree-title: "ICT-insinööri (AMK)",
  degree-programme: "Tietotekniikka",
  keywords-fi: ("koneoppiminen", "klusterointi", "NiceGUI"),
  abstract-fi: [
    Projektissa kehitettiin sovellus, jonka avulla voitiin tarkastella NUFORC:n datan UFO-havaintoja alueittain. Datasta etsittiin mahdollisia havaintoaaltoja, eli ajallisesti ja alueellisesti lähekkäin sijoittuvia havaintoja. Havaintoaallot muodostettiin klusteroimalla DBSCAN-menetelmää käyttäen. 
  ],

  // Englanninkieliset tiedot
  title-en: "UFO Spotter application for examining UFO sightings",
  degree-title-en: "ICT Engineer (Bachelor's degree)",
  degree-programme-en: "Information and Communication Technology",
  keywords-en: ("machine learning", "clustering", "NiceGUI"),
  abstract-en: [
    The project involved the development of an application for regionally examining UFO sightings from NUFORC data. The data was analyzed to identify potential sighting waves, which are sightings that occur close together in time and space. These sighting waves were formed by clustering using the DBSCAN method.
  ],

  // Alkusanat (valinnainen)
  foreword: [
    Kiitokset Janille ja Mikolle, ohjaajillemme, jotka antoivat meille arvokkaita vinkkejä ja kehitysideoita projektin aikana.
  ],

)

#include "chapters/johdanto.typ"
#include "chapters/projektisuunnitelma.typ"
#include "chapters/artefakti.typ"
#include "chapters/arviointi.typ"
#include "chapters/pohdinta.typ"
#include "chapters/johtopäätökset.typ"

#template.render-ai-usage(
  language: "fi",
  tools: [ChatGPT, GitHub Copilot, Claude],
  usage: [Tiimi käytti tekoälyä eri tavoin tarpeen mukaan projektin aikana niin ideoiden ja menetelmien etsinnässä ja arvioinnissa kuin koodin kirjoittamisen tukena. Eri jäsenet käyttivät tekoälyä eri verran.],
  place-date: [17.12.2026],
  author: [Tiimi 10],
)

#template.render-bibliography(
  language: "fi",
  source: path("references.bib"),
  cover_image_source: "Screeshot from the application built in the project", 
)
