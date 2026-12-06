"""QuoteFlow MCP server: lets a coding agent use the application through the existing backend API.

Tools call existing endpoints only: access, tenant isolation and calculations stay on the backend. Inputs are validated
here too (UUIDs, phase, location, quantity), so an obviously wrong call never reaches the API.
"""
from collections.abc import Callable
from decimal import Decimal
from functools import cache
from importlib.resources import files
from typing import Annotated, Any, Literal
from uuid import UUID

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from .client import ApiError, ConfigError, QuoteFlowClient, Settings

Faza = Literal['pregled', 'ogled', 'ponudba', 'termin', 'izvedba', 'obracun', 'zakljucen']
PodjetjeId = Annotated[UUID, Field(description='ID podjetja (iz orodja moja_podjetja).')]
ProjektId = Annotated[UUID, Field(description='ID projekta (iz orodja seznam_projektov).')]
PonudbaId = Annotated[UUID, Field(description='ID ponudbe (iz orodja ponudbe_projekta).')]

READ = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

INSTRUCTIONS = '''QuoteFlow: projekti, ponudbe in zaloga materiala obrtnega podjetja.
Začni z moja_podjetja (ID podjetij, kjer je agent mojster). Kontekst je v viru quoteflow://podatkovni-model.
Količine in zneske navajaj točno tako, kot jih vrne strežnik. Pred pisanjem uporabniku povej, kaj boš spremenil.'''


def build_server(client_factory: Callable[[], QuoteFlowClient] | None = None) -> MCPServer:
    @cache
    def api() -> QuoteFlowClient:
        try: return (client_factory or (lambda: QuoteFlowClient(Settings.from_env())))()
        except ConfigError as e: raise ToolError(str(e)) from None

    def get(path: str) -> Any:
        try: return api().get(path)
        except ApiError as e: raise ToolError(str(e)) from None

    mcp = MCPServer('quoteflow', title='QuoteFlow AI', instructions=INSTRUCTIONS, version='0.1.0')

    @mcp.tool(annotations=READ)
    def moja_podjetja() -> list[dict[str, Any]]:
        """Podjetja, pri katerih ima agentni račun aktivno vlogo mojster ali delavec (ID, naziv, vloga).
        Prvi korak: vrne podjetje_id, ki ga potrebujejo ostala orodja."""
        return [{'podjetje_id': v['podjetje_id'], 'naziv': v['naziv'], 'vloga': v['vloga']}
                for v in get('/me')['vloge'] if v['vloga'] in ('mojster', 'delavec')]

    @mcp.tool(annotations=READ)
    def seznam_projektov(podjetje_id: PodjetjeId,
                         faza: Annotated[Faza | None, Field(description='Samo projekti v tej fazi; brez vrednosti vsi.')] = None
                         ) -> list[dict[str, Any]]:
        """Projekti podjetja (ID, naziv, lokacija, faza, stranka), najnovejši najprej. Potrebna je vloga mojstra."""
        return [{'projekt_id': r['id'], 'naziv': r['naziv'], 'lokacija_izvedbe': r['lokacija_izvedbe'], 'faza': r['faza'],
                 'stranka': f"{r['stranka_ime']} {r['stranka_priimek']}"}
                for r in get(f'/podjetja/{podjetje_id}/projekti') if faza is None or r['faza'] == faza]

    @mcp.tool(annotations=READ)
    def ponudbe_projekta(podjetje_id: PodjetjeId, projekt_id: ProjektId) -> list[dict[str, Any]]:
        """Različice ponudbe projekta s stanjem (osnutek, poslana, sprejeta, zavrnjena) in vsotami v EUR."""
        keys = ('stevilka', 'razlicica', 'stanje', 'velja_do', 'neto', 'ddv', 'skupaj')
        return [{'ponudba_id': r['id']} | {k: r[k] for k in keys}
                for r in get(f'/podjetja/{podjetje_id}/projekti/{projekt_id}/ponudbe')]

    @mcp.tool(annotations=READ)
    def potrebe_po_materialu(podjetje_id: PodjetjeId, projekt_id: ProjektId, ponudba_id: PonudbaId) -> dict[str, Any]:
        """Potrebe po materialu poslane, sprejete ali zavrnjene ponudbe (US-15): potrebna količina vsakega materiala,
        zaloga na vseh lokacijah podjetja in primanjkljaj. Za osnutek vrne 409. Ne rezervira zaloge."""
        return get(f'/podjetja/{podjetje_id}/projekti/{projekt_id}/ponudbe/{ponudba_id}/potrebe-materiala')

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=False))
    def nastavi_zalogo(podjetje_id: PodjetjeId,
                       material_id: Annotated[UUID, Field(description='ID materiala (iz potrebe_po_materialu).')],
                       lokacija: Annotated[str, Field(min_length=1, max_length=200, pattern=r'\S',
                                                      description='Lokacija zaloge, npr. "Kombi".')],
                       kolicina: Annotated[Decimal, Field(ge=0, le=Decimal(99999999999999), decimal_places=4,
                                                          description='Nova SKUPNA količina na lokaciji (ne prirastek), največ 4 decimalke.')]
                       ) -> dict[str, Any]:
        """Nastavi količino materiala na lokaciji (npr. po dobavi). Prepiše obstoječo količino na tej lokaciji;
        nova lokacija se ustvari. Vrne zalogo materiala na vseh lokacijah po spremembi."""
        path = f'/podjetja/{podjetje_id}/materiali/{material_id}/zaloga'
        try:
            api().put(path, {'lokacija': lokacija.strip(), 'kolicina': format(kolicina, 'f')})
        except ApiError as e: raise ToolError(str(e)) from None
        return {'material_id': str(material_id), 'zaloga': [{'lokacija': s['lokacija'], 'kolicina': s['kolicina']} for s in get(path)]}

    @mcp.resource('quoteflow://podatkovni-model', name='podatkovni-model', title='Podatkovni model QuoteFlow', mime_type='text/markdown',
                  description='Entitete, faze projekta, izračuni (formula A, potrebe po materialu) in meje agenta.')
    def podatkovni_model() -> str:
        return files('quoteflow_mcp').joinpath('resources', 'podatkovni-model.md').read_text(encoding='utf-8')

    return mcp


server = build_server()


def main() -> None:
    server.run('stdio')


if __name__ == '__main__':
    main()
