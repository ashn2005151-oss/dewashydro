(function () {
    'use strict';

    const payloadEl = document.getElementById('chartsPayloadData');
    if (!payloadEl) return;

    let data = {};
    try {
        data = JSON.parse(payloadEl.textContent || '{}');
    } catch (_err) {
        return;
    }

    // Shared floating SVG tooltip
    const tooltip = document.createElement('div');
    tooltip.className = 'chart-tooltip';
    document.body.appendChild(tooltip);

    function showTooltip(evt, html) {
        tooltip.innerHTML = html;
        tooltip.classList.add('is-visible');
        const pad = 12;
        const rect = tooltip.getBoundingClientRect();
        let left = evt.clientX + pad;
        let top = evt.clientY - rect.height - pad;
        if (left + rect.width > window.innerWidth - 10) left = evt.clientX - rect.width - pad;
        if (top < 10) top = evt.clientY + pad;
        tooltip.style.left = `${left}px`;
        tooltip.style.top = `${top}px`;
    }

    function hideTooltip() {
        tooltip.classList.remove('is-visible');
    }

    function svgEl(tag, attrs = {}, text = null) {
        const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
        Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
        if (text !== null) el.textContent = String(text);
        return el;
    }

    function renderEmpty(container, msg) {
        container.innerHTML = `<div class="chart-empty">${msg}</div>`;
    }

    // 1. Donut Chart
    function renderDonut(containerId, legendId, items, centerLabel) {
        const container = document.getElementById(containerId);
        const legend = document.getElementById(legendId);
        if (!container) return;

        const nonZero = (items || []).filter((i) => i.value > 0);
        const total = nonZero.reduce((sum, i) => sum + i.value, 0);
        if (!total) {
            renderEmpty(container, 'No data available yet to plot this chart.');
            if (legend) legend.innerHTML = '';
            return;
        }

        const size = 230;
        const cx = size / 2;
        const cy = size / 2;
        const r = 82;
        const strokeWidth = 28;
        const circ = 2 * Math.PI * r;

        const svg = svgEl('svg', { viewBox: `0 0 ${size} ${size}`, class: 'chart-svg-donut' });
        let offset = 0;

        nonZero.forEach((item) => {
            const pct = item.value / total;
            const dash = pct * circ;
            const seg = svgEl('circle', {
                cx, cy, r,
                fill: 'none',
                stroke: item.color,
                'stroke-width': strokeWidth,
                'stroke-dasharray': `${dash} ${circ - dash}`,
                'stroke-dashoffset': -offset,
                transform: `rotate(-90 ${cx} ${cy})`,
                class: 'chart-hover-segment',
            });
            seg.addEventListener('mousemove', (e) => {
                const p = Math.round(pct * 100);
                showTooltip(e, `<strong>${item.label}</strong><br>${item.value} (${p}%)`);
            });
            seg.addEventListener('mouseleave', hideTooltip);
            svg.appendChild(seg);
            offset += dash;
        });

        svg.appendChild(svgEl('text', {
            x: cx, y: cy - 4,
            'text-anchor': 'middle',
            class: 'donut-center-value',
        }, total));
        svg.appendChild(svgEl('text', {
            x: cx, y: cy + 16,
            'text-anchor': 'middle',
            class: 'donut-center-label',
        }, centerLabel));

        container.innerHTML = '';
        container.appendChild(svg);

        if (legend) {
            legend.innerHTML = nonZero.map((it) => {
                const p = Math.round((it.value / total) * 100);
                return `
                    <div class="chart-legend-row">
                        <span class="chart-legend-dot" style="background:${it.color};"></span>
                        <span class="chart-legend-name">${it.label}</span>
                        <span class="chart-legend-val tabular-nums">${it.value} (${p}%)</span>
                    </div>
                `;
            }).join('');
        }
    }

    // 2. Grouped Vertical Bar Chart (Process Stages)
    function renderStageBarChart(containerId, stages) {
        const container = document.getElementById(containerId);
        if (!container) return;
        if (!stages || !stages.length) {
            renderEmpty(container, 'No stage metrics available.');
            return;
        }

        const series = [
            { key: 'completed', label: 'Completed', color: '#16a34a' },
            { key: 'in_progress', label: 'In Progress', color: '#2563eb' },
            { key: 'pending', label: 'Target Pending', color: '#eab308' },
            { key: 'delayed', label: 'Delayed', color: '#dc2626' },
        ];

        const maxVal = Math.max(
            1,
            ...stages.flatMap((s) => series.map((sr) => s[sr.key] || 0))
        );

        const W = 720;
        const H = 290;
        const padL = 44;
        const padR = 16;
        const padT = 22;
        const padB = 46;
        const plotW = W - padL - padR;
        const plotH = H - padT - padB;

        const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart-svg-wide' });

        // Gridlines
        for (let i = 0; i <= 4; i++) {
            const y = padT + (plotH * i) / 4;
            const tickVal = Math.round(maxVal * (1 - i / 4));
            svg.appendChild(svgEl('line', {
                x1: padL, y1: y, x2: W - padR, y2: y,
                stroke: '#e2e8f0', 'stroke-dasharray': i === 4 ? '0' : '3 3',
            }));
            svg.appendChild(svgEl('text', {
                x: padL - 8, y: y + 4, 'text-anchor': 'end', class: 'chart-axis-text',
            }, tickVal));
        }

        const groupW = plotW / stages.length;
        const barW = Math.min(18, (groupW - 18) / series.length);

        stages.forEach((st, idx) => {
            const gx = padL + idx * groupW + (groupW - series.length * barW - (series.length - 1) * 3) / 2;
            series.forEach((sr, sIdx) => {
                const val = st[sr.key] || 0;
                const bh = (val / maxVal) * plotH;
                const x = gx + sIdx * (barW + 3);
                const y = padT + plotH - bh;
                const rect = svgEl('rect', {
                    x, y, width: barW, height: Math.max(val > 0 ? 2 : 0, bh),
                    rx: 3, fill: sr.color, class: 'chart-hover-bar',
                });
                rect.addEventListener('mousemove', (e) => {
                    showTooltip(e, `<strong>${st.label} &bull; ${sr.label}</strong><br>${val} order(s)`);
                });
                rect.addEventListener('mouseleave', hideTooltip);
                svg.appendChild(rect);
            });

            svg.appendChild(svgEl('text', {
                x: padL + idx * groupW + groupW / 2,
                y: H - 16,
                'text-anchor': 'middle',
                class: 'chart-axis-text-bold',
            }, st.label.replace('Testing/Inspection', 'Testing')));
        });

        container.innerHTML = '';
        container.appendChild(svg);
    }

    // 3. Horizontal Bar Chart (Stage Bottlenecks or Top Customers)
    function renderHorizontalBars(containerId, rows, mode) {
        const container = document.getElementById(containerId);
        if (!container) return;
        if (!rows || !rows.length) {
            renderEmpty(container, 'No records available to chart.');
            return;
        }

        const maxVal = Math.max(
            1,
            ...rows.map((r) => (mode === 'bottleneck' ? r.delay_days : r.total))
        );

        const rowH = 34;
        const W = 540;
        const padL = 155;
        const padR = 56;
        const padT = 10;
        const H = padT + rows.length * rowH + 12;
        const barAreaW = W - padL - padR;

        const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart-svg-wide' });

        rows.forEach((r, idx) => {
            const y = padT + idx * rowH;
            const label = r.label.length > 21 ? `${r.label.slice(0, 20)}…` : r.label;
            svg.appendChild(svgEl('text', {
                x: padL - 10, y: y + 18, 'text-anchor': 'end', class: 'chart-axis-text-bold',
            }, label));

            svg.appendChild(svgEl('rect', {
                x: padL, y: y + 6, width: barAreaW, height: 16, rx: 4, fill: '#f1f5f9',
            }));

            if (mode === 'bottleneck') {
                const w = (r.delay_days / maxVal) * barAreaW;
                const bar = svgEl('rect', {
                    x: padL, y: y + 6, width: Math.max(r.delay_days > 0 ? 4 : 0, w), height: 16,
                    rx: 4, fill: r.delay_days > 0 ? '#dc2626' : '#94a3b8', class: 'chart-hover-bar',
                });
                bar.addEventListener('mousemove', (e) => {
                    showTooltip(e, `<strong>${r.label}</strong><br>${r.delay_days} total delay days<br>${r.delayed_orders} delayed order(s)`);
                });
                bar.addEventListener('mouseleave', hideTooltip);
                svg.appendChild(bar);
                svg.appendChild(svgEl('text', {
                    x: padL + barAreaW + 8, y: y + 18, class: 'chart-axis-text',
                }, `${r.delay_days}d`));
            } else {
                const wDelay = (r.delayed / maxVal) * barAreaW;
                const wOther = (r.on_time_or_active / maxVal) * barAreaW;

                const b1 = svgEl('rect', {
                    x: padL, y: y + 6, width: wDelay, height: 16,
                    rx: 3, fill: '#dc2626', class: 'chart-hover-bar',
                });
                b1.addEventListener('mousemove', (e) => {
                    showTooltip(e, `<strong>${r.label}</strong><br>Delayed: ${r.delayed} (${r.delay_pct}%)<br>Total: ${r.total}`);
                });
                b1.addEventListener('mouseleave', hideTooltip);
                svg.appendChild(b1);

                const b2 = svgEl('rect', {
                    x: padL + wDelay, y: y + 6, width: wOther, height: 16,
                    rx: 3, fill: '#22c55e', class: 'chart-hover-bar',
                });
                b2.addEventListener('mousemove', (e) => {
                    showTooltip(e, `<strong>${r.label}</strong><br>On-Time / Non-Delayed: ${r.on_time_or_active}<br>Total: ${r.total}`);
                });
                b2.addEventListener('mouseleave', hideTooltip);
                svg.appendChild(b2);

                svg.appendChild(svgEl('text', {
                    x: padL + barAreaW + 8, y: y + 18, class: 'chart-axis-text',
                }, `${r.delayed}/${r.total}`));
            }
        });

        container.innerHTML = '';
        container.appendChild(svg);
    }

    // 4. Monthly Order Intake vs Dispatch Dual Bar Chart
    function renderMonthlyTrend(containerId, months) {
        const container = document.getElementById(containerId);
        if (!container) return;
        if (!months || !months.length) {
            renderEmpty(container, 'Add order dates or dispatch dates to see monthly trends.');
            return;
        }

        const maxVal = Math.max(1, ...months.flatMap((m) => [m.received, m.dispatched]));
        const W = 560;
        const H = 250;
        const padL = 40;
        const padR = 16;
        const padT = 18;
        const padB = 40;
        const plotW = W - padL - padR;
        const plotH = H - padT - padB;

        const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart-svg-wide' });

        for (let i = 0; i <= 4; i++) {
            const y = padT + (plotH * i) / 4;
            const val = Math.round(maxVal * (1 - i / 4));
            svg.appendChild(svgEl('line', {
                x1: padL, y1: y, x2: W - padR, y2: y,
                stroke: '#e2e8f0', 'stroke-dasharray': i === 4 ? '0' : '3 3',
            }));
            svg.appendChild(svgEl('text', {
                x: padL - 8, y: y + 4, 'text-anchor': 'end', class: 'chart-axis-text',
            }, val));
        }

        const groupW = plotW / months.length;
        const barW = Math.min(20, Math.max(8, (groupW - 14) / 2));

        months.forEach((m, idx) => {
            const cx = padL + idx * groupW + groupW / 2;
            const hRec = (m.received / maxVal) * plotH;
            const hDisp = (m.dispatched / maxVal) * plotH;

            const r1 = svgEl('rect', {
                x: cx - barW - 2, y: padT + plotH - hRec, width: barW, height: Math.max(m.received > 0 ? 2 : 0, hRec),
                rx: 3, fill: '#1d4ed8', class: 'chart-hover-bar',
            });
            r1.addEventListener('mousemove', (e) => {
                showTooltip(e, `<strong>${m.label}</strong><br>Orders Received: ${m.received}`);
            });
            r1.addEventListener('mouseleave', hideTooltip);
            svg.appendChild(r1);

            const r2 = svgEl('rect', {
                x: cx + 2, y: padT + plotH - hDisp, width: barW, height: Math.max(m.dispatched > 0 ? 2 : 0, hDisp),
                rx: 3, fill: '#16a34a', class: 'chart-hover-bar',
            });
            r2.addEventListener('mousemove', (e) => {
                showTooltip(e, `<strong>${m.label}</strong><br>Orders Dispatched: ${m.dispatched}`);
            });
            r2.addEventListener('mouseleave', hideTooltip);
            svg.appendChild(r2);

            svg.appendChild(svgEl('text', {
                x: cx, y: H - 14, 'text-anchor': 'middle', class: 'chart-axis-text',
            }, m.label));
        });

        container.innerHTML = '';
        container.appendChild(svg);
    }

    renderDonut('chartOverallDonut', 'legendOverallDonut', data.overall, 'Orders');
    renderDonut('chartRmDonut', 'legendRmDonut', data.rm, 'RM Items');
    renderStageBarChart('chartStagesBar', data.stages);
    renderHorizontalBars('chartBottleneckBar', data.bottlenecks, 'bottleneck');
    renderHorizontalBars('chartCustomersBar', data.customers, 'customers');
    renderMonthlyTrend('chartMonthlyTrend', data.monthly);
})();
