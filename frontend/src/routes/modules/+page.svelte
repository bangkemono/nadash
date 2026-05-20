<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { goto } from '$app/navigation';
	import { Component, ShieldCheck, Activity, AlertTriangle, Globe, Cpu } from 'lucide-svelte';

	const themeCtx = getContext('appTheme') as { lightMode: boolean };
	let lightMode = $derived(themeCtx?.lightMode ?? true);
	let cardClass = $derived(lightMode ? 'bg-white border-slate-200 shadow-sm text-slate-900' : 'bg-gray-800/50 border-gray-700 shadow-xl backdrop-blur-sm text-white');
	let labelClass = $derived(lightMode ? 'text-slate-500' : 'text-gray-500');

	const icons: Record<string, any> = {
		'ML Anomaly Detector': Cpu,
		'Signature Detection': ShieldCheck,
		'Bot Detection': Activity,
		'Rate Limiter': AlertTriangle,
		'IP Geolocation': Globe,
		'NetFlow Sensor': Activity,
		'Suricata Integration': ShieldCheck,
	};

	let modules = $state<any[]>([]);

	onMount(async () => {
		const res = await fetch('/api/modules/');
		if (res.status === 401) return goto('/login');
		modules = await res.json();
	});
</script>

<div class="space-y-6">
	<h1 class="uppercase text-3xl font-bold tracking-tight flex items-center gap-2 {lightMode ? 'text-slate-900' : 'text-white'}">
		<Component class="w-6 h-6 text-blue-500" /> Detection Modules
	</h1>

	<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
		{#each modules as mod (mod.name)}
			{@const Icon = icons[mod.name] || Component}
			<div class="rounded-xl border p-6 {cardClass}">
				<div class="flex items-center gap-3 mb-4">
					<div class="p-2 rounded-lg {mod.status === 'active' ? 'bg-emerald-500/10 text-emerald-500' : 'bg-amber-500/10 text-amber-500'}">
						<Icon class="w-5 h-5" />
					</div>
					<div>
						<h3 class="font-bold text-sm uppercase tracking-wider">{mod.name}</h3>
						<p class="text-[10px] font-black uppercase tracking-widest {mod.status === 'active' ? 'text-emerald-500' : 'text-amber-500'}">{mod.status}</p>
					</div>
				</div>
				<p class="text-xs {labelClass} leading-relaxed">{mod.desc}</p>
			</div>
		{/each}
	</div>
</div>
