<script lang="ts">
	import { getContext } from 'svelte';
	import { ShieldBan, Plus, Trash2, ArrowUpDown, ShieldCheck, AlertTriangle } from 'lucide-svelte';

	const themeCtx = getContext('appTheme') as { lightMode: boolean };
	let lightMode = $derived(themeCtx?.lightMode ?? true);

	let cardClass = $derived(lightMode ? 'bg-white border-slate-200 shadow-sm text-slate-900' : 'bg-gray-800/50 border-gray-700 shadow-xl backdrop-blur-sm text-white');
	let theadClass = $derived(lightMode ? 'bg-slate-50 text-slate-500' : 'bg-gray-900/50 text-gray-400');
	let trClass = $derived(lightMode ? 'border-b border-slate-100 hover:bg-slate-50' : 'border-b border-gray-700/50 hover:bg-gray-700/30');
	let inputClass = $derived(lightMode ? 'bg-white border-gray-300 text-slate-900' : 'bg-gray-900 border-gray-600 text-white');

	let bans = $state<any[]>([]);
	let flagged = $state<any[]>([]);
	let loading = $state(false);
	let showCreate = $state(false);
	let newIp = $state('');
	let newList = $state('blacklist');
	let newReason = $state('');
	let filterList = $state<string | null>(null);
	let toast = $state('');

	function showToast(msg: string) {
		toast = msg;
		setTimeout(() => toast = '', 2000);
	}

	async function fetchAll() {
		loading = true;
		try {
			const [bansRes, flaggedRes] = await Promise.all([
				fetch(filterList ? `/api/ipbans/?list_filter=${filterList}` : '/api/ipbans/'),
				fetch('/api/flagged/'),
			]);
			if (bansRes.status === 401) { window.location.href = '/login'; return; }
			const bansJson = await bansRes.json();
			bans = bansJson.bans || [];
			if (flaggedRes.ok) {
				const flaggedJson = await flaggedRes.json();
				flagged = flaggedJson.flagged || [];
			}
		} catch { bans = []; flagged = []; }
		finally { loading = false; }
	}

	let createError = $state('');
	async function createBan() {
		if (!newIp) return;
		createError = '';
		try {
			const res = await fetch('/api/ipbans/', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ ip: newIp, list: newList, reason: newReason || null }),
			});
			const json = await res.json();
			if (res.ok) {
				newIp = '';
				newReason = '';
				showCreate = false;
				await fetchAll();
				showToast('IP saved');
			} else {
				createError = json.detail || 'Failed to create entry';
			}
		} catch { createError = 'Failed to create entry'; }
	}

	async function createBanFromFlagged(ip: string, list: string) {
		try {
			const res = await fetch('/api/ipbans/', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ ip, list, reason: `${list === 'blacklist' ? 'Blocked' : 'Approved'} from flagged IPs` }),
			});
			if (res.ok) {
				await fetchAll();
				showToast(`IP ${list === 'blacklist' ? 'banned' : 'whitelisted'}`);
			} else {
				const json = await res.json();
				if (res.status === 409) showToast('Already in ban list — use toggle');
				else alert(json.detail || 'Failed');
			}
		} catch { alert('Failed'); }
	}

	async function deleteBan(id: string) {
		if (!confirm('Remove this IP entry?')) return;
		try {
			const res = await fetch(`/api/ipbans/${id}`, { method: 'DELETE' });
			if (!res.ok) {
				const msg = res.status === 401 ? 'Session expired.' : await res.text();
				alert(`Failed (${res.status}): ${msg}`);
				return;
			}
			await fetchAll();
		} catch (e) { alert('Failed to remove: ' + e); }
	}

	async function toggleList(ban: any) {
		const newType = ban.list === 'blacklist' ? 'whitelist' : 'blacklist';
		try {
			const res = await fetch(`/api/ipbans/${ban.id}`, {
				method: 'PATCH',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ ip: ban.ip, list: newType, reason: ban.reason }),
			});
			if (res.ok) {
				await fetchAll();
				showToast(`Moved to ${newType}`);
			} else {
				const json = await res.json();
				alert(json.detail || 'Update failed');
			}
		} catch { alert('Update failed'); }
	}

	$effect(() => { fetchAll(); });
</script>

<div class="space-y-6">
	<div class="flex items-center justify-between flex-wrap gap-4">
		<h1 class="uppercase text-3xl font-bold tracking-tight flex items-center gap-2 {lightMode ? 'text-slate-900' : 'text-white'}">
			<ShieldBan class="w-6 h-6 text-red-500" /> IP Management
		</h1>
		<div class="flex items-center gap-3">
			<select bind:value={filterList} class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<option value="">All Lists</option>
				<option value="blacklist">Blacklist</option>
				<option value="whitelist">Whitelist</option>
			</select>
			<button onclick={() => { showCreate = !showCreate; createError = ''; }} class="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors">
				<Plus class="w-4 h-4" /> Add IP
			</button>
		</div>
	</div>

	{#if showCreate}
		<div class="rounded-xl border {cardClass} p-6">
			<h3 class="text-sm font-bold uppercase tracking-widest mb-4">Add IP Entry</h3>
			<div class="flex flex-wrap gap-4">
				<input bind:value={newIp} placeholder="IP address" class="rounded-lg border px-3 py-2 text-sm font-mono {inputClass}">
				<select bind:value={newList} class="rounded-lg border px-3 py-2 text-sm {inputClass}">
					<option value="blacklist">Blacklist</option>
					<option value="whitelist">Whitelist</option>
				</select>
				<input bind:value={newReason} placeholder="Reason (optional)" class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<button onclick={createBan} class="px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-sm font-bold rounded-lg transition-colors">Save</button>
			</div>
			{#if createError}
				<div class="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm">{createError}</div>
			{/if}
		</div>
	{/if}

	<!-- Flagged IPs for review -->
	<div class="rounded-xl border {cardClass} overflow-hidden">
		<div class="px-4 py-3 border-b {lightMode ? 'border-slate-100' : 'border-gray-700'} flex items-center gap-2">
			<AlertTriangle class="w-4 h-4 text-amber-500" />
			<span class="text-xs font-black uppercase tracking-widest">Flagged IPs — blocked in last 24h, pending review</span>
		</div>
		<div class="overflow-x-auto">
			<table class="w-full text-xs">
				<thead class="{theadClass} uppercase tracking-wider">
					<tr>
						<th class="text-left p-3 font-black">IP</th>
						<th class="text-center p-3 font-black">Blocks</th>
						<th class="text-center p-3 font-black">Max Score</th>
						<th class="text-center p-3 font-black">Rate Ltd</th>
						<th class="text-center p-3 font-black">Bot</th>
						<th class="text-left p-3 font-black">Last Seen</th>
						<th class="text-center p-3 font-black">Status</th>
						<th class="text-center p-3 font-black">Action</th>
					</tr>
				</thead>
				<tbody>
					{#if flagged.length === 0}
						<tr><td colspan="8" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">No flagged IPs</td></tr>
					{:else}
						{#each flagged as ip (ip.ip)}
							<tr class="{trClass}">
								<td class="p-3 font-mono font-bold">{ip.ip}</td>
								<td class="p-3 text-center font-bold">{ip.total}</td>
								<td class="p-3 text-center">{ip.max_score.toFixed(2)}</td>
								<td class="p-3 text-center">{ip.rate_limited}</td>
								<td class="p-3 text-center">{ip.bot}</td>
								<td class="p-3">{new Date(ip.last_seen).toLocaleTimeString()}</td>
								<td class="p-3 text-center">
									{#if ip.status === 'blacklist'}
										<span class="text-red-500 font-bold text-[10px]">Banned</span>
									{:else if ip.status === 'whitelist'}
										<span class="text-emerald-500 font-bold text-[10px]">Whitelisted</span>
									{:else}
										<span class="{lightMode ? 'text-slate-400' : 'text-gray-500'} text-[10px]">New</span>
									{/if}
								</td>
								<td class="p-3 text-center">
									{#if ip.status === 'none'}
										<div class="flex items-center justify-center gap-1">
											<button onclick={() => createBanFromFlagged(ip.ip, 'blacklist')} class="px-2 py-1 text-[10px] font-bold rounded bg-red-500/10 text-red-500 hover:bg-red-500/20 transition-colors">Blacklist</button>
											<button onclick={() => createBanFromFlagged(ip.ip, 'whitelist')} class="px-2 py-1 text-[10px] font-bold rounded bg-emerald-500/10 text-emerald-500 hover:bg-emerald-500/20 transition-colors">Whitelist</button>
										</div>
									{/if}
								</td>
							</tr>
						{/each}
					{/if}
				</tbody>
			</table>
		</div>
	</div>

	<!-- Existing bans list -->
	<div class="rounded-xl border {cardClass} overflow-hidden">
		<div class="px-4 py-3 border-b {lightMode ? 'border-slate-100' : 'border-gray-700'} flex items-center gap-2">
			<ShieldBan class="w-4 h-4 text-blue-500" />
			<span class="text-xs font-black uppercase tracking-widest">Ban / Whitelist Entries</span>
		</div>
		<div class="overflow-x-auto">
			<table class="w-full text-xs">
				<thead class="{theadClass} uppercase tracking-wider">
					<tr>
						<th class="text-left p-3 font-black">IP</th>
						<th class="text-left p-3 font-black">Type</th>
						<th class="text-left p-3 font-black">Reason</th>
						<th class="text-left p-3 font-black">Created By</th>
						<th class="text-left p-3 font-black">Date</th>
						<th class="text-center p-3 font-black">Actions</th>
					</tr>
				</thead>
				<tbody>
					{#if loading}
						<tr><td colspan="6" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">Loading...</td></tr>
					{:else if bans.length === 0}
						<tr><td colspan="6" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">No entries</td></tr>
					{:else}
						{#each bans as ban (ban.id)}
							<tr class="{trClass}">
								<td class="p-3 font-mono font-bold">{ban.ip}</td>
								<td class="p-3">
									{#if ban.list === 'blacklist'}
										<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-red-500/10 text-red-500">
											<ShieldBan class="w-3 h-3" /> Blacklist
										</span>
									{:else}
										<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/10 text-emerald-500">
											<ShieldCheck class="w-3 h-3" /> Whitelist
										</span>
									{/if}
								</td>
								<td class="p-3">{ban.reason || '—'}</td>
								<td class="p-3">{ban.created_by || '—'}</td>
								<td class="p-3">{ban.created_at ? new Date(ban.created_at).toLocaleDateString() : 'N/A'}</td>
								<td class="p-3 text-center">
									<div class="flex items-center justify-center gap-1">
										<button onclick={() => toggleList(ban)} class="p-1.5 rounded-lg hover:bg-blue-500/10 text-blue-400 transition-colors" title="Toggle blacklist/whitelist">
											<ArrowUpDown class="w-4 h-4" />
										</button>
										<button onclick={() => deleteBan(ban.id)} class="p-1.5 rounded-lg hover:bg-red-500/10 text-red-400 transition-colors" title="Remove">
											<Trash2 class="w-4 h-4" />
										</button>
									</div>
								</td>
							</tr>
						{/each}
					{/if}
				</tbody>
			</table>
		</div>
	</div>
</div>

{#if toast}
	<div class="fixed bottom-6 right-6 bg-slate-800 text-white text-xs font-bold px-4 py-2.5 rounded-lg shadow-2xl z-50 animate-in">
		{toast}
	</div>
{/if}
