"""US-15 potrebe po materialu na lokalni bazi: posnetek ponudbe, seštevek istega materiala, zaloga lastnega podjetja (docs/specs/002-potrebe-po-materialu)."""
import os
from decimal import Decimal as D

import pytest
from test_model_database import db, identities, as_user, catalog  # noqa: F401
from test_identity_database import api_client  # noqa: F401
from v3_quotes import env, as_owner, raw_quote, send  # noqa: F401
pytestmark = pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='Requires disposable local Supabase')


def work_type(db, company, material, per_unit):
    """Vrsta dela brez dela, ki porabi `per_unit` kg materiala na m²."""
    v = db.execute("insert into quoteflow.vrsta_dela(podjetje_id,naziv,opis,urna_postavka,stevilo_ur,stevilo_delavcev) values(%s,'Lepljenje','',0,0,1) returning id",
                   (company,)).fetchone()['id']
    db.execute('insert into quoteflow.material_vrste_dela(vrsta_dela_id,material_id,kolicina_na_enoto) values(%s,%s,%s)', (v, material, per_unit))
    return v


def item(db, company, project, vrsta, dolzina, visina):
    it = as_owner(db, company, 'shrani_postavko_projekta', podjetje=company, projekt=project, postavka=None, vrsta_dela=vrsta, naziv='Ploščice', opis='',
                  enota='m2', cena=D(10), kolicina=D(1), popust=D(0), stopnja_ddv=D('0.22'), urna_postavka=D(0), stevilo_ur=D(0), stevilo_delavcev=1)['id']
    as_owner(db, company, 'shrani_izmero', podjetje=company, projekt=project, postavka=it, izmera=None, odstej=False, kosi=D(1), dolzina=D(dolzina), visina=D(visina), sirina=None)


def stock(db, material, **where):
    for place, amount in where.items(): db.execute('insert into quoteflow.zaloga values(%s,%s,%s)', (material, place, amount))


@pytest.fixture
def owner(env, api_client):
    client, selected = api_client; selected['name'] = 'owner_a'
    return client, selected, env


def needs(client, company, project, quote, status=200):
    r = client.get(f'/api/podjetja/{company}/projekti/{project}/ponudbe/{quote}/potrebe-materiala')
    assert r.status_code == status, r.text
    return r.json()


def test_20_m2_po_3_kg_je_60_kg_in_ob_45_kg_zaloge_15_kg_primanjkljaja(db, owner):
    client, _, (users, a, _, p, catalog) = owner
    material = catalog[0][1]
    item(db, a, p, work_type(db, a, material, 3), 5, 4)
    stock(db, material, Skladisce=30, Kombi=15)
    q = raw_quote(db, p, lines=0); send(db, users, a, q)
    [row] = needs(client, a, p, q)['materiali']
    assert (D(row['potrebno']), D(row['na_zalogi']), D(row['primanjkljaj'])) == (60, 45, 15)
    assert row['primerljivo'] and row['enota'] == 'kg' and [x['lokacija'] for x in row['lokacije']] == ['Kombi', 'Skladisce']


def test_isti_material_iz_vec_postavk_se_sesteje_in_ostane_nespremenjen_po_spremembi_sestave(db, owner):
    client, _, (users, a, _, p, catalog) = owner
    material = catalog[0][1]
    vrsta = work_type(db, a, material, 3)
    item(db, a, p, vrsta, 5, 4); item(db, a, p, vrsta, 2, 5)
    stock(db, material, Skladisce=100)
    q = raw_quote(db, p, lines=0); send(db, users, a, q)
    [row] = needs(client, a, p, q)['materiali']
    assert D(row['potrebno']) == 90 and D(row['primanjkljaj']) == 0
    db.execute('update quoteflow.material_vrste_dela set kolicina_na_enoto=10 where vrsta_dela_id=%s', (vrsta,))
    assert D(needs(client, a, p, q)['materiali'][0]['potrebno']) == 90
    assert D(db.execute('select sum(kolicina) as s from quoteflow.zaloga where material_id=%s', (material,)).fetchone()['s']) == 100, 'zaloga ostane nespremenjena'


def test_osnutek_je_409_tuja_ponudba_404_in_brez_vloge_mojstra_403(db, owner):
    client, selected, (users, a, b, p, catalog) = owner
    item(db, a, p, work_type(db, a, catalog[0][1], 3), 5, 4)
    stock(db, catalog[1][1], Drugje=1000)  # zaloga podjetja B ne šteje
    q = raw_quote(db, p, lines=0)
    needs(client, a, p, q, 409)
    send(db, users, a, q)
    assert D(needs(client, a, p, q)['materiali'][0]['na_zalogi']) == 0
    selected['name'] = 'owner_b'
    needs(client, b, p, q, 404)
    for who in ('owner_b', 'worker', 'customer', 'outsider'):
        selected['name'] = who
        needs(client, a, p, q, 403)
