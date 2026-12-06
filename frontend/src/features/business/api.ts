import type { SupabaseClient } from '@supabase/supabase-js';
import { api } from '../../services/api';
import type { BusinessOverview } from './types';
export const getOverview = (client: SupabaseClient, company: string) => api<BusinessOverview>(client, `/podjetja/${company}/pregled`);
