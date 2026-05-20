<script lang="ts">
    import { onMount, getContext } from 'svelte';
    import { goto } from '$app/navigation';
    import { Chart, registerables } from 'chart.js';
    import { House, Activity, Cpu, Zap, Shield, BarChart3 } from 'lucide-svelte';
    Chart.register(...registerables);

    let dashboard = $state({
        status: "INITIALIZING", score: 0.0, alert: "Connecting...",
        metrics: { cpu: 0, mbps: 0, pps: 0, blocked: 0 },
        flow_data: { top_ips: [], http_methods: [], waf_requests: [], waf_blocked: 0 },
        history: []
    });

    let activeTab = $state<'overview' | 'analytics'>('overview');

    const themeCtx = getContext('appTheme') as { lightMode: boolean };
    let lightMode = $derived(themeCtx?.lightMode ?? true);
    let maxFlowBytes = $state(1);
    let scoreChartCanvas = $state<HTMLCanvasElement>();
    let protoChartCanvas = $state<HTMLCanvasElement>();
    let methodChartCanvas = $state<HTMLCanvasElement>();
    let trafficChartCanvas = $state<HTMLCanvasElement>();
    let actionChartCanvas = $state<HTMLCanvasElement>();
    let scoreChart: Chart;
    let protoChart: Chart;
    let methodChart: Chart;
    let trafficChart: Chart;
    let actionChart: Chart;

    let tabClass = $derived(lightMode ? 'text-slate-400 border-slate-200 hover:text-slate-700 hover:border-slate-400' : 'text-gray-500 border-gray-700 hover:text-gray-300 hover:border-gray-500');
    let tabActiveClass = $derived(lightMode ? 'text-blue-600 border-blue-600' : 'text-blue-400 border-blue-400');
    let cardClass = $derived(lightMode ? 'bg-white border-slate-200 shadow-sm' : 'bg-gray-800/50 border-gray-700 shadow-xl backdrop-blur-sm');
    let textClass = $derived(lightMode ? 'text-slate-900' : 'text-white');
    let labelClass = $derived(lightMode ? 'text-slate-700' : 'text-gray-500');
    let subTextClass = $derived(lightMode ? 'text-slate-600' : 'text-gray-400');
    let metricTextClass = $derived(lightMode ? 'text-slate-800' : 'text-white');
    let barBgClass = $derived(lightMode ? 'bg-slate-100' : 'bg-slate-100/10');
    let progressBgClass = $derived(lightMode ? 'bg-slate-100' : 'bg-gray-700');

    let isCritical = $derived(dashboard.score > 0.75);
    let displayScore = $derived((dashboard.score * 100).toFixed(0));
    let scoreBarWidth = $derived(dashboard.score * 100);

    $effect(() => {
        if (dashboard.flow_data?.top_ips?.length > 0) {
            maxFlowBytes = Math.max(...dashboard.flow_data.top_ips.map((ip: any) => ip.value)) || 1;
        } else { maxFlowBytes = 1; }
    });

    $effect(() => {
        if (scoreChart) {
            scoreChart.options.scales!.x!.ticks!.color = lightMode ? '#64748b' : '#9CA3AF';
            scoreChart.update('none');
        }
        const legendColor = lightMode ? '#475569' : '#9CA3AF';
        if (protoChart) { protoChart.options.plugins!.legend!.labels!.color = legendColor; protoChart.update('none'); }
        if (methodChart) { methodChart.options.plugins!.legend!.labels!.color = legendColor; methodChart.update('none'); }
        if (trafficChart) {
            trafficChart.options.scales!.x!.ticks!.color = lightMode ? '#64748b' : '#9CA3AF';
            trafficChart.options.scales!.y!.ticks!.color = lightMode ? '#64748b' : '#9CA3AF';
            trafficChart.update('none');
        }
        if (actionChart) { actionChart.options.plugins!.legend!.labels!.color = legendColor; actionChart.update('none'); }
    });

    async function fetchData() {
        try {
            const res = await fetch('/api/dashboard');
            if (res.status === 401) return goto('/login');
            const json = await res.json();
            if (json) { dashboard = { ...dashboard, ...json }; updateCharts(); }
        } catch { }
    }

    function initCharts() {
        if (!scoreChartCanvas || !protoChartCanvas || !methodChartCanvas) return;
        const ctx = scoreChartCanvas.getContext('2d');
        if (!ctx) return;
        const gradient = ctx.createLinearGradient(0, 0, 0, 400);
        gradient.addColorStop(0, 'rgba(59, 130, 246, 0.4)');
        gradient.addColorStop(1, 'rgba(59, 130, 246, 0.0)');

        scoreChart = new Chart(scoreChartCanvas, {
            type: 'line',
            data: { labels: [], datasets: [{ data: [], backgroundColor: gradient, borderColor: '#3b82f6', fill: true, tension: 0.4, pointRadius: 0 }] },
            options: { responsive: true, maintainAspectRatio: false, animation: { duration: 0 }, plugins: { legend: { display: false } }, scales: { x: { display: true }, y: { beginAtZero: true, max: 1.0, display: true } } }
        });

        const donutOpts = { responsive: true, maintainAspectRatio: false, cutout: '75%', plugins: { legend: { display: true, position: 'bottom' as const, labels: { boxWidth: 8, padding: 15, font: { family: 'monospace', size: 10 } } } }, layout: { padding: { top: 10, bottom: 0 } } };

        protoChart = new Chart(protoChartCanvas, { type: 'doughnut', data: { labels: [], datasets: [{ data: [], backgroundColor: ['#3b82f6', '#10b981', '#f59e0b', '#94a3b8', '#e2e8f0'], borderWidth: 0 }] }, options: donutOpts });

        methodChart = new Chart(methodChartCanvas, { type: 'doughnut', data: { labels: [], datasets: [{ data: [], backgroundColor: ['#6366f1', '#ec4899', '#8b5cf6', '#14b8a6', '#64748b'], borderWidth: 0 }] }, options: donutOpts });

        if (trafficChartCanvas) {
            trafficChart = new Chart(trafficChartCanvas, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        { data: [], label: 'Total', borderColor: '#3b82f6', backgroundColor: 'rgba(59, 130, 246, 0.1)', fill: true, tension: 0.3, pointRadius: 0 },
                        { data: [], label: 'Blocked', borderColor: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', fill: true, tension: 0.3, pointRadius: 0 }
                    ]
                },
                options: { responsive: true, maintainAspectRatio: false, animation: { duration: 0 }, plugins: { legend: { display: true, position: 'top' as const, labels: { boxWidth: 10, padding: 10, font: { size: 10 } } } }, scales: { x: { display: true, ticks: { font: { size: 9 } } }, y: { beginAtZero: true, display: true, ticks: { font: { size: 9 } } } } }
            });
        }

        if (actionChartCanvas) {
            actionChart = new Chart(actionChartCanvas, {
                type: 'doughnut',
                data: { labels: [], datasets: [{ data: [], backgroundColor: ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6'], borderWidth: 0 }] },
                options: { responsive: true, maintainAspectRatio: false, cutout: '60%', animation: { duration: 0 }, plugins: { legend: { display: true, position: 'bottom' as const, labels: { boxWidth: 10, padding: 12, font: { size: 10 } } } } }
            });
        }
    }

    function updateCharts() {
        if (!scoreChart || !protoChart || !methodChart) return;
        const h = dashboard.history || [];
        if (h.length > 0) {
            scoreChart.data.labels = h.map((d: any) => {
                const t = new Date(d.time);
                return t.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
            });
            scoreChart.data.datasets[0].data = h.map((d: any) => d.score);
            scoreChart.data.datasets[0].borderColor = isCritical ? '#EF4444' : '#60A5FA';
            scoreChart.update('none');
        }
        const methods = dashboard.flow_data?.http_methods || [];
        protoChart.data.labels = methods.length > 0 ? methods.map((m: any) => m.label) : ['Idle'];
        protoChart.data.datasets[0].data = methods.length > 0 ? methods.map((m: any) => m.value) : [1];
        protoChart.update('none');

        methodChart.data.labels = methods.length > 0 ? methods.map((m: any) => m.label) : ['Idle'];
        methodChart.data.datasets[0].data = methods.length > 0 ? methods.map((m: any) => m.value) : [1];
        methodChart.update('none');

        const tv = dashboard.traffic_volume || [];
        if (trafficChart && tv.length > 0) {
            trafficChart.data.labels = tv.map((d: any) => {
                const t = new Date(d.time);
                return t.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            });
            trafficChart.data.datasets[0].data = tv.map((d: any) => d.total);
            trafficChart.data.datasets[1].data = tv.map((d: any) => d.blocked);
            trafficChart.update('none');
        }

        const actions = dashboard.action_breakdown || [];
        if (actionChart) {
            actionChart.data.labels = actions.length > 0 ? actions.map((a: any) => a.action) : ['Idle'];
            actionChart.data.datasets[0].data = actions.length > 0 ? actions.map((a: any) => a.count) : [1];
            actionChart.update('none');
        }
    }

    onMount(() => { initCharts(); fetchData(); const i = setInterval(fetchData, 10000); return () => clearInterval(i); });
</script>

<div class="{textClass} min-h-screen">
    <header class="flex justify-between items-center mb-6 relative z-10">
        <div>
            <h1 class="text-3xl font-bold uppercase tracking-tight flex items-center gap-2">
                <House class="w-8 h-8 text-blue-500" /> Dashboard
            </h1>
        </div>
    </header>

    <div class="flex gap-8 border-b {lightMode ? 'border-slate-200' : 'border-gray-700'} mb-8">
        <button onclick={() => activeTab = 'overview'}
            class="pb-3 border-b-2 transition-colors text-xs font-bold uppercase tracking-widest flex items-center gap-2
            {(activeTab === 'overview') ? tabActiveClass : tabClass}">
            <Activity size={14} /> Overview
        </button>
        <button onclick={() => activeTab = 'analytics'}
            class="pb-3 border-b-2 transition-colors text-xs font-bold uppercase tracking-widest flex items-center gap-2
            {(activeTab === 'analytics') ? tabActiveClass : tabClass}">
            <BarChart3 size={14} /> Analytics
        </button>
    </div>

    <div class={activeTab === 'overview' ? '' : 'hidden'}>
        <div class="grid grid-cols-1 lg:grid-cols-4 gap-6 relative z-10">
            <div class="p-6 rounded-2xl border transition-colors duration-500 {cardClass} relative overflow-hidden">
                <div class="absolute top-0 left-0 w-1 h-full {isCritical ? 'bg-red-500 shadow-[0_0_10px_rgba(239,68,68,0.5)]' : 'bg-blue-500 shadow-[0_0_10px_rgba(59,130,246,0.3)]'}"></div>
                <h3 class="text-[10px] font-bold uppercase mb-4 tracking-widest {labelClass}">System Anomaly</h3>
                <div class="text-5xl font-black font-mono tracking-tighter {metricTextClass}">{displayScore}%</div>
                <div class="mt-6 h-1 w-full {barBgClass} rounded-full overflow-hidden">
                    <div class="h-full {isCritical ? 'bg-red-500' : 'bg-blue-500'} transition-all duration-700" style="width: {scoreBarWidth}%"></div>
                </div>
            </div>

            <div class="lg:col-span-2 p-6 rounded-2xl border transition-colors duration-500 {cardClass} h-[320px]">
                <h3 class="text-xs font-bold uppercase mb-4 tracking-widest {labelClass}">Anomaly Score History</h3>
                <div class="h-[240px]"><canvas bind:this={scoreChartCanvas}></canvas></div>
            </div>

            <div class="lg:col-span-1 grid grid-cols-1 gap-3">
                <div class="p-4 rounded-xl border transition-colors duration-500 {cardClass} flex justify-between items-center">
                    <div class="flex items-center gap-2"><Cpu size={16} class="text-slate-400"/><p class="text-[10px] font-bold uppercase {labelClass}">CPU</p></div>
                    <p class="text-xl font-bold font-mono tracking-tighter {metricTextClass}">{dashboard.metrics?.cpu || 0}%</p>
                </div>
                <div class="p-4 rounded-xl border transition-colors duration-500 {cardClass} flex justify-between items-center">
                    <div class="flex items-center gap-2"><Zap size={16} class="text-slate-400"/><p class="text-[10px] font-bold uppercase {labelClass}">REQ/SEC</p></div>
                    <p class="text-xl font-bold font-mono tracking-tighter text-emerald-500">{dashboard.metrics?.pps || 0}</p>
                </div>
                <div class="p-4 rounded-xl border transition-colors duration-500 {cardClass} flex justify-between items-center">
                    <div class="flex items-center gap-2"><Activity size={16} class="text-slate-400"/><p class="text-[10px] font-bold uppercase {labelClass}">Throughput</p></div>
                    <p class="text-xl font-bold font-mono tracking-tighter text-blue-500">{dashboard.metrics?.mbps || 0} <span class="text-xs {subTextClass}">MB/S</span></p>
                </div>
                <div class="p-4 rounded-xl border transition-colors duration-500 {cardClass} flex justify-between items-center">
                    <div class="flex items-center gap-2"><Shield size={16} class="text-red-400"/><p class="text-[10px] font-bold uppercase {labelClass}">Blocked</p></div>
                    <p class="text-xl font-bold font-mono tracking-tighter {dashboard.metrics?.blocked > 0 ? 'text-red-500 animate-pulse' : 'text-emerald-500'}">{dashboard.metrics?.blocked || 0}</p>
                </div>
            </div>

            <div class="lg:col-span-3 p-6 rounded-2xl border transition-colors duration-500 {cardClass}">
                <h3 class="text-[10px] font-bold uppercase mb-6 tracking-widest {labelClass}">Top Source IPs</h3>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-x-12 gap-y-6">
                    {#if dashboard.flow_data?.top_ips?.length > 0}
                        {#each dashboard.flow_data.top_ips as ip (ip.label)}
                            <div class="space-y-2">
                                <div class="flex justify-between text-[10px] font-mono">
                                    <span class="{subTextClass} truncate pr-2">{ip.label}</span>
                                    <span class="text-blue-500 font-bold shrink-0">{ip.value} req</span>
                                </div>
                                <div class="w-full h-1 {progressBgClass} rounded-full overflow-hidden">
                                    <div class="h-full bg-blue-500" style="width: {(ip.value / maxFlowBytes) * 100}%"></div>
                                </div>
                            </div>
                        {/each}
                    {:else}
                        <div class="col-span-1 md:col-span-2 text-center text-xs uppercase tracking-widest {subTextClass} py-4">No traffic data</div>
                    {/if}
                </div>
            </div>

            <div class="lg:col-span-1 p-6 rounded-2xl border transition-colors duration-500 {cardClass} flex flex-col">
                <h3 class="text-[10px] font-bold uppercase mb-2 {labelClass} tracking-widest text-center">Protocols</h3>
                <div class="flex-grow relative flex items-center justify-center"><canvas bind:this={protoChartCanvas}></canvas></div>
            </div>

            <div class="lg:col-span-3 p-6 rounded-2xl border transition-colors duration-500 {cardClass}">
                <h3 class="text-[10px] font-bold uppercase mb-6 tracking-widest {labelClass}">Recent Requests</h3>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-x-12 gap-y-6">
                    {#if dashboard.flow_data?.waf_requests?.length > 0}
                        {#each dashboard.flow_data.waf_requests.slice(0, 8) as req (req.uri + req.method)}
                            <div class="space-y-2">
                                <div class="flex justify-between text-[10px] font-mono">
                                    <span class="{subTextClass} truncate pr-4">{req.uri}</span>
                                    <span class="flex items-center gap-2 shrink-0">
                                        <span class="{lightMode ? 'text-slate-400' : 'text-gray-500'}">{req.site_name || ''}</span>
                                        <span class="{req.score > 0.75 ? 'text-red-500' : 'text-indigo-500'} font-bold">{req.method}</span>
                                    </span>
                                </div>
                                <div class="w-full h-1 {progressBgClass} rounded-full overflow-hidden">
                                    <div class="h-full {req.score > 0.75 ? 'bg-red-500' : 'bg-indigo-500'}" style="width: {req.score > 0.75 ? 100 : 30}%"></div>
                                </div>
                            </div>
                        {/each}
                    {:else}
                        <div class="col-span-1 md:col-span-2 text-center text-xs uppercase tracking-widest {subTextClass} py-4">No recent requests</div>
                    {/if}
                </div>
            </div>

            <div class="lg:col-span-1 p-6 rounded-2xl border transition-colors duration-500 {cardClass} flex flex-col">
                <h3 class="text-[10px] font-bold uppercase mb-2 {labelClass} tracking-widest text-center">Methods</h3>
                <div class="flex-grow relative flex items-center justify-center"><canvas bind:this={methodChartCanvas}></canvas></div>
            </div>
        </div>
    </div>
    <div class={activeTab === 'analytics' ? '' : 'hidden'}>
        <div class="grid grid-cols-1 lg:grid-cols-4 gap-4 relative z-10">
            <div class="p-4 rounded-2xl border {cardClass}">
                <p class="text-[10px] font-bold uppercase tracking-widest {labelClass}">Requests (24h)</p>
                <p class="text-2xl font-black font-mono tracking-tighter {metricTextClass}">{dashboard.metrics?.total ?? '—'}</p>
            </div>
            <div class="p-4 rounded-2xl border {cardClass}">
                <p class="text-[10px] font-bold uppercase tracking-widest {labelClass}">Blocked (24h)</p>
                <p class="text-2xl font-black font-mono tracking-tighter text-red-500">{dashboard.metrics?.blocked || 0}</p>
            </div>
            <div class="p-4 rounded-2xl border {cardClass}">
                <p class="text-[10px] font-bold uppercase tracking-widest {labelClass}">Block Rate</p>
                <p class="text-2xl font-black font-mono tracking-tighter text-orange-500">
                    {dashboard.metrics?.blocked && dashboard.metrics?.total ? ((dashboard.metrics.blocked / dashboard.metrics.total) * 100).toFixed(1) : 0}%
                </p>
            </div>
            <div class="p-4 rounded-2xl border {cardClass}">
                <p class="text-[10px] font-bold uppercase tracking-widest {labelClass}">Active Sites</p>
                <p class="text-2xl font-black font-mono tracking-tighter {metricTextClass}">—</p>
            </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-3 gap-4 mt-4">
            <div class="lg:col-span-2 p-4 rounded-2xl border {cardClass} h-[300px]">
                <h3 class="text-[10px] font-bold uppercase mb-2 tracking-widest {labelClass}">Traffic Volume</h3>
                <div class="h-[250px]"><canvas bind:this={trafficChartCanvas}></canvas></div>
            </div>
            <div class="p-4 rounded-2xl border {cardClass} h-[300px] flex flex-col">
                <h3 class="text-[10px] font-bold uppercase mb-2 tracking-widest {labelClass} text-center">Action Breakdown</h3>
                <div class="flex-grow relative flex items-center justify-center"><canvas bind:this={actionChartCanvas}></canvas></div>
            </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-4">
            <div class="p-4 rounded-2xl border {cardClass}">
                <h3 class="text-[10px] font-bold uppercase mb-3 tracking-widest {labelClass}">Top Endpoints</h3>
                {#if dashboard.top_endpoints?.length > 0}
                    <div class="space-y-1">
                        {#each dashboard.top_endpoints as ep (ep.uri)}
                            <div class="flex justify-between text-[10px] font-mono py-1 border-b {lightMode ? 'border-slate-100' : 'border-gray-700/50'}">
                                <span class="truncate pr-2 {subTextClass}">{ep.uri}</span>
                                <span class="text-red-500 font-bold shrink-0">{ep.count}</span>
                            </div>
                        {/each}
                    </div>
                {:else}
                    <p class="text-xs uppercase tracking-widest {subTextClass} text-center py-8">No blocked endpoints</p>
                {/if}
            </div>
            <div class="p-4 rounded-2xl border {cardClass}">
                <h3 class="text-[10px] font-bold uppercase mb-3 tracking-widest {labelClass}">Top Source IPs</h3>
                {#if dashboard.flow_data?.top_ips?.length > 0}
                    {#each dashboard.flow_data.top_ips as ip (ip.label)}
                        <div class="flex justify-between text-[10px] font-mono py-1 border-b {lightMode ? 'border-slate-100' : 'border-gray-700/50'}">
                            <span class="truncate pr-2 {subTextClass}">{ip.label}</span>
                            <span class="text-blue-500 font-bold shrink-0">{ip.value}</span>
                        </div>
                    {/each}
                {:else}
                    <p class="text-xs uppercase tracking-widest {subTextClass} text-center py-8">No traffic data</p>
                {/if}
            </div>

            <div class="mt-4 p-4 rounded-2xl border {cardClass}">
                <h3 class="text-[10px] font-bold uppercase mb-3 tracking-widest {labelClass}">Recent Blocks</h3>
                {#if dashboard.recent_blocks?.length > 0}
                    <div class="overflow-x-auto">
                        <table class="w-full text-[10px] font-mono">
                            <thead>
                                <tr class="{subTextClass} uppercase tracking-widest">
                                    <th class="text-left py-1 pr-2">Time</th>
                                    <th class="text-left py-1 pr-2">Source</th>
                                    <th class="text-left py-1 pr-2">Method</th>
                                    <th class="text-left py-1 pr-2">URI</th>
                                    <th class="text-right py-1">Score</th>
                                </tr>
                            </thead>
                            <tbody>
                                {#each dashboard.recent_blocks.slice(0, 15) as block (block.time + block.src_ip + block.uri)}
                                <tr class="border-t {lightMode ? 'border-slate-100' : 'border-gray-700/50'}">
                                    <td class="py-1 pr-2 {subTextClass}">{new Date(block.time).toLocaleTimeString()}</td>
                                    <td class="py-1 pr-2 text-red-500">{block.src_ip}</td>
                                    <td class="py-1 pr-2 {subTextClass}">{block.method}</td>
                                    <td class="py-1 pr-2 truncate max-w-[200px] {subTextClass}" title={block.uri || block.location}>{block.uri || block.location || '—'}</td>
                                    <td class="py-1 text-right font-bold {block.score > 0.75 ? 'text-red-500' : 'text-yellow-500'}">{block.score?.toFixed(2) || '—'}</td>
                                </tr>
                            {/each}
                        </tbody>
                    </table>
                </div>
            {:else}
                <p class="text-xs uppercase tracking-widest {subTextClass} text-center py-8">No blocked requests</p>
            {/if}
        </div>
        </div>
    </div>
</div>
