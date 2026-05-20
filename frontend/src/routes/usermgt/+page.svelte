<script lang="ts">
	import { getContext } from 'svelte';
	import { User, Plus, Trash2 } from 'lucide-svelte';

	let { data } = $props();
	const themeCtx = getContext('appTheme') as { lightMode: boolean };
	let lightMode = $derived(themeCtx?.lightMode ?? true);
	let cardClass = $derived(lightMode ? 'bg-white border-slate-200 shadow-sm text-slate-900' : 'bg-gray-800/50 border-gray-700 shadow-xl backdrop-blur-sm text-white');
	let theadClass = $derived(lightMode ? 'bg-slate-50 text-slate-500' : 'bg-gray-900/50 text-gray-400');
	let trClass = $derived(lightMode ? 'border-b border-slate-100 hover:bg-slate-50' : 'border-b border-gray-700/50 hover:bg-gray-700/30');
	let inputClass = $derived(lightMode ? 'bg-white border-gray-300 text-slate-900' : 'bg-gray-900 border-gray-600 text-white');

	let showCreate = $state(false);
	let users = $state(data.users || []);
</script>

<div class="space-y-6">
	<div class="flex items-center justify-between">
		<h1 class="uppercase text-3xl font-bold tracking-tight flex items-center gap-2 {lightMode ? 'text-slate-900' : 'text-white'}">
			<User class="w-6 h-6 text-blue-500" /> User Management
		</h1>
		<button onclick={() => (showCreate = !showCreate)} class="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors">
			<Plus class="w-4 h-4" /> Add User
		</button>
	</div>

	{#if showCreate}
		<div class="rounded-xl border {cardClass} p-6">
			<h3 class="text-sm font-bold uppercase tracking-widest mb-4">New Admin User</h3>
			<form method="POST" action="?/create" class="flex flex-wrap gap-4">
				<input name="username" placeholder="Username" required class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<input name="password" type="password" placeholder="Password" required class="rounded-lg border px-3 py-2 text-sm {inputClass}">
				<button class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-bold rounded-lg transition-colors">Create</button>
			</form>
		</div>
	{/if}

	<div class="rounded-xl border {cardClass} overflow-hidden">
		<div class="overflow-x-auto">
			<table class="w-full text-xs">
				<thead class="{theadClass} uppercase tracking-wider">
					<tr>
						<th class="text-left p-3 font-black">Username</th>
						<th class="text-left p-3 font-black">Role</th>
						<th class="text-left p-3 font-black">Created</th>
						<th class="text-center p-3 font-black">Actions</th>
					</tr>
				</thead>
				<tbody>
					{#each users as user (user.id)}
						<tr class="{trClass}">
							<td class="p-3 font-bold">{user.username}</td>
							<td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-black uppercase bg-blue-500/10 text-blue-500">{user.role}</span></td>
							<td class="p-3">{user.created_at ? new Date(user.created_at).toLocaleDateString() : 'N/A'}</td>
							<td class="p-3 text-center">
								{#if user.username !== 'admin'}
									<form method="POST" action="?/delete">
										<input type="hidden" name="id" value={user.id}>
										<button class="p-1.5 rounded-lg hover:bg-red-500/10 text-red-400 transition-colors">
											<Trash2 class="w-4 h-4" />
										</button>
									</form>
								{/if}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</div>
</div>
