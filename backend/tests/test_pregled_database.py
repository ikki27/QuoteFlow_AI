"""US-14 pregled poslovanja na lokalni bazi: izolacija podjetij, samo izdani računi, znesek iz posnetka ponudbe (docs/specs/001-pregled-poslovanja)."""
import os
from decimal import Decimal

import pytest
from test_model_database import db, identities, as_user, catalog
from test_identity_database import api_client
from v3_quotes import env, call, new_project, accepted  # noqa: F401
from test_izvedba_database import one, in_izvedba
pytestmark = pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'), reason='Requires disposable local Supabase')
FAZE = ['pregled', 'ogled', 'ponudba', 'termin', 'izvedba', 'obracun', 'zakljucen']


def overview(client, company):
    r = client.get(f'/api/podjetja/{company}/pregled'); assert r.status_code == 200, r.text
    return r.json()


def phases(body): return {f['faza']: f['stevilo'] for f in body['faze']}
def amounts(body): return {k: Decimal(v) for k, v in body['racuni'].items()}
def total(db, q): return one(db, 'select sum(koncna_cena) as s from quoteflow.postavka_ponudbe where ponudba_id=%s', (q,))['s']
def issue(db, users, a, p): return call(db, users, 'owner_a', 'izdaj_racun', a, p, 'Ime Priimek', 'Maribor', one(db, 'select current_date+8 as d')['d'])


@pytest.fixture
def owner(env, api_client):
    client, selected = api_client; selected['name'] = 'owner_a'
    return client, selected, env


def test_faze_stejejo_samo_projekte_lastnega_podjetja(db, owner):
    client, _, (users, a, b, p, _) = owner
    new_project(db, users, a); new_project(db, users, b)
    expected = one(db, "select count(*) as n from quoteflow.projekt where podjetje_id=%s and faza='pregled'", (a,))['n']
    f = phases(overview(client, a))
    assert list(f) == FAZE and f['pregled'] == expected >= 2 and sum(f.values()) == expected


def test_osnutek_racuna_ni_vkljucen_izdan_in_placan_pa_sta_iz_posnetka_ponudbe(db, owner):
    client, _, (users, a, _, p, _) = owner
    q, _ = accepted(db, p)
    assert amounts(overview(client, a)) == {'izdani': 0, 'placani': 0, 'neplacani': 0}
    in_izvedba(db, p, finished=True); issue(db, users, a, p)
    znesek = total(db, q); assert znesek > 0
    body = overview(client, a)
    assert amounts(body) == {'izdani': znesek, 'placani': 0, 'neplacani': znesek} and phases(body)['obracun'] == 1
    call(db, users, 'owner_a', 'placaj_racun', a, p)
    body = overview(client, a)
    assert amounts(body) == {'izdani': znesek, 'placani': znesek, 'neplacani': 0} and phases(body)['zakljucen'] == 1


def test_drugo_podjetje_ne_vidi_racunov_in_tuj_pregled_je_403(db, owner):
    client, selected, (users, a, b, p, _) = owner
    accepted(db, p); in_izvedba(db, p, finished=True); issue(db, users, a, p)
    selected['name'] = 'owner_b'
    assert amounts(overview(client, b)) == {'izdani': 0, 'placani': 0, 'neplacani': 0}
    for who in ('owner_b', 'worker', 'customer', 'outsider'):
        selected['name'] = who
        assert client.get(f'/api/podjetja/{a}/pregled').status_code == 403, who
