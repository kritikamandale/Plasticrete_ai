import factors from '../data/mass_balance_factors.json';

export interface MassBalanceRow {
  material: string;
  quantity_kg_m3: number;
  co2_factor_kg_per_kg: number;
  co2_factor_source: string;
  co2_factor_date: string;
  co2_kgco2e_m3: number;
  cost_factor_inr_per_kg: number;
  cost_factor_source: string;
  cost_factor_date: string;
  cost_inr_m3: number;
}

export interface MassBalance {
  table_id: string;
  factor_date: string;
  basis: string;
  rows: MassBalanceRow[];
  cement_kg_m3: number;
  sand_kg_m3: number;
  coarse_agg_kg_m3: number;
  plastic_kg_m3: number;
  water_kg_m3: number;
  additive_kg_m3: number;
  cost_inr_m3: number;
  co2_kgco2e_m3: number;
  co2_saving_kgco2e_m3: number;
  co2_saving_pct: number;
  baseline_co2_kgco2e_m3: number;
  baseline_source: string;
  baseline_date: string;
  pet_bottle_equiv: number;
  plastic_type: string;
  additive_type: string;
}

interface FactorEntry {
  value: string;
  source: string;
  date: string;
}

interface FactorTable {
  table_id: string;
  factor_date: string;
  basis: string;
  baseline_co2_kgco2e_m3: string;
  baseline_source: string;
  baseline_date: string;
  reference: Record<string, string>;
  emission_factors_kgco2e_per_kg: Record<string, FactorEntry>;
  costs_inr_per_kg: Record<string, FactorEntry>;
  densities_kg_m3: Record<string, FactorEntry>;
}

const TABLE = factors as FactorTable;
const MILLION = 1_000_000;

function divRound(numer: number, denom: number): number {
  let n = numer;
  let d = denom;
  if (d < 0) {
    n = -n;
    d = -d;
  }
  if (n >= 0) return Math.floor((n + Math.floor(d / 2)) / d);
  return -Math.floor((-n + Math.floor(d / 2)) / d);
}

function strToMillionths(text: string): number {
  const neg = text.trim().startsWith('-');
  const raw = neg ? text.trim().slice(1) : text.trim();
  const [whole, fracRaw] = raw.includes('.') ? raw.split('.') : [raw, '000000'];
  const frac = (fracRaw + '000000').slice(0, 6);
  const mag = Number(whole || '0') * MILLION + Number(frac);
  return neg ? -mag : mag;
}

function hundredthsToNumber(hundredths: number): number {
  const sign = hundredths < 0 ? '-' : '';
  const mag = Math.abs(hundredths);
  return Number(`${sign}${Math.floor(mag / 100)}.${String(mag % 100).padStart(2, '0')}`);
}

function mul(qtyHundredths: number, factorMillionths: number): number {
  return divRound(qtyHundredths * factorMillionths, MILLION);
}

const ADDITIVE_LABELS: Record<string, string> = {
  fly_ash: 'Fly ash',
  silica_fume: 'Silica fume',
  fibres: 'Plastic fibres',
  none: 'No SCM',
};

export interface BalanceInput {
  plastic_type: string;
  replacement_pct: number;
  wc_ratio: number;
  additive_type: string;
  additive_pct: number;
}

export function computeMassBalance(params: BalanceInput): MassBalance {
  const binder = Math.floor(strToMillionths(TABLE.reference.cement_kg_m3) / 10_000);
  const sandRef = Math.floor(strToMillionths(TABLE.reference.fine_aggregate_kg_m3) / 10_000);
  const coarse = Math.floor(strToMillionths(TABLE.reference.coarse_aggregate_kg_m3) / 10_000);
  const ssd = Number(TABLE.reference.aggregate_ssd_density_kg_m3);

  const additiveType = params.additive_type || 'none';
  let addPctMilli = divRound(Math.round(params.additive_pct * 1000), 1);
  if (additiveType === 'none') addPctMilli = 0;
  const additive = divRound(binder * addPctMilli, 100_000);
  const cement = binder - additive;
  const wcMilli = divRound(Math.round(params.wc_ratio * 1000), 1);
  const water = divRound(wcMilli * binder, 1_000);
  const repMilli = divRound(Math.round(params.replacement_pct * 1000), 1);
  const sand = sandRef - divRound(repMilli * sandRef, 100_000);
  const plasticType = params.plastic_type || 'PET';
  const density = Number(TABLE.densities_kg_m3[plasticType].value);
  const plastic = divRound(repMilli * Math.floor(sandRef / 100) * density, 1000 * ssd);

  const specs: Array<[string, number, string, string]> = [
    ['OPC cement', cement, 'cement_opc', 'cement_opc'],
    [ADDITIVE_LABELS[additiveType] || additiveType, additive, additiveType, additiveType],
    ['River sand', sand, 'sand_river', 'sand_river'],
    ['Coarse aggregate', coarse, 'coarse_aggregate', 'coarse_aggregate'],
    [`Plastic (${plasticType})`, plastic, plasticType, plasticType],
    ['Water', water, 'water', 'water'],
    ['Batching overhead', 100, 'overhead', 'overhead'],
  ];

  let co2H = 0;
  let costH = 0;
  const rows: MassBalanceRow[] = specs.map(([material, qty, co2Key, costKey]) => {
    const co2 = TABLE.emission_factors_kgco2e_per_kg[co2Key];
    const cost = TABLE.costs_inr_per_kg[costKey];
    const co2Hundredths = mul(qty, strToMillionths(co2.value));
    const costHundredths = mul(qty, strToMillionths(cost.value));
    co2H += co2Hundredths;
    costH += costHundredths;
    return {
      material,
      quantity_kg_m3: hundredthsToNumber(qty),
      co2_factor_kg_per_kg: Number(co2.value),
      co2_factor_source: co2.source,
      co2_factor_date: co2.date,
      co2_kgco2e_m3: hundredthsToNumber(co2Hundredths),
      cost_factor_inr_per_kg: Number(cost.value),
      cost_factor_source: cost.source,
      cost_factor_date: cost.date,
      cost_inr_m3: hundredthsToNumber(costHundredths),
    };
  });
  const baselineH = Math.floor(strToMillionths(TABLE.baseline_co2_kgco2e_m3) / 10_000);
  const savingH = baselineH - co2H;
  const savingPctH = baselineH === 0 ? 0 : divRound(savingH * 10_000, baselineH);
  const bottles = plastic > 0 ? Math.floor((plastic * 2) / 5) : 0;

  return {
    table_id: TABLE.table_id,
    factor_date: TABLE.factor_date,
    basis: TABLE.basis,
    rows,
    cement_kg_m3: hundredthsToNumber(cement),
    sand_kg_m3: hundredthsToNumber(sand),
    coarse_agg_kg_m3: hundredthsToNumber(coarse),
    plastic_kg_m3: hundredthsToNumber(plastic),
    water_kg_m3: hundredthsToNumber(water),
    additive_kg_m3: hundredthsToNumber(additive),
    cost_inr_m3: hundredthsToNumber(costH),
    co2_kgco2e_m3: hundredthsToNumber(co2H),
    co2_saving_kgco2e_m3: hundredthsToNumber(savingH),
    co2_saving_pct: hundredthsToNumber(savingPctH),
    baseline_co2_kgco2e_m3: hundredthsToNumber(baselineH),
    baseline_source: TABLE.baseline_source,
    baseline_date: TABLE.baseline_date,
    pet_bottle_equiv: bottles,
    plastic_type: plasticType,
    additive_type: additiveType,
  };
}
