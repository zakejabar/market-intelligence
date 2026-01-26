'use client';

import { BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import type { NameType, ValueType } from 'recharts/types/component/DefaultTooltipContent';
import type { AuditResult } from '@/types';

interface DataChartsProps {
    auditResults: AuditResult[];
    summary: {
        total_items: number;
        overpriced_count: number;
        total_savings: number;
    };
}

export default function DataCharts({ auditResults, summary }: DataChartsProps) {
    // Prepare data for bar chart
    const barData = auditResults.map(item => ({
        name: item.item.length > 20 ? item.item.substring(0, 20) + '...' : item.item,
        'PO Price': item.po_price,
        'Market Avg': item.market_avg,
    }));

    // Prepare data for pie chart (group by supplier)
    const supplierSavings = auditResults
        .filter(item => item.status === 'overpriced')
        .reduce((acc, item) => {
            if (!acc[item.supplier]) {
                acc[item.supplier] = 0;
            }
            acc[item.supplier] += item.savings_potential;
            return acc;
        }, {} as Record<string, number>);

    const pieData = Object.entries(supplierSavings).map(([supplier, savings]) => ({
        name: supplier,
        value: savings,
    }));

    const COLORS = ['#ff4444', '#ffd700', '#00ff88', '#00d4ff', '#9f7aea'];

    const formatCurrency = (value: ValueType | undefined) => {
        if (typeof value !== 'number') return '';
        return `Rp ${value.toLocaleString()}`;
    };

    return (
        <div className="charts-container">
            {/* Bar Chart */}
            <div className="chart-section">
                <h3>💰 Price Comparison</h3>
                <p className="text-sm text-secondary mb-4">
                    PO Price vs Market Average
                </p>
                <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={barData}>
                        <XAxis
                            dataKey="name"
                            stroke="#a0a0a0"
                            fontSize={12}
                            angle={-45}
                            textAnchor="end"
                            height={100}
                        />
                        <YAxis stroke="#a0a0a0" fontSize={12} />
                        <Tooltip
                            contentStyle={{
                                backgroundColor: '#1a1f3a',
                                border: '1px solid #2d3561',
                                borderRadius: '4px',
                                color: '#e0e0e0'
                            }}
                            formatter={formatCurrency}
                        />
                        <Legend />
                        <Bar dataKey="PO Price" fill="#ff4444" />
                        <Bar dataKey="Market Avg" fill="#00ff88" />
                    </BarChart>
                </ResponsiveContainer>
            </div>

            {/* Pie Chart */}
            <div className="chart-section">
                <h3>📊 Savings by Supplier</h3>
                <p className="text-sm text-secondary mb-4">
                    Total: Rp {summary.total_savings.toLocaleString()}
                </p>
                <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                        <Pie
                            data={pieData}
                            dataKey="value"
                            nameKey="name"
                            cx="50%"
                            cy="50%"
                            outerRadius={80}
                            label={({ name, percent }: { name?: string; percent?: number }) =>
                                `${name || 'Unknown'} (${((percent || 0) * 100).toFixed(0)}%)`
                            }
                        >
                            {pieData.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                            ))}
                        </Pie>
                        <Tooltip
                            contentStyle={{
                                backgroundColor: '#1a1f3a',
                                border: '1px solid #2d3561',
                                borderRadius: '4px',
                                color: '#e0e0e0'
                            }}
                            formatter={formatCurrency}
                        />
                    </PieChart>
                </ResponsiveContainer>
            </div>
        </div>
    );
}
