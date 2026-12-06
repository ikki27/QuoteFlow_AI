export type PhaseCount = { faza: string; stevilo: number };
export type BusinessOverview = {
  faze: PhaseCount[];
  racuni: { izdani: string; placani: string; neplacani: string };
};
