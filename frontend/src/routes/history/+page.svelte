<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { History, Download, ChevronLeft, ChevronRight } from 'lucide-svelte';
	import { jsPDF } from 'jspdf';
	import autoTable from 'jspdf-autotable';

	const themeCtx = getContext('appTheme') as { lightMode: boolean };
	let lightMode = $derived(themeCtx?.lightMode ?? true);

	let cardClass = $derived(lightMode ? 'bg-white border-slate-200 shadow-sm text-slate-900' : 'bg-gray-800/50 border-gray-700 shadow-xl backdrop-blur-sm text-white');
	let theadClass = $derived(lightMode ? 'bg-slate-50 text-slate-500' : 'bg-gray-900/50 text-gray-400');
	let trClass = $derived(lightMode ? 'border-b border-slate-100 hover:bg-slate-50' : 'border-b border-gray-700/50 hover:bg-gray-700/30');
	let inputClass = $derived(lightMode ? 'bg-white border-gray-300 text-slate-900' : 'bg-gray-900 border-gray-600 text-white');

	let records = $state<any[]>([]);
	let page = $state(1);
	let hasMore = $state(false);
	let loading = $state(false);
	let startDate = $state('');
	let endDate = $state('');
	let blockedOnly = $state(false);
	let downloading = $state(false);

	async function fetchData(p: number = 1, silent: boolean = false) {
		if (!silent) loading = true;
		try {
			const params = new URLSearchParams();
			params.set('page', p.toString());
			params.set('limit', '50');
			if (startDate) params.set('start', startDate);
			if (endDate) params.set('end', endDate);
			if (blockedOnly) params.set('action', 'block');

			const res = await fetch(`/api/history?${params}`);
			const json = await res.json();
			records = json.records ?? [];
			hasMore = json.hasMore ?? false;
			page = p;
		} catch { records = []; }
		finally { if (!silent) loading = false; }
	}

	function formatLocation(location: string): string {
		try { const l = JSON.parse(location); return l.country || l.city || l.region || 'Unknown'; } catch { return 'N/A'; }
	}
	function applyFilters() { fetchData(1); }
	function clearFilters() { startDate = ''; endDate = ''; blockedOnly = false; fetchData(1); }

	async function downloadPDF() {
		if (!startDate || !endDate) { alert('Select a date range first.'); return; }
		downloading = true;
		try {
			const params = new URLSearchParams();
			params.set('start', startDate); params.set('end', endDate);
			if (blockedOnly) params.set('action', 'block');
			const res = await fetch(`/api/export/json?${params}`);
			const data = await res.json();
			if (!data?.length) { alert('No data for export.'); return; }

			const doc = new jsPDF();
			doc.text(`WAF Logs (${startDate} to ${endDate})`, 14, 15);
			autoTable(doc, {
				startY: 22,
				head: [['Time', 'Site', 'Source IP', 'Location', 'Method', 'URI', 'Score', 'Action']],
				body: data.map((r: any) => [
					r.time ? new Date(r.time).toLocaleString() : 'N/A',
					r.site_name || 'N/A',
					r.src_ip || 'N/A',
					r.location || 'N/A',
					r.method || 'N/A',
					r.uri || 'N/A',
					r.score ? (r.score * 100).toFixed(1) + '%' : '0%',
					r.action || 'N/A',
				]),
				styles: { fontSize: 7, cellPadding: 2 },
				headStyles: { fillColor: [41, 128, 185] },
				didParseCell(data) {
					if (data.section === 'body' && data.row.raw[7] === 'block') {
						data.cell.styles.textColor = [185, 28, 28];
						data.cell.styles.fillColor = [254, 202, 202];
					}
				},
			});
			doc.save(`waf_export_${Date.now()}.pdf`);
		} catch { alert('Export failed.'); }
		finally { downloading = false; }
	}

	onMount(() => {
		fetchData(1);
		const i = setInterval(() => fetchData(page, true), 30000);
		return () => clearInterval(i);
	});
</script>

<div class="space-y-6">
	<div class="flex items-center justify-between">
		<h1 class="uppercase text-3xl font-bold tracking-tight flex items-center gap-2 {lightMode ? 'text-slate-900' : 'text-white'}">
			<History class="w-6 h-6 text-blue-500" /> History
		</h1>
		<button onclick={downloadPDF} disabled={downloading} class="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg font-medium transition-colors">
			<Download class="w-4 h-4" /> {downloading ? 'Exporting...' : 'PDF Export'}
		</button>
	</div>

	<div class="rounded-xl border {cardClass} overflow-hidden">
		<div class="p-4 border-b {lightMode ? 'border-slate-100 bg-slate-50/50' : 'border-gray-700/50 bg-gray-900/20'} flex flex-wrap gap-4 items-end">
			<div>
				<label class="text-[10px] font-black uppercase tracking-widest {lightMode ? 'text-slate-500' : 'text-gray-400'} block mb-1">From</label>
				<input type="date" bind:value={startDate} class="text-xs rounded-lg border px-3 py-2 {inputClass}">
			</div>
			<div>
				<label class="text-[10px] font-black uppercase tracking-widest {lightMode ? 'text-slate-500' : 'text-gray-400'} block mb-1">To</label>
				<input type="date" bind:value={endDate} class="text-xs rounded-lg border px-3 py-2 {inputClass}">
			</div>
			<div class="flex items-center gap-2 pb-1">
				<input type="checkbox" id="blockedOnly" bind:checked={blockedOnly} class="rounded {lightMode ? 'border-gray-300' : 'border-gray-600'}">
				<label for="blockedOnly" class="text-xs font-bold uppercase tracking-widest {lightMode ? 'text-slate-500' : 'text-gray-400'}">Blocked Only</label>
			</div>
			<button onclick={applyFilters} class="px-4 py-2 bg-blue-600 text-white text-xs font-bold uppercase rounded-lg hover:bg-blue-700 transition-colors">Apply</button>
			<button onclick={clearFilters} class="px-4 py-2 text-xs font-bold uppercase rounded-lg border {lightMode ? 'border-slate-200 hover:bg-slate-100' : 'border-gray-600 hover:bg-gray-700'} transition-colors">Clear</button>
		</div>

		<div class="overflow-x-auto">
			<table class="w-full text-xs">
				<thead class="{theadClass} uppercase tracking-wider">
					<tr>
						<th class="text-left p-3 font-black">Time</th>
						<th class="text-left p-3 font-black">Site</th>
						<th class="text-left p-3 font-black">Source IP</th>
						<th class="text-left p-3 font-black">Location</th>
						<th class="text-left p-3 font-black">Method</th>
						<th class="text-left p-3 font-black">URI</th>
						<th class="text-right p-3 font-black">Score</th>
						<th class="text-center p-3 font-black">Action</th>
					</tr>
				</thead>
				<tbody>
					{#if loading}
						<tr><td colspan="8" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">Loading...</td></tr>
					{:else if records.length === 0}
						<tr><td colspan="8" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">No records found</td></tr>
					{:else}
						{#each records as row (row.id || row.time)}
							<tr class="{trClass}">
								<td class="p-3 font-mono">{row.time ? new Date(row.time).toLocaleString() : 'N/A'}</td>
								<td class="p-3 font-mono text-blue-500">{row.site_name || 'N/A'}</td>
								<td class="p-3 font-mono">{row.src_ip || 'N/A'}</td>
								<td class="p-3 font-mono">{row.location ? formatLocation(row.location) : 'N/A'}</td>
								<td class="p-3">{row.method || 'N/A'}</td>
								<td class="p-3 max-w-[200px] truncate">{row.uri || 'N/A'}</td>
								<td class="p-3 text-right font-mono">{(row.score * 100).toFixed(1)}%</td>
								<td class="p-3 text-center">
									<span class="px-2 py-0.5 rounded text-[10px] font-black uppercase {row.action === 'block' ? 'bg-red-500/10 text-red-500' : 'bg-emerald-500/10 text-emerald-500'}">{row.action}</span>
								</td>
							</tr>
						{/each}
					{/if}
				</tbody>
			</table>
		</div>

		<div class="flex items-center justify-between p-4 border-t {lightMode ? 'border-slate-100' : 'border-gray-700/50'}">
			<button onclick={() => fetchData(page - 1)} disabled={page <= 1} class="flex items-center gap-1 px-3 py-1.5 text-xs font-bold uppercase rounded-lg disabled:opacity-30 {lightMode ? 'hover:bg-slate-100' : 'hover:bg-gray-700'} transition-colors">
				<ChevronLeft class="w-3 h-3" /> Prev
			</button>
			<span class="text-xs font-mono {lightMode ? 'text-slate-500' : 'text-gray-400'}">Page {page}</span>
			<button onclick={() => fetchData(page + 1)} disabled={!hasMore} class="flex items-center gap-1 px-3 py-1.5 text-xs font-bold uppercase rounded-lg disabled:opacity-30 {lightMode ? 'hover:bg-slate-100' : 'hover:bg-gray-700'} transition-colors">
				Next <ChevronRight class="w-3 h-3" />
			</button>
		</div>
	</div>
</div>
