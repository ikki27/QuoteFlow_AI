import { useEffect, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import ActionAlert from '../../../components/ActionAlert';
import { money } from '../../../utils/format';
import { phases } from '../../projects/types';
import { getOverview } from '../api';
import type { BusinessOverview as Overview } from '../types';

// US-14: projects per phase and issued invoice totals; all numbers come from the backend.
export default function BusinessOverview({ client, companyId }: { client: SupabaseClient; companyId: string }) {
 const [data, setData] = useState<Overview | null>(null);
 const [error, setError] = useState('');
 useEffect(() => {
  let current = true;
  getOverview(client, companyId)
   .then(d => { if (!Array.isArray(d?.faze) || !d.racuni) throw new Error('Pregled trenutno ni na voljo.'); return d; })
   .then(d => { if (current) { setData(d); setError(''); } }, (e: Error) => { if (current) setError(e.message); });
  return () => { current = false; };
 }, [client, companyId]);
 const label = (id: string) => phases.find(([key]) => key === id)?.[1] ?? id;
 return <section className="panel business-overview">
  <h2>Pregled poslovanja</h2>
  {error ? <ActionAlert>{error}</ActionAlert> : !data ? <p className="muted">Nalaganje …</p> : <>
   <ul className="phase-counts" aria-label="Projekti po fazah">{data.faze.map(f => <li key={f.faza}><span className="muted">{label(f.faza)}</span> <strong>{f.stevilo}</strong></li>)}</ul>
   <dl className="invoice-totals">
    <div><dt>Izdani računi</dt><dd>{money(data.racuni.izdani)}</dd></div>
    <div><dt>Plačani</dt><dd>{money(data.racuni.placani)}</dd></div>
    <div><dt>Neplačani</dt><dd>{money(data.racuni.neplacani)}</dd></div>
   </dl>
  </>}
 </section>;
}
