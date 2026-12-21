# Testni podaci (seeds)

Skripte koje pune lokalnu bazu lažnim podacima za razvoj i ručno testiranje. Svaka vrsta podataka ima svoju datoteku.

| Skripta | Što dodaje |
| --- | --- |
| [opportunities.py](opportunities.py) | Lažnog organizatora i 6 prilika (4 otvorene, 1 zatvorena, 1 u pripremi) |

## Pokretanje

Dok aplikacija radi, iz korijena repozitorija:

```bash
docker compose -f docker-compose-dev.yaml exec backend python3 -m seeds.<ime>
```

`<ime>` je naziv datoteke bez `.py`, npr. `seeds.opportunities`.

Mapa `seeds/` dostupna je samo u razvojnom okruženju (`docker-compose-dev.yaml`), pa se skripte ne mogu pokrenuti u produkcijskom kontejneru.

## Dodavanje novih podataka

1. Napraviti datoteku `seeds/<ime>.py` s funkcijom `run()` i na dnu dodati:
   ```python
   if __name__ == "__main__":
       run()
   ```
2. Prije stvaranja provjeriti postoji li podatak već u bazi, tako da se skripta može pokrenuti više puta bez duplikata.
3. Koristiti samo izmišljene podatke, a za e-poštu domenu `example.com`.
4. Dodati skriptu u tablicu iznad.

Podaci koji trebaju i u produkciji (npr. područja umjetnosti) ne idu ovdje, nego u migraciju.
