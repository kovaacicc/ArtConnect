# 4. Arhitektura i oblikovanje

## 4.1 Strategija rješenja

Tablica navodi arhitekturne odluke koje najviše određuju ArtConnect, alternative koje smo razmatrali i cijenu koju plaćamo za odabrano rješenje.

| Odluka | Razmatrana alternativa | Projektno specifično obrazloženje i kompromis |
| ------ | ---------------------- | --------------------------------------------- |
| Web-klijent u pregledniku (React) i jedan Django REST API podijeljen na aplikacije `users`, `portfolio`, `opportunities` i `administration` | Zasebno postavljene usluge (mikroservisi) ili stranice koje generira sam Django | Umjetnik i organizator rade puno na jednom ekranu (filtriranje prilika, statusi prijava, obrasci s više koraka), pa ih klijent prikazuje bez ponovnog učitavanja stranice. Jedan backend s odvojenim aplikacijama tim može razviti i postaviti unutar semestra, a svaka aplikacija i dalje ima jasnu odgovornost (vidi 4.2). Kompromis: kvar backenda zaustavlja sve funkcionalnosti odjednom, a promjene API-ja moramo ručno uskladiti s klijentom. |
| Registracija i prijava isključivo putem Google OAuth 2.0 (django-allauth); uloga i podaci profila unose se nakon prve prijave | Vlastiti korisnički računi s e-poštom i lozinkom | NF-09 traži prijavu isključivo putem OAuth 2.0. Google već potvrđuje adresu e-pošte, pa ne čuvamo lozinke i ne šaljemo poruke za potvrdu računa. Isti račun omogućit će i planiranu integraciju s Google Calendarom (F-016), zato se OAuth tokeni spremaju. Kompromis: bez Google računa nije moguće koristiti platformu, a prijava ovisi o dostupnosti Googlea. |
| Prijava se pamti sesijskim kolačićem uz CSRF zaštitu (Django sesije) | JWT tokeni koje klijent sprema i šalje u zaglavlju svakog zahtjeva | Klijent i API dijele istu adresu iza nginxa, pa preglednik sam šalje kolačić koji JavaScript ne može pročitati, što smanjuje štetu od XSS-a (NF-03). Odjava odmah poništava sesiju na poslužitelju. Kompromis: svaki POST mora slati CSRF token, a lokalni razvoj traži proxy u Viteu kako bi klijent i API bili na istoj adresi. |
| Relacijska baza PostgreSQL | Dokumentno orijentirana baza | Podaci su međusobno povezani: korisnik ima profil umjetnika ili organizatora, umjetnik ima djela, prilika ima prijave, a prijava priložena djela. Strani ključevi i ograničenja (npr. jedinstveni OAuth identitet korisnika) čuvaju dosljednost tih veza. Kompromis: svaka promjena modela traži migraciju, a CI provjerava da su sve migracije dodane u repozitorij. |
| Cijeli sustav pokreće se u Docker Compose okruženju iza nginxa, koji poslužuje izgrađeni React i prosljeđuje `/api`, `/oauth` i `/admin` na Django (gunicorn) | Zasebni hosting klijenta i API-ja na različitim domenama (npr. Render) | Jedna domena znači da nema CORS-a ni kolačića između domena. Isto okruženje radi lokalno, u CI-ju (Selenium testovi) i na produkcijskom poslužitelju, gdje nginx s Let's Encrypt certifikatom osigurava HTTPS (NF-01). Nakon uspješnog CI-ja na grani `main` aplikacija se automatski postavlja. Kompromis: poslužitelj, certifikate i sigurnosne kopije održava sam tim, a jedan poslužitelj je jedna točka kvara. |

## 4.2 Gradivni blokovi i UML dijagram komponenata

Dijagram prikazuje logičku podjelu ArtConnecta na komponente, njihove veze i vanjske integracije.

**Dijagram komponenata:**

![Dijagram komponenata sustava ArtConnect](./assets/diagrams/4-1-artconnect-system-CMP.svg)

**Slika 4.1. Dijagram komponenata sustava ArtConnect**

**PlantUML izvor:** [izvor](./puml/4-1-artconnect-system-CMP.puml)

| Komponenta                           | Odgovornost                                                                                        | Razlog za ovu granicu                                                   |
| ------------------------------------ | -------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Web-klijent (React)                  | Prikazuje portfolije, prilike i prijave te prikuplja korisnikove unose.                            | Korisničko sučelje odvojeno je od poslovnih pravila i trajne pohrane.   |
| API                                  | Prima zahtjeve klijenta, provjerava prijavu i ovlasti te ih usmjerava na odgovarajući modul.       | Sučelje prema klijentu odvojeno je od obrade podataka.                  |
| Modul za korisnike i autentifikaciju | Registracija i prijava putem OAuth 2.0 te uloge umjetnika, organizatora i administratora.          | Autentifikacija i ovlasti na jednom su mjestu.                          |
| Modul za portfolije                  | Upravljanje portfoliom umjetnika i javni prikaz djela.                                             | Podaci o djelima imaju vlastitu odgovornost, neovisno o prilikama.      |
| Modul za prilike                     | Objava i upravljanje prilikama, pretraživanje te statusi prilika.                                  | Organizatorova strana objave odvojena je od umjetnikove strane prijave. |
| Modul za prijave                     | Prijava na priliku, praćenje statusa, dopune, odluke organizatora i dodavanje događaja u kalendar. | Životni ciklus prijave ima jasno mjesto odgovornosti.                   |
| Modul za administraciju i izvještaje | Upravljanje korisnicima, odobravanje organizatora, uklanjanje objavljenog sadržaja, upravljanje kategorijama i postavkama te statistika i mjesečni izvještaji. | Administrativne ovlasti odvojene su od uobičajenog rada korisnika.      |
| PostgreSQL                           | Trajna pohrana podataka aplikacije.                                                                | Smještena je unutar granice sustava, kao dio aplikacije.                |

## 4.3 Podaci i detaljno oblikovanje

### 4.3.1 ER dijagram i model podataka

Dijagram prikazuje važne pohranjene entitete platforme ArtConnect, njihove identifikatore i veze te dovoljno atributa za razumijevanje podataka aplikacije.

**ER dijagram:** ![ER dijagram podataka za ArtConnect](./assets/diagrams/4-2-artconnect-data-ERD.svg)

**Slika 4.2. ER dijagram podataka za ArtConnect**

**Izvor dijagrama:** [izvor](./puml/4-2-artconnect-data-ERD.puml)  
**Implementacija:** Entiteti su implementirani kao Django modeli u `models.py` datotekama pojedinih aplikacija:
- [users/models.py](../backend/users/models.py): `User`, `ArtistProfile`, `OrganizerProfile`
- [portfolio/models.py](../backend/portfolio/models.py): `Artwork`, `ArtworkFile`, `PastExhibition`,`ArtField`, `ArtistField`
- [opportunities/models.py](../backend/opportunities/models.py): `Opportunity`, `Application`, `ApplicationArtwork`, `ApplicationMaterial`, `CalendarEntry`
- [administration/models.py](../backend/administration/models.py): `SystemSetting`, `SearchCriterion`

### 4.3.2 Reprezentativni UML dijagram razreda

Dijagram prikazuje odgovornosti za uređivanje vlastitog portfolija, dodavanje djela i javni prikaz portfolija. Pravila o tome tko što smije raditi i što se prikazuje drugim korisnicima podijeljena su između komponenti Permission, View i Serializer.

**Dijagram razreda:** ![Dijagram razreda portfolija](./assets/diagrams/4-3-artconnect-portfolio-CD.svg)
**PlantUML izvor:** [izvor](./puml/4-3-artconnect-portfolio-CD.puml) 
**Referenca na kod pri završnom pregledu:** [views.py](../backend/portfolio/views.py), [serializers.py](../backend/portfolio/serializers.py), [permissions.py](../backend/portfolio/permissions.py), [models.py](../backend/portfolio/models.py), [users/models.py](../backend/users/models.py)

## 4.4 Ponašanje tijekom izvođenja

### 4.4.1 Reprezentativni UML sekvencijski dijagram

Dijagram prikazuje redoslijed poruka pri prijavi umjetnika na umjetničku priliku i odgovore sustava kada prijava nije moguća.

**Scenarij:** Prijava na priliku (UC-08)

**sekvencijski dijagram:**

![Sekvencijski dijagram prijave na priliku](./assets/diagrams/4-4-artconnect-application-submission-SD.svg)

**Slika 4.4. Sekvencijski dijagram prijave na priliku**

**PlantUML izvor:** [izvor](./puml/4-4-artconnect-application-submission-SD.puml)

**Opis dijagrama:** Umjetnik otvara obrazac za prijavu, odabire portfolio i po potrebi dodaje dodatne materijale. Zatim šalje prijavu, a web-klijent zahtjev prosljeđuje API-ju, koji ga predaje modulu za prijave. Modul provjerava je li prilika otvorena za prijave i je li rok istekao, a zatim sprema prijavu sa statusom „predana“ u bazu podataka. Umjetnik na kraju dobiva potvrdu s prikazom statusa prijave.

Dijagram prikazuje dvije alternative. Ako prilika nije otvorena ili je rok istekao, prijava se odbija i umjetnik dobiva poruku da prijava nije moguća. Ako pohrana ne uspije, sustav javlja pogrešku i ne prikazuje lažnu potvrdu o predaji.

### 4.4.2 Reprezentativni UML dijagram stanja

Dijagram prikazuje životni ciklus prijave umjetnika na priliku, od predaje do odluke organizatora.

**Vlasnik stanja i razlog odabira:** Vlasnik stanja je prijava umjetnika na priliku. Njezino stanje prepoznaje se po statusu koji vidi umjetnik (predana, u pregledu, potrebna dopuna, prihvaćena, odbijena). Prijelazi su važni jer određuju što umjetnik i organizator u kojem trenutku mogu napraviti.

**Dijagram stanja:**

![Dijagram stanja prijave na priliku](./assets/diagrams/4-5-artconnect-application-SM.svg)

**PlantUML izvor:** [izvor](./puml/4-5-artconnect-application-SM.puml)

**Opis dijagrama:** Prijava nastaje predajom umjetnika i ulazi u stanje „Predana“. Kad organizator započne pregled, prelazi u stanje „U pregledu“. Iz tog stanja organizator može zatražiti dopunu (prijava prelazi u „Potrebna dopuna“, a nakon što umjetnik dopunu dostavi, vraća se u „U pregledu“), prihvatiti prijavu ili je odbiti uz razlog odbijanja. „Prihvaćena“ i „Odbijena“ su završna stanja. Nakon prihvaćanja umjetnik može dodati događaj u osobni kalendar, ali to ne mijenja stanje prijave.

## 4.5 Zapisi arhitekturnih odluka

**Cilj:** Sačuvati razloge i obrazložiti odabrane važne arhitekturne odluke kada tablica u odjelku 4.1 nije dovoljna za očuvanje konteksta, razmatranih alternativa i prihvaćenih kompromisa.

Napišite nekoliko ADR-a samo za važne odluke čije obrazloženje, alternative i kompromis treba sačuvati. Ostale arhitekturne odluke dovoljno je zabilježiti u tablici.

**Detaljni zapis arhitekturne odluke (engl. Architecture Decision Record, ADR), kada odluka zahtijeva dodatno objašnjenje:**

### ADR-[ID]: [Naslov odluke]

| Polje                  | Zapis odluke                                                                            |
| ---------------------- | --------------------------------------------------------------------------------------- |
| Kontekst i cilj        | [Koji je arhitekturni problem učinio ovu odluku potrebnom?]                             |
| Kriteriji odluke       | [Što je timu stvarno bilo važno?]                                                       |
| Razmatrane alternative | [Realne mogućnosti koje je tim razmotrio, ukratko.]                                     |
| Odluka i obrazloženje  | [Odabrana mogućnost, zašto je odabrana i čega se tim odrekao.]                          |
| Status                 | [Predloženo, prihvaćeno ili zamijenjeno; ako je primjenjivo, poveznica na novu odluku.] |

ADR pišite samo za odluku čije će obrazloženje ostati važno i nakon promjene implementacije. Značajna promjena odluke može se zabilježiti novim ADR-om koji zamjenjuje stari; rutinski odabiri alata ne trebaju detaljne zapise. Promjene dogovorenog opsega pripadaju zahtjevima i njihovoj povijesti promjena; povratna informacija o zadatku ostaje uz odgovarajući zadatak.

<details>
<summary><strong>Odabir jednog poslužiteljskog sustava umjesto zasebno postavljenih usluga</strong></summary>

**Primjer — CrisisMap, ADR-01:**

| ID     | Datum          | Odluka                                     | Razmatrana alternativa                          | Obrazloženje i kompromis                                                                                                      | Status     |
| ------ | -------------- | ------------------------------------------ | ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ---------- |
| ADR-01 | [Datum odluke] | Jedan poslužiteljski API za obradu prijava | Zasebno postavljene usluge za prijave i resurse | Manji napor postavljanja i integracije za odobreni opseg; kvar poslužiteljskog sustava može utjecati na obje funkcionalnosti. | Prihvaćeno |

### ADR-01: Jedan poslužiteljski API za obradu prijava

| Polje                  | Zapis odluke                                                                                                                                                                                                   |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Kontekst i cilj        | Tim tijekom jednog semestra mora izraditi i javno postaviti prijavljivanje kriznih događaja i prikaz usmjeren na kartu.                                                                                        |
| Kriteriji odluke       | Tim može izraditi, integrirati, postaviti i objasniti rješenje; komponente i dalje imaju prepoznatljive odgovornosti.                                                                                          |
| Razmatrane alternative | **Jedan poslužiteljski sustav:** moduli dijele aplikaciju koja se postavlja kao cjelina. **Zasebne usluge:** svaka se može izvoditi neovisno, ali zahtijeva dodatni rad na integraciji i postavljanju.         |
| Odluka i obrazloženje  | Odabrati jedan poslužiteljski sustav s jasno odvojenim odgovornostima vezanim uz prijave. Time se smanjuje rad na postavljanju, uz prihvaćanje da kvar tog sustava može istodobno utjecati na rad s prijavama. |
| Status                 | Prihvaćeno.                                                                                                                                                                                                    |

**Analiza primjera:** Strategija rješenja navodi trenutačni pristup; ADR-01 čuva alternative i kriterije koji su do njega doveli. Dijagrami komponenata i razmještaja trebaju odražavati odabrani pristup kako se sustav razvija. Zaseban ADR koristan je za važnu odluku, a ne za svaki odabir alata.

</details>

## 4.6 Koncepti koji prožimaju sustav

**Cilj:** Prepoznati važan mehanizam ili pravilo oblikovanja koje se primjenjuje u više dijelova aplikacije, opisati gdje se planira primijeniti i ažurirati objašnjenje kako implementacija poprima konačan oblik. Uključite samo koncepte koji su važni za ovaj projekt.

| Aspekt | Mehanizam i mjesto primjene | Dokaz u završnoj implementaciji |
| ------ | --------------------------- | ------------------------------- |
|        |                             |                                 |

<details>
<summary><strong>Opis zajedničkog pravila kroz njegovu implementaciju</strong></summary>

**Primjer — CrisisMap:**

| Aspekt                                                 | Mehanizam i mjesto primjene                                                                                                                    | Referenca na kod ili konfiguraciju                                                                             |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Pravilo sustava: autorizacija moderiranja prijava      | Poslužiteljski sustav provjerava ovlasti moderatora prije odobravanja ili odbijanja prijave; gumb za prijavu u klijentu nije dovoljna zaštita. | Pri završnom pregledu pokažite provjeru ovlasti u poslužiteljskom sustavu i ispitivanje neovlaštenog pristupa. |
| Zajedničko implementacijsko pravilo: provjera lokacije | Granica podnošenja prijave odbija nedostajuće ili nevaljane koordinate prije pohrane prijave.                                                  | Pri završnom pregledu pokažite pravilo provjere i ispitivanje s nevaljanim koordinatama.                       |

**Analiza primjera:** Prvi redak opisuje zaštitu preko granice sustava; drugi pravilo zajedničko različitim putovima podnošenja prijave. Odaberite aspekte koji stvarno utječu na vaš projekt.

Obrasci poput Dependency Injection ili Repository pripadaju ovdje samo kada ih kod stvarno koristi i kada objašnjavaju zajedničko pravilo oblikovanja. Tvrdnja „sustav koristi autentikaciju” sama po sebi ne govori čitatelju gdje se provjera provodi niti što štiti. Sigurnost, bilježenje događaja i obrada pogrešaka ne trebaju svaki zaseban pododjeljak po zadanom pravilu.

</details>

## 4.7 Arhitekturni rizici i tehnički dug

**Cilj:** Navesti stvarne tehničke ili domenske rizike i svjesno prihvaćene kompromise oblikovanja, njihove posljedice i način na koji ih tim obrađuje.

**Tehnički rizici i dug**

| Rizik ili kompromis | Posljedica | Trenutačni pristup |
| ------------------- | ---------- | ------------------ |
|                     |            |                    |

**Poslovni ili domenski rizici, ako su značajni**

| Rizik | Posljedica | Trenutačni pristup |
| ----- | ---------- | ------------------ |
|       |            |                    |

<details>
<summary><strong>Prepoznavanje ograničenja bez izmišljanja produkcijske infrastrukture</strong></summary>

**Primjer — CrisisMap, tehnički rizici:**

| Rizik ili kompromis                                    | Posljedica                                                                     | Trenutačni pristup                                                                                         |
| ------------------------------------------------------ | ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| Jedna instanca aplikacije obrađuje podnošenje prijava. | Kvar smještaja aplikacije privremeno onemogućuje nove prijave.                 | Prihvaćeno u okviru projekta kolegija; tim ne tvrdi da postoji automatsko prebacivanje na pričuvni sustav. |
| Vanjske kartografske pločice nisu dostupne.            | Prikaz karte može prestati raditi iako su pohranjene prijave i dalje dostupne. | Objasnite korisniku vidljivu pogrešku ili alternativu koju implementirana aplikacija stvarno pruža.        |

**Primjer — CrisisMap, domenski rizik:** Čitatelji mogu neprovjerenu prijavu građanina zamijeniti za službeno upozorenje. Tim može u sučelju jasno razlikovati status provjere prijave i uputiti korisnike na službene izvore.

**Analiza primjera:** Prvi tehnički rizik prihvaća realistično ograničenje projekta kolegija; domenski se rizik odnosi na način na koji čitatelj tumači prijavu. Zabilježite ograničenje i realan odgovor koji pripadaju vašem projektu. Neostvarena obavezna funkcionalnost nije tehnički dug nego nedovršen opseg.

</details>

**Završna provjera:** Usporedite dijagrame komponenata, podataka, razreda, sekvencijski dijagram i dijagram stanja s implementiranim kodom, ponašanjem aplikacije i stvarnim razmještajem. Ažurirajte zastarjele opise oblikovanja i objasnite svaku važnu razliku koja ostaje; poveznice na odgovarajući kod ili ispitivanja korisne su kada odgovaraju na konkretno pitanje.
