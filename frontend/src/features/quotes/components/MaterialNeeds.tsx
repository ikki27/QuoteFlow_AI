import { useEffect, useState } from 'react';
import type { SupabaseClient } from '@supabase/supabase-js';
import ActionAlert from '../../../components/ActionAlert';
import { quantity } from '../../../utils/format';
import { getMaterialNeeds } from '../api';
import type { MaterialNeed, MaterialNeeds as Needs } from '../types';

const amount = (value: string, unit: string) => `${quantity(value)} ${unit}`;
const short = (m: MaterialNeed) => m.primerljivo && Number(m.primanjkljaj) > 0;

function Badge({ need }: { need: MaterialNeed }) {
 if (!need.primerljivo) return <span className="status-badge">Ni primerljivo</span>;
 return short(need) ? <span className="status-badge pending">Manjka {amount(need.primanjkljaj!, need.enota)}</span> : <span className="status-badge confirmed">Dovolj</span>;
}

// US-15: material needs of a sent quote compared with company stock; quantities and shortages come from the backend.
export default function MaterialNeeds({ client, companyId, projectId, quoteId }: { client: SupabaseClient; companyId: string; projectId: string; quoteId: string }) {
 const [data, setData] = useState<Needs | null>(null);
 const [error, setError] = useState('');
 useEffect(() => {
  let current = true;
  getMaterialNeeds(client, companyId, projectId, quoteId)
   .then(d => { if (!Array.isArray(d?.materiali)) throw new Error('Potrebe po materialu trenutno niso na voljo.'); return d; })
   .then(d => { if (current) { setData(d); setError(''); } }, (e: Error) => { if (current) setError(e.message); });
  return () => { current = false; };
 }, [client, companyId, projectId, quoteId]);
 const total = data?.materiali.length ?? 0, missing = data?.materiali.filter(short).length ?? 0;
 return <section className="material-needs" aria-labelledby="material-needs-title">
  <h3 id="material-needs-title">Potrebe po materialu</h3>
  {error ? <ActionAlert>{error}</ActionAlert> : !data ? <p className="muted">Nalaganje …</p> : !total ? <p className="muted">Ponudba nima materialov.</p> : <>
   <p className="muted">{missing ? `Primanjkljaj pri ${missing} od ${total} ${total === 1 ? 'materiala' : 'materialov'}.` : 'Zaloga zadošča za vse primerljive materiale.'} Izračun ne rezervira zaloge.</p>
   <div className="table-wrap"><table className="data-table">
    <caption className="sr-only">Potrebe po materialu za ponudbo {data.stevilka}</caption>
    <thead><tr><th>Material</th><th>Stanje</th><th className="num">Potrebno</th><th className="num">Na zalogi</th><th className="num">Primanjkljaj</th></tr></thead>
    <tbody>{data.materiali.map(m => <tr key={`${m.material_id}-${m.enota}`}>
     <td><strong>{m.naziv}</strong><span className="cell-detail">{[m.sifra, ...m.lokacije.map(l => `${l.lokacija}: ${amount(l.kolicina, m.enota)}`)].filter(Boolean).join(' · ')}</span></td>
     <td><Badge need={m}/></td>
     <td className="num" data-label="Potrebno">{amount(m.potrebno, m.enota)}</td>
     <td className="num" data-label="Na zalogi">{m.na_zalogi === null ? '–' : amount(m.na_zalogi, m.enota)}</td>
     <td className="num" data-label="Primanjkljaj">{m.primanjkljaj === null ? '–' : amount(m.primanjkljaj, m.enota)}</td>
    </tr>)}</tbody>
   </table></div>
  </>}
 </section>;
}
