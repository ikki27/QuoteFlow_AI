"""US-14 pregled poslovanja: projekti po fazah in vsote izdanih računov lastnega podjetja (docs/specs/001-pregled-poslovanja)."""
from decimal import Decimal

from fastapi.testclient import TestClient
from app.access import session_database
from app.auth import current_user
from app.main import app
from v3_support import C, COMPANY, ME, Fake, api

PREGLED = f'{C}/pregled'
FAZE = ['pregled', 'ogled', 'ponudba', 'termin', 'izvedba', 'obracun', 'zakljucen']
ROW = {'faze': {'ponudba': 2, 'zakljucen': 1}, 'izdani': Decimal('658.80'), 'placani': Decimal('500.00')}


def test_pregled_vrne_vseh_sedem_faz_v_vrstnem_redu_in_manjkajoce_z_nic(api):
    r = api(Fake([ROW])).get(PREGLED)
    assert r.status_code == 200, r.text
    assert r.json()['faze'] == [{'faza': f, 'stevilo': {'ponudba': 2, 'zakljucen': 1}.get(f, 0)} for f in FAZE]


def test_placani_in_neplacani_sta_skupaj_enaka_izdanim(api):
    racuni = api(Fake([ROW])).get(PREGLED).json()['racuni']
    assert racuni == {'izdani': '658.80', 'placani': '500.00', 'neplacani': '158.80'}
    assert Decimal(racuni['placani']) + Decimal(racuni['neplacani']) == Decimal(racuni['izdani'])


def test_podjetje_brez_projektov_in_racunov_ima_same_nicle(api):
    body = api(Fake([{'faze': None, 'izdani': None, 'placani': None}])).get(PREGLED).json()
    assert all(f['stevilo'] == 0 for f in body['faze']) and len(body['faze']) == 7
    assert {k: Decimal(v) for k, v in body['racuni'].items()} == {'izdani': 0, 'placani': 0, 'neplacani': 0}


def test_poizvedba_je_omejena_na_podjetje_in_samo_izdane_racune_iz_posnetka(api):
    fake = Fake([ROW]); api(fake).get(PREGLED)
    sql, params = fake.calls[-1]
    assert COMPANY in params
    assert "stanje_dokumenta='izdan'" in sql.replace(' ', '') and 'postavka_ponudbe' in sql and 'koncna_cena' in sql and 'placano_ob' in sql


def test_pregled_samo_bere_in_ne_klice_funkcij_za_pisanje(api):
    fake = Fake([ROW]); api(fake).get(PREGLED)
    assert not fake.wrote()


def test_pregled_nima_poti_za_pisanje(api):
    for m in ('post', 'put', 'patch', 'delete'): assert getattr(api(Fake([ROW])), m)(PREGLED).status_code == 405


def test_delavec_stranka_in_mojster_drugega_podjetja_dobijo_403():
    fake = Fake([{'allowed': False}]); app.dependency_overrides[current_user] = lambda: ME; app.dependency_overrides[session_database] = lambda: fake
    try: r = TestClient(app, raise_server_exceptions=False).get(PREGLED)
    finally: app.dependency_overrides.clear()
    assert r.status_code == 403 and len(fake.calls) == 1 and fake.calls[0][1] == (COMPANY, 'mojster'), r.text
