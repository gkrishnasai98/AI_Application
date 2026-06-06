import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Paper, ScrollArea, Table, Text, Title } from '@mantine/core';
import type { ChartSpec } from '../types/chart';

const COLORS = ['#228be6', '#40c057', '#fab005', '#fa5252', '#7950f2', '#15aabf'];

function formatCell(value: unknown): string {
  if (value == null) return '—';
  if (typeof value === 'number') return value.toLocaleString();
  return String(value);
}

function DataTable({ spec }: { spec: ChartSpec }) {
  const columns = spec.columns?.length ? spec.columns : Object.keys(spec.data[0] || {});

  return (
    <ScrollArea.Autosize mah={320} type="auto">
      <Table striped highlightOnHover withTableBorder withColumnBorders fz="sm">
        <Table.Thead>
          <Table.Tr>
            {columns.map((col) => (
              <Table.Th key={col}>{col.replace(/_/g, ' ')}</Table.Th>
            ))}
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {spec.data.map((row, idx) => (
            <Table.Tr key={idx}>
              {columns.map((col) => (
                <Table.Td key={col}>{formatCell(row[col])}</Table.Td>
              ))}
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </ScrollArea.Autosize>
  );
}

function BarChartView({ spec }: { spec: ChartSpec }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={spec.data} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e9ecef" />
        <XAxis dataKey={spec.xKey} tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => Number(v).toLocaleString()} />
        <Tooltip formatter={(v: number) => v.toLocaleString()} />
        <Legend />
        {spec.yKeys.map((key, i) => (
          <Bar key={key} dataKey={key} fill={COLORS[i % COLORS.length]} name={key.replace(/_/g, ' ')} radius={[4, 4, 0, 0]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

function LineChartView({ spec }: { spec: ChartSpec }) {
  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={spec.data} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e9ecef" />
        <XAxis dataKey={spec.xKey} tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => Number(v).toLocaleString()} />
        <Tooltip formatter={(v: number) => v.toLocaleString()} />
        <Legend />
        {spec.yKeys.map((key, i) => (
          <Line
            key={key}
            type="monotone"
            dataKey={key}
            stroke={COLORS[i % COLORS.length]}
            strokeWidth={2}
            dot={{ r: 3 }}
            name={key.replace(/_/g, ' ')}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

function PieChartView({ spec }: { spec: ChartSpec }) {
  const valueKey = spec.yKeys[0];
  return (
    <ResponsiveContainer width="100%" height={280}>
      <PieChart>
        <Pie
          data={spec.data}
          dataKey={valueKey}
          nameKey={spec.xKey}
          cx="50%"
          cy="50%"
          outerRadius={100}
          label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
        >
          {spec.data.map((_, i) => (
            <Cell key={i} fill={COLORS[i % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip formatter={(v: number) => v.toLocaleString()} />
        <Legend />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function ChartRenderer({ spec }: { spec: ChartSpec }) {
  if (!spec.data?.length) {
    return <Text size="sm" c="dimmed">No data to display.</Text>;
  }

  return (
    <Paper withBorder p="sm" mt="xs" mb="xs" bg="white" radius="md">
      {spec.title && (
        <Title order={6} mb="sm">{spec.title}</Title>
      )}
      {spec.type === 'table' && <DataTable spec={spec} />}
      {spec.type === 'bar' && <BarChartView spec={spec} />}
      {spec.type === 'line' && <LineChartView spec={spec} />}
      {spec.type === 'pie' && <PieChartView spec={spec} />}
    </Paper>
  );
}
