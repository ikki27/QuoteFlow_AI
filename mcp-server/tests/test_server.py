"""MCP strežnik QuoteFlow: orodja, validacija vhodov, prijava agentnega računa in vir.

Backend in Supabase Auth sta nadomeščena s httpx.MockTransport; strežnik kličemo prek uradnega mcp.Client v procesu.
"""
import asyncio
import json
from uuid import uuid4

import httpx
import pytest
from mcp import Client

from quoteflow_mcp.client import ConfigError, QuoteFlowClient, Settings
from quoteflow_mcp.server import build_server

A, B, PROJEKT, PONUDBA, MATERIAL = (str(uuid4()) for _ in range(5))
SETTINGS = Settings('http://localhost:8000/api', 'agent@example.test', 'skrivno-geslo')


class Backend:
    """Lažni backend in Supabase Auth: beleži zahtevke, preverja žeton in vrne odgovore po poti."""
    def __init__(self, expire_once=False):
        self.requests: list[httpx.Request] = []
        self.logins = 0
        self.expire_once = expire_once
        self.stock = [{'material_id': MATERIAL, 'lokacija': 'Kombi', 'kolicina': '15.0000'}]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.host == 'sb.test':
            if json.loads(request.content) != {'email': 'agent@example.test', 'password': 'skrivno-geslo'}: return httpx.Response(400)
            self.logins += 1
            return httpx.Response(200, json={'access_token': f'token-{self.logins}'})
        path = request.url.path.removeprefix('/api')
        if path == '/config': return httpx.Response(200, json={'supabase_url': 'https://sb.test', 'supabase_publishable_key': 'sb_publishable_x'})
        if not request.headers.get('authorization', '').startswith('Bearer token-'): return httpx.Response(401)
        if self.expire_once:
            self.expire_once = False
            return httpx.Response(401, json={'detail': 'Seja ni več aktivna.'})
        if path.startswith(f'/podjetja/{B}/'): return httpx.Response(403, json={'detail': 'Potrebna je aktivna vloga mojstra pri izbranem podjetju.'})
        stock = f'/podjetja/{A}/materiali/{MATERIAL}/zaloga'
        if request.method == 'PUT' and path == stock:
            body = json.loads(request.content)
            self.stock = [s for s in self.stock if s['lokacija'] != body['lokacija']] + [{'material_id': MATERIAL, **body}]
            return httpx.Response(200, json={'status': 'ok'})
        routes = {
            '/me': {'vloge': [{'podjetje_id': None, 'vloga': 'stranka', 'naziv': None},
                              {'podjetje_id': A, 'vloga': 'mojster', 'naziv': 'Mojster Novak d.o.o.'}]},
            f'/podjetja/{A}/projekti': [project('Obnova kopalnice', 'ponudba'), project('Nov estrih', 'pregled')],
            f'/podjetja/{A}/projekti/{PROJEKT}/ponudbe': [{'id': PONUDBA, 'stevilka': 'P-2026-001', 'razlicica': 1, 'stanje': 'poslana',
                                                           'velja_do': '2027-01-05', 'neto': '540.00', 'ddv': '118.80', 'skupaj': '658.80'}],
            f'/podjetja/{A}/projekti/{PROJEKT}/ponudbe/{PONUDBA}/potrebe-materiala': {'ponudba_id': PONUDBA, 'materiali': [
                {'material_id': MATERIAL, 'naziv': 'Lepilo', 'enota': 'kg', 'potrebno': '60.0000', 'na_zalogi': '45.0000', 'primanjkljaj': '15.0000'}]},
            stock: self.stock,
        }
        return httpx.Response(200, json=routes[path]) if path in routes else httpx.Response(404, json={'detail': 'Zapis ni na voljo.'})

    def api_calls(self, method=None):
        return [r for r in self.requests if r.url.host != 'sb.test' and r.url.path != '/api/config' and method in (None, r.method)]


def project(naziv, faza):
    return {'id': PROJEKT, 'naziv': naziv, 'lokacija_izvedbe': 'Maribor', 'faza': faza, 'stranka_ime': 'Janez', 'stranka_priimek': 'Kranjc'}


def run(backend, action, settings=SETTINGS):
    server = build_server(lambda: QuoteFlowClient(settings, httpx.Client(transport=httpx.MockTransport(backend))))
    async def go():
        async with Client(server) as client: return await action(client)
    return asyncio.run(go())


def tool(backend, name, args=None): return run(backend, lambda c: c.call_tool(name, args or {}))
def text(result): return ' '.join(getattr(c, 'text', '') for c in result.content)
def data(result):
    assert not result.is_error, text(result)
    s = result.structured_content
    return s['result'] if set(s) == {'result'} else s


def test_strezik_ima_bralna_in_pisalno_orodje_z_opisom_in_shemo():
    tools = {t.name: t for t in run(Backend(), lambda c: c.list_tools()).tools}
    assert set(tools) == {'moja_podjetja', 'seznam_projektov', 'ponudbe_projekta', 'potrebe_po_materialu', 'nastavi_zalogo'}
    for t in tools.values(): assert len(t.description) > 40 and t.input_schema['type'] == 'object', t.name
    assert tools['potrebe_po_materialu'].annotations.read_only_hint and not tools['nastavi_zalogo'].annotations.read_only_hint
    schema = tools['nastavi_zalogo'].input_schema
    assert set(schema['required']) == {'podjetje_id', 'material_id', 'lokacija', 'kolicina'}
    assert schema['properties']['podjetje_id']['format'] == 'uuid' and schema['properties']['lokacija']['maxLength'] == 200


def test_prijavi_agentni_racun_in_vrne_samo_poslovne_vloge():
    backend = Backend()
    assert data(tool(backend, 'moja_podjetja')) == [{'podjetje_id': A, 'naziv': 'Mojster Novak d.o.o.', 'vloga': 'mojster'}]
    assert backend.logins == 1 and backend.api_calls()[0].headers['authorization'] == 'Bearer token-1'


def test_seznam_projektov_filtrira_po_fazi():
    assert [r['naziv'] for r in data(tool(Backend(), 'seznam_projektov', {'podjetje_id': A, 'faza': 'pregled'}))] == ['Nov estrih']


def test_ponudbe_in_potrebe_vrnejo_vrednosti_kot_jih_izracuna_backend():
    [q] = data(tool(Backend(), 'ponudbe_projekta', {'podjetje_id': A, 'projekt_id': PROJEKT}))
    assert (q['ponudba_id'], q['stanje'], q['skupaj']) == (PONUDBA, 'poslana', '658.80')
    body = data(tool(Backend(), 'potrebe_po_materialu', {'podjetje_id': A, 'projekt_id': PROJEKT, 'ponudba_id': PONUDBA}))
    assert body['materiali'][0]['primanjkljaj'] == '15.0000'


def test_nastavi_zalogo_poslje_kolicino_kot_decimalni_niz_in_vrne_novo_stanje():
    backend = Backend()
    body = data(tool(backend, 'nastavi_zalogo', {'podjetje_id': A, 'material_id': MATERIAL, 'lokacija': ' Kombi ', 'kolicina': 30}))
    [put] = backend.api_calls('PUT')
    assert json.loads(put.content) == {'lokacija': 'Kombi', 'kolicina': '30'}
    assert body['zaloga'] == [{'lokacija': 'Kombi', 'kolicina': '30'}]


@pytest.mark.parametrize('name, args', [
    ('seznam_projektov', {'podjetje_id': 'ni-uuid'}),
    ('seznam_projektov', {'podjetje_id': A, 'faza': 'koncano'}),
    ('nastavi_zalogo', {'podjetje_id': A, 'material_id': MATERIAL, 'lokacija': 'Kombi', 'kolicina': '-1'}),
    ('nastavi_zalogo', {'podjetje_id': A, 'material_id': MATERIAL, 'lokacija': 'Kombi', 'kolicina': '1.23456'}),
    ('nastavi_zalogo', {'podjetje_id': A, 'material_id': MATERIAL, 'lokacija': '   ', 'kolicina': '1'}),
    ('nastavi_zalogo', {'podjetje_id': A, 'material_id': MATERIAL, 'lokacija': 'Kombi'}),
])
def test_neveljaven_vhod_je_napaka_brez_klica_backenda(name, args):
    backend = Backend()
    result = tool(backend, name, args)
    assert result.is_error and backend.requests == [], text(result)


def test_napaka_backenda_pride_do_agenta_s_statusom_in_sporocilom():
    result = tool(Backend(), 'seznam_projektov', {'podjetje_id': B})
    assert result.is_error and '403: Potrebna je aktivna vloga mojstra' in text(result)


def test_potekla_seja_sprozi_eno_ponovno_prijavo():
    backend = Backend(expire_once=True)
    assert data(tool(backend, 'moja_podjetja'))
    assert backend.logins == 2 and len(backend.api_calls()) == 2


def test_napacno_geslo_je_jasna_napaka_brez_gesla_v_sporocilu():
    result = run(Backend(), lambda c: c.call_tool('moja_podjetja', {}), Settings(SETTINGS.api_url, 'agent@example.test', 'napacno'))
    assert result.is_error and 'Prijava agentnega računa ni uspela' in text(result) and 'napacno' not in text(result)


def test_poverilnice_se_preberejo_iz_okolja(monkeypatch):
    monkeypatch.delenv('QUOTEFLOW_AGENT_EMAIL', raising=False); monkeypatch.delenv('QUOTEFLOW_AGENT_PASSWORD', raising=False)
    with pytest.raises(ConfigError, match='QUOTEFLOW_AGENT_EMAIL'): Settings.from_env()
    monkeypatch.setenv('QUOTEFLOW_AGENT_EMAIL', 'agent@example.test'); monkeypatch.setenv('QUOTEFLOW_AGENT_PASSWORD', 'x')
    monkeypatch.setenv('QUOTEFLOW_API_URL', 'http://api.example.test/api')
    with pytest.raises(ConfigError, match='https'): Settings.from_env()
    monkeypatch.setenv('QUOTEFLOW_API_URL', 'https://api.example.test/api/')
    assert Settings.from_env() == Settings('https://api.example.test/api', 'agent@example.test', 'x')


def test_vir_opise_podatkovni_model_in_meje_agenta():
    async def go(c):
        return [str(r.uri) for r in (await c.list_resources()).resources], (await c.read_resource('quoteflow://podatkovni-model')).contents[0].text
    uris, model = run(Backend(), go)
    assert uris == ['quoteflow://podatkovni-model']
    assert 'formula A' in model and 'material_ponudbe' in model and 'Meje agenta' in model
