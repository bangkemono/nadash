<script lang="ts">
	import { getContext } from 'svelte';
	import { Globe, Plus, Trash2, KeyRound } from 'lucide-svelte';

	const themeCtx = getContext('appTheme') as { lightMode: boolean };
	let lightMode = $derived(themeCtx?.lightMode ?? true);

	let cardClass = $derived(lightMode ? 'bg-white border-slate-200 shadow-sm text-slate-900' : 'bg-gray-800/50 border-gray-700 shadow-xl backdrop-blur-sm text-white');
	let theadClass = $derived(lightMode ? 'bg-slate-50 text-slate-500' : 'bg-gray-900/50 text-gray-400');
	let trClass = $derived(lightMode ? 'border-b border-slate-100 hover:bg-slate-50' : 'border-b border-gray-700/50 hover:bg-gray-700/30');
	let inputClass = $derived(lightMode ? 'bg-white border-gray-300 text-slate-900' : 'bg-gray-900 border-gray-600 text-white');

	let sites = $state<any[]>([]);
	let loading = $state(false);
	let showCreate = $state(false);
	let name = $state('');
	let targetIp = $state('');
	let upstreamUrl = $state('');
	let createdKey = $state('');
	let toast = $state('');

	function showToast(msg: string) {
		toast = msg;
		setTimeout(() => toast = '', 2000);
	}

	async function fetchSites() {
		loading = true;
		try {
			const res = await fetch('/api/sites/');
			const json = await res.json();
			sites = json.sites || [];
		} catch { sites = []; }
		finally { loading = false; }
	}

	let createError = $state('');
	async function createSite() {
		if (!name || !targetIp) return;
		createError = '';
		try {
			const res = await fetch('/api/sites/', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ name, target_ip: targetIp, upstream_url: upstreamUrl || null }),
			});
			const json = await res.json();
			if (json.key) {
				createdKey = json.key;
				name = '';
				targetIp = '';
				upstreamUrl = '';
				showCreate = false;
				await fetchSites();
			} else {
				createError = json.detail || 'Failed to create site';
			}
		} catch { createError = 'Failed to create site'; }
	}

	async function deleteSite(id: string) {
		if (!confirm('Delete this site?')) return;
		try {
			const res = await fetch(`/api/sites/${id}`, { method: 'DELETE' });
			if (!res.ok) {
				const msg = res.status === 401 ? 'Session expired. Please login again.' : await res.text();
				alert(`Delete failed (${res.status}): ${msg}`);
				return;
			}
			await fetchSites();
		} catch (e) { alert('Failed to delete site: ' + e); }
	}

	function copyKey(key: string) {
		navigator.clipboard.writeText(key);
		showToast('API key copied');
	}

	$effect(() => { fetchSites(); });
</script>

<div class="space-y-6">
	<div class="flex items-center justify-between">
		<h1 class="uppercase text-3xl font-bold tracking-tight flex items-center gap-2 {lightMode ? 'text-slate-900' : 'text-white'}">
			<Globe class="w-6 h-6 text-blue-500" /> Protected Sites
		</h1>
		<button onclick={() => { showCreate = !showCreate; createdKey = ''; }} class="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors">
			<Plus class="w-4 h-4" /> Add Site
		</button>
	</div>

	{#if showCreate}
		<div class="rounded-xl border {cardClass} p-6">
			<h3 class="text-sm font-bold uppercase tracking-widest mb-4">Register New Site</h3>
			<div class="flex flex-wrap gap-4">
				<input bind:value={name} placeholder="Site name" class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<input bind:value={targetIp} placeholder="Target IP" class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<input bind:value={upstreamUrl} placeholder="Upstream URL (e.g. http://192.168.1.50:8090)" class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<button onclick={createSite} class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold rounded-lg transition-colors">Create</button>
			</div>
			{#if createError}
				<div class="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm">{createError}</div>
			{/if}
			{#if createdKey}
				<div class="mt-4 p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg flex items-center gap-3">
					<KeyRound class="w-4 h-4 text-emerald-400 shrink-0" />
					<code class="text-xs font-mono text-emerald-400 break-all">{createdKey}</code>
					<button onclick={() => copyKey(createdKey)} class="shrink-0 text-[10px] font-black uppercase text-emerald-400 hover:text-emerald-300">Copy</button>
				</div>
			{/if}
		</div>
	{/if}

	<div class="rounded-xl border {cardClass} overflow-hidden">
		<div class="overflow-x-auto">
			<table class="w-full text-xs">
				<thead class="{theadClass} uppercase tracking-wider">
					<tr>
						<th class="text-left p-3 font-black">Name</th>
						<th class="text-left p-3 font-black">Target IP</th>
						<th class="text-left p-3 font-black">Upstream URL</th>
						<th class="text-left p-3 font-black">API Key</th>
						<th class="text-left p-3 font-black">Created</th>
						<th class="text-center p-3 font-black">Actions</th>
					</tr>
				</thead>
				<tbody>
					{#if loading}
						<tr><td colspan="6" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">Loading...</td></tr>
					{:else if sites.length === 0}
						<tr><td colspan="6" class="text-center p-6 {lightMode ? 'text-slate-400' : 'text-gray-500'}">No sites registered</td></tr>
					{:else}
						{#each sites as site (site.id)}
							<tr class="{trClass}">
								<td class="p-3 font-bold">{site.name}</td>
								<td class="p-3 font-mono">{site.target_ip}</td>
								<td class="p-3 font-mono text-[10px]">{site.upstream_url || '—'}</td>
								<td class="p-3">
									<div class="flex items-center gap-1">
										<code class="text-[10px] font-mono bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{site.agent_api_key}</code>
										<button onclick={() => copyKey(site.agent_api_key)} class="shrink-0 text-[10px] font-black uppercase text-blue-400 hover:text-blue-300">Copy</button>
</div>
								</td>
								<td class="p-3">{site.created_at ? new Date(site.created_at).toLocaleDateString() : 'N/A'}</td>
								<td class="p-3 text-center">
									<button onclick={() => deleteSite(site.id)} class="p-1.5 rounded-lg hover:bg-red-500/10 text-red-400 transition-colors">
										<Trash2 class="w-4 h-4" />
									</button>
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
