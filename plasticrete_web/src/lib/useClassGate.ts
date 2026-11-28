import gates from '../data/use_class_gates.json';

export type GateStatus = 'allowed' | 'verification_batch' | 'lab_trial' | 'refused';

export interface UseClassGate {
  id: string;
  label: string;
  standard: string;
  status: GateStatus;
  message: string;
  clause: string;
  cs_min_mpa: number;
  wa_max_pct: number | null;
  structural: boolean;
  applications: string[];
}

interface GateSpec {
  id: string;
  label: string;
  standard: string;
  applications: string[];
  cs_min_mpa: number;
  wa_max_pct: number | null;
  density_min_kgm3: number | null;
  density_max_kgm3: number | null;
  structural: boolean;
  clause: string;
}

interface GateTable {
  classes: GateSpec[];
}

const TABLE = gates as GateTable;

function num(props: Record<string, number | null | undefined> | null | undefined, key: string): number | null {
  if (!props) return null;
  const value = props[key];
  return value == null ? null : Number(value);
}

function clears(
  spec: GateSpec,
  cs: number | null,
  wa: number | null,
  density: number | null,
): boolean {
  if (cs == null || cs < spec.cs_min_mpa) return false;
  if (spec.wa_max_pct != null && (wa == null || wa > spec.wa_max_pct)) return false;
  if (spec.density_min_kgm3 != null || spec.density_max_kgm3 != null) {
    if (density == null) return false;
    if (spec.density_min_kgm3 != null && density < spec.density_min_kgm3) return false;
    if (spec.density_max_kgm3 != null && density > spec.density_max_kgm3) return false;
  }
  return true;
}

function statusForSpec(
  spec: GateSpec,
  mean: Record<string, number | null | undefined>,
  low?: Record<string, number | null | undefined> | null,
  high?: Record<string, number | null | undefined> | null,
): { status: GateStatus; message: string } {
  const interval = low != null && high != null;
  const clearsMean = clears(
    spec,
    num(mean, 'compressive_strength_mpa'),
    num(mean, 'water_absorption_pct'),
    num(mean, 'density_kgm3'),
  );
  if (!interval) {
    if (spec.structural && clearsMean) {
      return {
        status: 'lab_trial',
        message: `${spec.standard}: the 90% interval was not supplied. Screen for a lab trial. This is not a certificate.`,
      };
    }
    if (clearsMean) {
      return {
        status: 'verification_batch',
        message: `${spec.standard}: the 90% interval was not supplied. Cast one verification batch.`,
      };
    }
    return { status: 'refused', message: `${spec.standard}: the predicted mean does not clear this standard.` };
  }

  const csLow = num(low, 'compressive_strength_mpa');
  const waHigh = num(high, 'water_absorption_pct');
  const denLow = num(low, 'density_kgm3');
  const denHigh = num(high, 'density_kgm3');
  let clearsBound = clears(spec, csLow, waHigh, denLow);
  if (spec.density_max_kgm3 != null && clearsBound) {
    if (denHigh == null || denHigh > spec.density_max_kgm3) clearsBound = false;
  }
  if (spec.density_min_kgm3 != null && denLow == null) clearsBound = false;

  if (clearsBound && spec.structural) {
    return {
      status: 'lab_trial',
      message: `${spec.standard}: the lower confidence bound clears the grade. Screen for a lab trial. This is not a certificate.`,
    };
  }
  if (clearsBound) {
    return { status: 'allowed', message: `${spec.standard}: the lower confidence bound clears this standard.` };
  }
  if (clearsMean) {
    return {
      status: 'verification_batch',
      message: `${spec.standard}: cast one verification batch. The 90% interval crosses the grade line.`,
    };
  }
  return { status: 'refused', message: `${spec.standard}: this mix does not clear the standard.` };
}

export function evaluateUseClasses(
  mean: Record<string, number | null | undefined>,
  ciLow?: Record<string, number | null | undefined> | null,
  ciHigh?: Record<string, number | null | undefined> | null,
): UseClassGate[] {
  return TABLE.classes.map((spec) => {
    const result = statusForSpec(spec, mean, ciLow, ciHigh);
    return {
      id: spec.id,
      label: spec.label,
      standard: spec.standard,
      status: result.status,
      message: result.message,
      clause: spec.clause,
      cs_min_mpa: spec.cs_min_mpa,
      wa_max_pct: spec.wa_max_pct,
      structural: spec.structural,
      applications: spec.applications,
    };
  });
}

export function statusForApplication(application: string, classGates: UseClassGate[]): { status: GateStatus; message: string } {
  const match = classGates.find((gate) => gate.applications.includes(application));
  if (!match) {
    return { status: 'refused', message: 'No use-class standard is configured for this product.' };
  }
  return { status: match.status, message: match.message };
}
