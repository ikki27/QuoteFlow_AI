"""US-15 potrebe po materialu: materialni posnetek ponudbe proti zalogi lastnega podjetja (samo branje, samo mojster).

Ne rezervira in ne zmanjšuje zaloge; enot ne pretvarja (docs/specs/002-potrebe-po-materialu).
"""
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.access import company_member

router = APIRouter(prefix='/podjetja/{company_id}')
master = company_member('mojster')

HEAD = '''select pn.id,pn.stevilka,pn.razlicica,pn.stanje from quoteflow.ponudba pn join quoteflow.projekt pr on pr.id=pn.projekt_id
    where pr.podjetje_id=%s and pr.id=%s and pn.id=%s'''

# Potreba po postavki = kolicina_na_enoto*izmera_skupaj*kolicina (enako kot kolicina_skupaj v ponudbe.py), seštevek po materialu in enoti
# posnetka. Zaloga samo za materiale podjetja; primerljivo le, če je trenutna enota materiala enaka enoti v posnetku.
NEEDS = '''with potrebe as (
    select m.material_id,m.enota,min(m.naziv) as naziv,sum(round(m.kolicina_na_enoto*l.izmera_skupaj*l.kolicina,4)) as potrebno
    from quoteflow.material_ponudbe m join quoteflow.postavka_ponudbe l on l.id=m.postavka_ponudbe_id
    join quoteflow.ponudba pn on pn.id=l.ponudba_id join quoteflow.projekt pr on pr.id=pn.projekt_id
    where pr.podjetje_id=%s and pn.id=%s group by m.material_id,m.enota)
  select p.material_id,mat.sifra,p.naziv,p.enota,p.potrebno,coalesce(mat.enota=p.enota,false) as primerljivo,
    coalesce(z.na_zalogi,0) as na_zalogi,coalesce(z.lokacije,'[]'::jsonb) as lokacije
  from potrebe p
  left join (quoteflow.material mat join quoteflow.vrsta_materiala v on v.id=mat.vrsta_materiala_id and v.podjetje_id=%s) on mat.id=p.material_id
  left join lateral (select sum(s.kolicina) as na_zalogi,
      jsonb_agg(jsonb_build_object('lokacija',s.lokacija,'kolicina',s.kolicina::text) order by s.lokacija) as lokacije
    from quoteflow.zaloga s where s.material_id=mat.id) z on true
  order by p.naziv,p.material_id'''

class Lokacija(BaseModel):
    lokacija: str
    kolicina: Decimal

class Potreba(BaseModel):
    material_id: UUID
    sifra: str | None
    naziv: str
    enota: str
    potrebno: Decimal
    na_zalogi: Decimal | None
    primanjkljaj: Decimal | None
    primerljivo: bool
    lokacije: list[Lokacija]

class Potrebe(BaseModel):
    ponudba_id: UUID
    stevilka: str
    razlicica: int
    materiali: list[Potreba]

def compare(row):
    if not row['primerljivo']: return row | {'na_zalogi': None, 'primanjkljaj': None, 'lokacije': []}
    return row | {'primanjkljaj': max(row['potrebno'] - row['na_zalogi'], Decimal(0)).quantize(Decimal('0.0001'))}

@router.get('/projekti/{projekt_id}/ponudbe/{ponudba_id}/potrebe-materiala', response_model=Potrebe)
def material_needs(company_id: UUID, projekt_id: UUID, ponudba_id: UUID, db=Depends(master)):
    quote = db.execute(HEAD, (company_id, projekt_id, ponudba_id)).fetchone()
    if not quote: raise HTTPException(404, 'Zapis ni na voljo.')
    if quote['stanje'] == 'osnutek': raise HTTPException(409, 'Potrebe po materialu so na voljo po pošiljanju ponudbe.')
    rows = [compare(r) for r in db.execute(NEEDS, (company_id, ponudba_id, company_id)).fetchall()]
    rows.sort(key=lambda r: not (r['primanjkljaj'] or 0) > 0)  # stabilno: najprej primanjkljaji, sicer po nazivu iz SQL
    return {'ponudba_id': quote['id'], 'stevilka': quote['stevilka'], 'razlicica': quote['razlicica'], 'materiali': rows}
