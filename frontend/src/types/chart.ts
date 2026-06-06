export type ChartType = 'bar' | 'line' | 'pie' | 'table';

export interface ChartSpec {
  type: ChartType;
  title: string;
  data: Record<string, unknown>[];
  xKey: string;
  yKeys: string[];
  columns?: string[];
}
