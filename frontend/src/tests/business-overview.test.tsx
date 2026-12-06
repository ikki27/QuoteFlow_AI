import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import type { SupabaseClient } from '@supabase/supabase-js';
import BusinessOverview from '../features/business/components/BusinessOverview';
import { api } from '../services/api';
vi.mock('../services/api', () => ({ api: vi.fn() }));
const mockedApi = vi.mocked(api);
const client = {} as SupabaseClient;
const overview = {
  faze: [['pregled', 2], ['ogled', 0], ['ponudba', 1], ['termin', 0], ['izvedba', 0], ['obracun', 1], ['zakljucen', 3]].map(([faza, stevilo]) => ({ faza, stevilo })),
  racuni: { izdani: '658.80', placani: '500.00', neplacani: '158.80' },
};
beforeEach(() => { vi.clearAllMocks(); mockedApi.mockResolvedValue(overview); });

describe('Pregled poslovanja (US-14)', () => {
  it('prebere pregled izbranega podjetja', async () => {
    render(<BusinessOverview client={client} companyId="a"/>);
    await screen.findByRole('heading', { name: 'Pregled poslovanja' });
    expect(mockedApi).toHaveBeenCalledWith(client, '/podjetja/a/pregled');
  });
  it('prikaže število projektov za vseh sedem faz, tudi ničle', async () => {
    render(<BusinessOverview client={client} companyId="a"/>);
    const phases = await screen.findByRole('list', { name: 'Projekti po fazah' });
    const items = phases.querySelectorAll('li');
    expect(items).toHaveLength(7);
    expect(items[0].textContent).toMatch(/Pregled\s*2/);
    expect(items[1].textContent).toMatch(/Ogled\s*0/);
    expect(items[6].textContent).toMatch(/Zaključen\s*3/);
  });
  it('prikaže izdane, plačane in neplačane račune v evrih, kot jih vrne strežnik', async () => {
    render(<BusinessOverview client={client} companyId="a"/>);
    expect((await screen.findByText('Izdani računi')).parentElement?.textContent).toMatch(/658,80\s?€/);
    expect(screen.getByText('Plačani').parentElement?.textContent).toMatch(/500,00\s?€/);
    expect(screen.getByText('Neplačani').parentElement?.textContent).toMatch(/158,80\s?€/);
  });
  it('ob napaki prikaže sporočilo namesto številk', async () => {
    mockedApi.mockRejectedValue(new Error('Potrebna je aktivna vloga mojstra pri izbranem podjetju.'));
    render(<BusinessOverview client={client} companyId="a"/>);
    expect((await screen.findByRole('alert')).textContent).toContain('Potrebna je aktivna vloga mojstra');
    expect(screen.queryByRole('list', { name: 'Projekti po fazah' })).toBeNull();
  });
  it('nepričakovan odgovor ne podre strani, ampak prikaže sporočilo', async () => {
    mockedApi.mockResolvedValue([]);
    render(<BusinessOverview client={client} companyId="a"/>);
    expect((await screen.findByRole('alert')).textContent).toContain('Pregled trenutno ni na voljo.');
  });
});
