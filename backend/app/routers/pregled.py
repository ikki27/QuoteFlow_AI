"""US-14 pregled poslovanja: projekti po fazah in vsote izdanih računov podjetja (samo branje, samo mojster)."""
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.access import company_member

router = APIRouter(prefix='/podjetja/{company_id}')
master = company_member('mojster')

FAZE = ('pregled', 'ogled', 'ponudba', 'termin', 'izvedba', 'obracun', 'zakljucen')

# Znesek računa je vsota posnetka sprejete ponudbe; osnutki računov niso vključeni.
SQL = '''select
    (select jsonb_object_agg(f.faza, f.stevilo) from (select faza, count(*) as stevilo from quoteflow.projekt
      where podjetje_id=%s group by faza) f) as faze,
    sum(l.koncna_cena) as izdani,
    sum(l.koncna_cena) filter (where r.placano_ob is not null) as placani
  from quoteflow.racun r
  join quoteflow.ponudba q on q.id=r.ponudba_id
  join quoteflow.projekt p on p.id=q.projekt_id
  join quoteflow.postavka_ponudbe l on l.ponudba_id=q.id
  where p.podjetje_id=%s and r.stanje_dokumenta='izdan' '''

class Faza(BaseModel):
    faza: str
    stevilo: int

class Racuni(BaseModel):
    izdani: Decimal
    placani: Decimal
    neplacani: Decimal

class Pregled(BaseModel):
    faze: list[Faza]
    racuni: Racuni

@router.get('/pregled', response_model=Pregled)
def business_overview(company_id: UUID, db=Depends(master)):
    row = db.execute(SQL, (company_id, company_id)).fetchone()
    counts = row['faze'] or {}
    izdani, placani = row['izdani'] or Decimal(0), row['placani'] or Decimal(0)
    return {'faze': [{'faza': f, 'stevilo': counts.get(f, 0)} for f in FAZE],
            'racuni': {'izdani': izdani, 'placani': placani, 'neplacani': izdani - placani}}
