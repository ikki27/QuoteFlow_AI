import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import type { SupabaseClient } from '@supabase/supabase-js';
import MaterialNeeds from '../features/quotes/components/MaterialNeeds';
import QuoteEditor from '../features/quotes/components/QuoteEditor';
import { api } from '../services/api';
vi.mock('../services/api', () => ({ api: vi.fn() }));
const mockedApi = vi.mocked(api);
const client = {} as SupabaseClient;
const P = '/podjetja/a/projekti/1/ponudbe';
const needs = {
  ponudba_id: 'q1', stevilka: 'P-2026-001', razlicica: 2,
  materiali: [
    { material_id: 'm1', sifra: 'LEP', naziv: 'Lepilo', enota: 'kg', potrebno: '60.0000', na_zalogi: '45.0000', primanjkljaj: '15.0000', primerljivo: true,
      lokacije: [{ lokacija: 'Kombi', kolicina: '15.0000' }, { lokacija: 'Skladišče', kolicina: '30.0000' }] },
    { material_id: 'm2', sifra: 'FUG', naziv: 'Fuga', enota: 'kg', potrebno: '10.0000', na_zalogi: '25.0000', primanjkljaj: '0.0000', primerljivo: true, lokacije: [] },
    { material_id: 'm3', sifra: 'PES', naziv: 'Pesek', enota: 'vreča', potrebno: '3.0000', na_zalogi: null, primanjkljaj: null, primerljivo: false, lokacije: [] },
  ],
};
beforeEach(() => { vi.clearAllMocks(); mockedApi.mockResolvedValue(needs); });
const open = () => render(<MaterialNeeds client={client} companyId="a" projectId="1" quoteId="q1"/>);
const row = async (name: string) => (await screen.findByRole('cell', { name: new RegExp(name) })).closest('tr')!;

describe('Potrebe po materialu (US-15)', () => {
  it('prebere potrebe izbrane ponudbe', async () => {
    open();
    await screen.findByRole('table', { name: /Potrebe po materialu/ });
    expect(mockedApi).toHaveBeenCalledWith(client, `${P}/q1/potrebe-materiala`);
  });
  it('prikaže potrebno količino, zalogo in primanjkljaj, kot jih vrne strežnik', async () => {
    open();
    const lepilo = await row('Lepilo');
    expect(lepilo.textContent).toMatch(/60\s?kg/);
    expect(lepilo.textContent).toMatch(/45\s?kg/);
    expect(within(lepilo).getByText(/Manjka 15\s?kg/)).toBeTruthy();
    expect(lepilo.textContent).toContain('Kombi');
  });
  it('pri zadostni zalogi pokaže, da je materiala dovolj', async () => {
    open();
    expect((await row('Fuga')).textContent).toContain('Dovolj');
  });
  it('različnih enot ne primerja', async () => {
    open();
    expect((await row('Pesek')).textContent).toContain('Ni primerljivo');
  });
  it('povzame število materialov s primanjkljajem', async () => {
    open();
    expect((await screen.findByText(/primanjkljaj pri 1 od 3 materialov/i))).toBeTruthy();
  });
  it('ponudba brez materialov pokaže sporočilo', async () => {
    mockedApi.mockResolvedValue({ ...needs, materiali: [] });
    open();
    expect(await screen.findByText('Ponudba nima materialov.')).toBeTruthy();
  });
  it('ob napaki ali nepričakovanem odgovoru prikaže sporočilo namesto tabele', async () => {
    mockedApi.mockResolvedValue([]);
    open();
    expect((await screen.findByRole('alert')).textContent).toContain('Potrebe po materialu trenutno niso na voljo.');
    expect(screen.queryByRole('table')).toBeNull();
  });
});

describe('Potrebe v ponudbi', () => {
  const summary = { id: 'q1', stevilka: 'P-2026-001', razlicica: 1, poslano_ob: null, odgovorjeno_ob: null, velja_do: '2099-12-31', nadomescena: false, neto: '0.00', ddv: '0.00', skupaj: '0.00' };
  const quote = (stanje: string) => mockedApi.mockImplementation(async (_c, path) => {
    if (path === P) return [{ ...summary, stanje }];
    if (path === `${P}/q1`) return { ...summary, stanje, postavke: [], ddv_po_stopnjah: [] };
    if (path === `${P}/q1/potrebe-materiala`) return needs;
    return [];
  });
  it('poslana ponudba prikaže potrebe po materialu', async () => {
    quote('poslana');
    render(<QuoteEditor client={client} companyId="a" projectId="1"/>);
    expect(await screen.findByRole('heading', { name: 'Potrebe po materialu' })).toBeTruthy();
  });
  it('osnutek potreb ne prikaže in jih ne bere', async () => {
    quote('osnutek');
    render(<QuoteEditor client={client} companyId="a" projectId="1"/>);
    await screen.findByRole('heading', { name: /P-2026-001/ });
    expect(screen.queryByRole('heading', { name: 'Potrebe po materialu' })).toBeNull();
    expect(mockedApi).not.toHaveBeenCalledWith(client, `${P}/q1/potrebe-materiala`);
  });
});
