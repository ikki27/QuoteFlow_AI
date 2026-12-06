"""US-15 potrebe po materialu: potrebe iz posnetka ponudbe, zaloga lastnega podjetja, primanjkljaj (docs/specs/002-potrebe-po-materialu)."""
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from app.access import session_database
from app.auth import current_user
from app.main import app
from v3_support import COMPANY, M, ME, PROJECT, QUOTE, Fake, Seq, api  # noqa: F401

POTREBE = f'{M}/ponudbe/{QUOTE}/potrebe-materiala'
HEAD = {'id': QUOTE, 'stevilka': 'P-2026-0001', 'razlicica': 2, 'stanje': 'poslana'}
LEPILO, FUGA, PESEK = uuid4(), uuid4(), uuid4()


def need(material, naziv, potrebno, na_zalogi, primerljivo=True, lokacije=()):
    return {'material_id': material, 'sifra': naziv[:3].upper(), 'naziv': naziv, 'enota': 'kg', 'potrebno': Decimal(potrebno),
            'na_zalogi': Decimal(na_zalogi), 'primerljivo': primerljivo, 'lokacije': [{'lokacija': n, 'kolicina': k} for n, k in lokacije]}


def body(api, *needs, head=HEAD):
    r = api(Seq([head], list(needs))).get(POTREBE)
    assert r.status_code == 200, r.text
    return r.json()


def test_primanjkljaj_je_razlika_med_potrebno_kolicino_in_zalogo(api):
    lepilo = body(api, need(LEPILO, 'Lepilo', '60.0000', '45.0000', lokacije=[('Kombi', '15.0000'), ('Skladišče', '30.0000')]))['materiali'][0]
    assert (lepilo['potrebno'], lepilo['na_zalogi'], lepilo['primanjkljaj']) == ('60.0000', '45.0000', '15.0000')
    assert lepilo['lokacije'] == [{'lokacija': 'Kombi', 'kolicina': '15.0000'}, {'lokacija': 'Skladišče', 'kolicina': '30.0000'}]


def test_pri_zadostni_zalogi_je_primanjkljaj_nic_s_stirimi_decimalkami(api):
    assert body(api, need(FUGA, 'Fuga', '10.0000', '25.0000'))['materiali'][0]['primanjkljaj'] == '0.0000'


def test_razlicnih_enot_ne_primerja_in_ne_prikaze_zaloge(api):
    pesek = body(api, need(PESEK, 'Pesek', '3.0000', '40.0000', primerljivo=False, lokacije=[('Skladišče', '40.0000')]))['materiali'][0]
    assert pesek['primerljivo'] is False and pesek['na_zalogi'] is None and pesek['primanjkljaj'] is None and pesek['lokacije'] == []


def test_materiali_s_primanjkljajem_so_na_vrhu(api):
    rows = body(api, need(FUGA, 'Fuga', '10', '25'), need(PESEK, 'Pesek', '3', '0', primerljivo=False), need(LEPILO, 'Lepilo', '60', '45'))['materiali']
    assert [r['naziv'] for r in rows] == ['Lepilo', 'Fuga', 'Pesek']


def test_odgovor_navede_ponudbo_in_natancen_nabor_kljucev(api):
    b = body(api, need(LEPILO, 'Lepilo', '60', '45'))
    assert (b['ponudba_id'], b['stevilka'], b['razlicica']) == (str(QUOTE), 'P-2026-0001', 2)
    assert set(b) == {'ponudba_id', 'stevilka', 'razlicica', 'materiali'}
    assert set(b['materiali'][0]) == {'material_id', 'sifra', 'naziv', 'enota', 'potrebno', 'na_zalogi', 'primanjkljaj', 'primerljivo', 'lokacije'}


def test_ponudba_brez_materialov_vrne_prazen_seznam(api):
    assert body(api)['materiali'] == []


@pytest.mark.parametrize('stanje', ['sprejeta', 'zavrnjena'])
def test_potrebe_so_na_voljo_tudi_za_sprejeto_in_zavrnjeno_ponudbo(api, stanje):
    assert body(api, need(LEPILO, 'Lepilo', '1', '1'), head=HEAD | {'stanje': stanje})['materiali']


def test_osnutek_ponudbe_je_409_brez_izracuna(api):
    fake = Seq([HEAD | {'stanje': 'osnutek'}], [need(LEPILO, 'Lepilo', '1', '1')])
    r = api(fake).get(POTREBE)
    assert r.status_code == 409 and 'po pošiljanju' in r.json()['detail'] and len(fake.calls) == 1, r.text


def test_neobstojeca_ali_tuja_ponudba_je_404(api):
    fake = Seq([], [need(LEPILO, 'Lepilo', '1', '1')])
    r = api(fake).get(POTREBE)
    assert r.status_code == 404 and r.json()['detail'] == 'Zapis ni na voljo.' and len(fake.calls) == 1


def test_poizvedbi_sta_omejeni_na_podjetje_projekt_in_ponudbo_ter_uporabita_posnetek(api):
    fake = Seq([HEAD], []); api(fake).get(POTREBE)
    (head_sql, head_params), (sql, params) = fake.calls
    assert (COMPANY, PROJECT, QUOTE) == head_params
    assert COMPANY in params and QUOTE in params
    compact = sql.replace(' ', '')
    assert 'quoteflow.material_ponudbe' in sql and 'quoteflow.zaloga' in sql and 'podjetje_id=%s' in compact
    assert 'kolicina_na_enoto*l.izmera_skupaj*l.kolicina' in compact


def test_potrebe_samo_berejo(api):
    fake = Seq([HEAD], [need(LEPILO, 'Lepilo', '60', '45')]); api(fake).get(POTREBE)
    assert not fake.wrote() and not any(w in sql.lower() for sql, _ in fake.calls for w in ('insert ', 'update ', 'delete '))


def test_potrebe_nimajo_poti_za_pisanje(api):
    for m in ('post', 'put', 'patch', 'delete'): assert getattr(api(Seq([HEAD], [])), m)(POTREBE).status_code == 405


def test_brez_vloge_mojstra_pri_podjetju_je_403():
    fake = Fake([{'allowed': False}]); app.dependency_overrides[current_user] = lambda: ME; app.dependency_overrides[session_database] = lambda: fake
    try: r = TestClient(app, raise_server_exceptions=False).get(POTREBE)
    finally: app.dependency_overrides.clear()
    assert r.status_code == 403 and len(fake.calls) == 1 and fake.calls[0][1] == (COMPANY, 'mojster'), r.text
